"""Ask the happy-flow question against the local Ontop endpoint.

Start the stack first, from the repository root:

    docker compose down -v
    docker compose up -d postgres ontop
"""

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUERY = (ROOT / "ontop" / "happy_question.rq").read_text(encoding="utf-8")
ENDPOINT = "http://127.0.0.1:8080/sparql"
EXPECTED = {
    "0": {
        "value": "97.0",
        "locator": "word/document.xml; table 1; row 2; column 6",
        "document": "NS-STR-101-02",
        "pull": "2024-02-01",
        "test": "2024-02-03",
    },
    "12": {
        "value": "95.0",
        "locator": "word/document.xml; table 1; row 6; column 6",
        "document": "NS-STR-101-02",
        "pull": "2025-02-01",
        "test": "2025-02-03",
    },
}


def bindings(payload):
    rows = {}
    for row in payload["results"]["bindings"]:
        age = row["nominalAge"]["value"]
        if "." in age:
            age = str(int(float(age)))
        rows[age] = row
    return rows


def main():
    data = urllib.parse.urlencode({"query": QUERY}).encode("utf-8")
    request = urllib.request.Request(
        ENDPOINT,
        data=data,
        headers={"Accept": "application/sparql-results+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.load(response)
    except urllib.error.URLError as error:
        print("Ontop is not answering at http://127.0.0.1:8080/sparql.", file=sys.stderr)
        print("From the repository root, after Docker is running:", file=sys.stderr)
        print("  docker compose down -v", file=sys.stderr)
        print("  docker compose up -d postgres ontop", file=sys.stderr)
        print(error, file=sys.stderr)
        return 1
    found = bindings(payload)
    print(json.dumps(payload, indent=2))
    problems = []
    for age, expected in EXPECTED.items():
        row = found.get(age)
        if row is None:
            problems.append(f"missing month {age}")
            continue
        if not str(row["value"]["value"]).startswith(expected["value"]):
            problems.append(f"month {age} value {row['value']['value']}")
        if row["locator"]["value"] != expected["locator"]:
            problems.append(f"month {age} locator {row['locator']['value']}")
        if row["document"]["value"] != expected["document"]:
            problems.append(f"month {age} document {row['document']['value']}")
        if row.get("pullDate", {}).get("value") != expected["pull"]:
            problems.append(f"month {age} pull date")
        if row.get("testDate", {}).get("value") != expected["test"]:
            problems.append(f"month {age} test date")
    if problems:
        print("Happy-flow answer did not match the Northstar report:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1
    print("Happy flow: NS-B2401 frozen RNA integrity is 97.0% at month 0 and 95.0% at month 12.")
    print("Both values cite NS-STR-101-02 and their report cells.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
