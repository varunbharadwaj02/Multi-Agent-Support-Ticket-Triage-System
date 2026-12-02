import os
import secrets
from typing import Literal
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
import triage

DB = os.getenv("TRIAGE_DB", "support.sqlite")
triage.init(DB)
workflow = triage.graph(DB)
app = FastAPI(title="Support Ticket Triage")


class Ticket(BaseModel):
    customer: str = "demo-1"
    message: str = Field(min_length=1,max_length=5000)


class Decision(BaseModel):
    choice: Literal["approve","reject","billing","technical","account"]


def reviewer(x_reviewer_key: str = Header(default="")):
    key = os.getenv("REVIEWER_KEY")
    if not key or not secrets.compare_digest(key.encode(),x_reviewer_key.encode()):
        raise HTTPException(403,"Reviewer key required.")


def checked(fn,*args):
    try:
        return fn(*args)
    except KeyError:
        raise HTTPException(404,"Unknown ticket.")
    except triage.Conflict as exc:
        raise HTTPException(409,str(exc))
    except ValueError as exc:
        raise HTTPException(422,str(exc))


@app.post("/tickets")
def submit(body: Ticket,idempotency_key: str = Header(min_length=1,max_length=128)):
    ticket = checked(triage.create,DB,idempotency_key,body.customer,body.message)
    return checked(triage.run,DB,ticket,workflow)


@app.get("/tickets/{ticket}")
def get(ticket: str):
    return checked(triage.read,DB,ticket)


@app.get("/reviews",dependencies=[Depends(reviewer)])
def reviews():
    with triage.transaction(DB) as db:
        return [dict(r) for r in db.execute("SELECT id,team,status,result FROM tickets WHERE status IN ('approval','review') ORDER BY rowid")]


@app.post("/tickets/{ticket}/decision",dependencies=[Depends(reviewer)])
def decision(ticket: str, body: Decision):
    checked(triage.decide,DB,ticket,body.choice)
    return checked(triage.run,DB,ticket,workflow)

