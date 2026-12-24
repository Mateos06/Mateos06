#!/usr/bin/env python3
"""Save the public contribution calendar to assets/data/contributions.json.

Uses GitHub's GraphQL API. Needs GITHUB_TOKEN; the token GitHub Actions provides
is enough. Nothing is written unless the response covers a full year.
"""
import json
import os
import urllib.request
from pathlib import Path

LOGIN = "Mateos06"
TARGET = Path(__file__).resolve().parents[1] / "data" / "contributions.json"
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionLevel}}}}}}"""


def parse(payload: dict) -> dict:
    if payload.get("errors"):
        raise SystemExit(f"GitHub returned errors: {payload['errors']}")
    calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [{"date": d["date"], "level": LEVELS[d["contributionLevel"]]}
            for week in calendar["weeks"] for d in week["contributionDays"]]
    if len(days) < 360:
        raise SystemExit(f"expected about 365 days, got {len(days)}; keeping the previous data")
    return {"total": calendar["totalContributions"], "days": days}


def main():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = parse(json.load(response))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"saved {len(data['days'])} days, {data['total']} contributions")


if __name__ == "__main__":
    main()
