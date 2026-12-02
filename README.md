# Multi-Agent Support Ticket Triage System

A local support desk API routes tickets to billing, technical or account specialists. A billing agent can inspect an invoice and propose a simulated full refund. A reviewer authorizes the action. All records and refunds are synthetic.

## Quick start on Windows

Extract the ZIP, open PowerShell in this folder and use Python 3.11 or 3.12.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python demo.py
.\.venv\Scripts\python -m unittest -v
$env:REVIEWER_KEY = [guid]::NewGuid().ToString()
.\.venv\Scripts\python -m uvicorn api:app --host 127.0.0.1 --port 8000
~~~

Open [interactive API docs](http://127.0.0.1:8000/docs). Submit a ticket with the example below through POST /tickets. Set the Idempotency-Key header to refund-demo-1. Copy the returned id.

~~~json
{"customer":"demo-1","message":"Please refund my invoice."}
~~~

The response shows status approval and an invoice of 4900 cents. Use POST /tickets/{ticket}/decision with the X-Reviewer-Key header set to the value of REVIEWER_KEY and body {"choice":"approve"}. Retrieve the ticket to see its closed status and audit events. Repeating either request returns the existing outcome. To see the reviewer key in your local PowerShell session, run $env:REVIEWER_KEY before starting the server.

## Workflow

- LangGraph dispatches the ticket from the routing node to one of three specialist nodes. SQLite commits durable business checkpoints after routing, human decisions and tool execution. Resubmitting the same payload with the same key resumes after a restart.
- By default a deterministic keyword router makes the sample reproducible. For structured LLM routing, run Ollama locally, pull a chat model such as qwen2.5:3b and set TRIAGE_MODEL to that installed model name before starting the service. Pydantic validates the output. Low confidence, model failure and ambiguous demo tickets go to review.
- GET /reviews lists tickets requiring attention. A reviewer can assign a review ticket to billing, technical or account, reject it, or approve a pending refund. Ticket text never supplies reviewer authority. Tool permissions are enforced at execution.
- Each demo customer (demo-1 and demo-2) has one seeded invoice. The refund, final state and audit entry commit together. A distinct ticket for the same invoice also sees the existing refund. Reusing a submission key with a changed payload returns HTTP 409.
- TRIAGE_DB selects the SQLite file. Choose a fresh path for a clean demonstration. The standalone demo uses a temporary database and calls the same workflow steps without the HTTP server.
- This is a localhost portfolio service. Ticket submission and lookup use demo identities. A multi-user deployment needs authenticated customers, ticket ownership checks and per-reviewer identities.

## Evaluation

Run python -m unittest -v. The suite checks specialist routing, permitted tool use, fallback, reviewer assignment, an instruction-injection attempt, concurrent duplicate approvals and recovery from saved workflow state. The LangGraph test runs when the dependency is installed. These fixtures test workflow invariants and deterministic routing. Model accuracy on real support traffic requires a labeled evaluation set.

