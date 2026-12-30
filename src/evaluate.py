"""Run labeled examples against the localhost server and save measured evidence."""

import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8045"


def evaluate():
    cases = json.loads((ROOT / "tests/questions.json").read_text())
    records = []
    for question, source, phrase, pattern in cases:
        request = Request(
            URL + "/ask",
            data=json.dumps({"question": question}).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=200) as response:
                data = json.load(response)
        except HTTPError as err:
            print(question, err.code, flush=True)
            records.append({"question": question, "error": err.code, "passed": False})
            (ROOT / ".cache/latest.json").write_text(json.dumps(records, indent=2))
            continue
        hits = data.pop("passages")
        match = (
            any(
                p["source"].startswith(source) and phrase.lower() in p["content"].lower()
                for p in hits
            )
            if phrase
            else None
        )
        if pattern:
            passed = any(
                c["source"].startswith(source) and re.search(pattern, c["text"], re.IGNORECASE)
                for c in data["claims"]
            )
        else:
            passed = not data["claims"]
        row = dict(question=question, retrieved=match, passed=passed, **data)
        records.append(row)
        print(len(records), passed, match, data["answer"][:140], data["seconds"], flush=True)
        (ROOT / ".cache/latest.json").write_text(json.dumps(records, indent=2))
    print(sum(r["passed"] for r in records), "/", len(records))


if __name__ == "__main__":
    (ROOT / ".cache").mkdir(exist_ok=True)
    evaluate()
