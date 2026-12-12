"""Check action records against the SHACL shapes in references/ontology/.

Reads one JSON object on standard input, whose "state" holds "records" (Turtle text),
and prints {"conforms": ..., "problems": ...} as JSON. Needs the Skill-O validator:
pip install "skill-o @ git+https://github.com/dromologue-ai/skill-ontology"
"""

import json
import sys
import tempfile
from pathlib import Path

from skill_o.validate import check_records

HOME = Path(__file__).resolve().parent.parent

request = json.load(sys.stdin)
records = request.get("state", request).get("records", "")
with tempfile.NamedTemporaryFile("w", suffix=".ttl", delete=False, encoding="utf-8") as handle:
    handle.write(records)
result = check_records(HOME, [Path(handle.name)])
Path(handle.name).unlink()
problems = [f"{r['focus']} {r['path'] or ''}: {r['message']}" for r in result["results"]]
if not result["checked"]:
    problems = [result["reason"]]
print(json.dumps({"conforms": bool(result["conforms"]), "problems": "\n".join(problems)}))
