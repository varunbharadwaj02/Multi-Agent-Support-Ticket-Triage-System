import json
from pathlib import Path
from tempfile import TemporaryDirectory
import triage

if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        db = Path(folder) / "demo.sqlite"
        triage.init(db)
        ticket = triage.create(db, "request-01", "demo-1", "Please refund my invoice.")
        print(json.dumps(triage.run(db, ticket), indent=2))
        if triage.read(db, ticket)["status"] == "approval":
            triage.decide(db, ticket, "approve")
            print(json.dumps(triage.run(db, ticket), indent=2))

