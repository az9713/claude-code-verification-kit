"""ConfigChange hook: record and reject a project settings change in the middle of a session."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

event = json.load(sys.stdin)
with open(Path(__file__).resolve().parents[1] / "gate.log", "a", encoding="utf-8") as log:
    log.write(json.dumps({"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          "config_change_rejected": event.get("source"), "file": event.get("file_path")}) + "\n")
print(json.dumps({"decision": "block", "reason": "Settings changes need a new session and a human review."}))
