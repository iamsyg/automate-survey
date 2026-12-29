"""Create synthetic browser-only demo data through the public local API."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--frontend", default="http://localhost:5173")
    parser.add_argument("--delay", type=int, default=30, help="Seconds until invitations become available")
    args = parser.parse_args()
    if urlparse(args.api).hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("The demo seeder only accepts a loopback API address.")
    if args.delay < 5:
        parser.error("--delay must be at least 5 seconds.")

    def request(path, data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(args.api.rstrip("/") + path, data=body, headers={"Content-Type": "application/json"})
        try:
            with urlopen(req, timeout=15) as response:
                return json.load(response)
        except (HTTPError, URLError) as exc:
            raise SystemExit(f"Local API request failed for {path.split('?')[0]}. Check the backend logs.") from exc

    name = "Synthetic MVP demonstration"
    surveys = request("/api/surveys?search=Synthetic%20MVP%20demonstration&page_size=100")["items"]
    survey = next((item for item in surveys if item["name"] == name), None)
    if survey is None:
        survey = request("/api/surveys", {"name": name, "status": "active", "survey_type": "household"})
    survey_id = survey["id"]
    existing = request(f"/api/surveys/{survey_id}/respondents")
    people = []
    for person_name in ("Synthetic Alice", "Synthetic Bob"):
        person = next((item for item in existing if item["full_name"] == person_name), None)
        if person is None:
            person = request(f"/api/surveys/{survey_id}/respondents", {"full_name": person_name})
        people.append(person)
    groups = request(f"/api/surveys/{survey_id}/groups")
    group = next((item for item in groups if item["group_name"] == "Synthetic household"), None)
    if group is None:
        group = request(f"/api/surveys/{survey_id}/groups", {"group_name": "Synthetic household"})
    members = {member["respondent_id"] for member in group["members"]}
    for person in people:
        if person["id"] not in members:
            request(f"/api/groups/{group['id']}/respondents", {"respondent_id": person["id"]})
    questions = request(f"/api/surveys/{survey_id}/questionnaire")["questions"]
    age = next(q for q in questions if q["question_key"] == "respondent_age")
    rules = request(f"/api/surveys/{survey_id}/reconciliation/rules")
    if not any(rule["question_id"] == age["id"] and rule["respondent_group_id"] == group["id"] for rule in rules):
        request(f"/api/surveys/{survey_id}/reconciliation/rules", {
            "question_id": age["id"], "respondent_group_id": group["id"],
        })
    scheduled = (datetime.now(timezone.utc) + timedelta(seconds=args.delay)).isoformat()
    print(f"Survey: {args.frontend.rstrip('/')}/surveys/{survey_id}")
    for person in people:
        call = request("/api/calls", {"survey_id": survey_id, "respondent_id": person["id"],
                                     "call_type": "survey", "scheduled_at": scheduled})
        print(f"{person['full_name']}: {args.frontend.rstrip('/')}/respond/{call['invite_token']}")
    print("Open both links and keep them open until ready. Use different ages to demonstrate a discrepancy.")


if __name__ == "__main__":
    main()
