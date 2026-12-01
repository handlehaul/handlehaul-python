"""New Instagram followers since the last run.

    HANDLEHAUL_API_KEY=kd_test_... python examples/new_followers_diff.py natgeo

Instagram does not share follow dates, so we save the newest followers to a file
and compare on the next run (run it on a schedule, e.g. hourly with cron).
Followers come newest first, so the first pages hold every new follower.
"""

import json
import pathlib
import sys

from handlehaul import HandleHaul

username = sys.argv[1] if len(sys.argv) > 1 else "natgeo"
snapshot = pathlib.Path(f"{username}-followers.json")
hh = HandleHaul()

# Look the account up once and use its numeric id: ids skip the handle lookup credit.
user_id = hh.instagram.profile(username).data["id"]

# The newest 100 followers (4 pages of 25). Raise the limit for busy accounts.
latest = [u["username"] for u in hh.instagram.followers.iterate(user_id, limit=100)]

if snapshot.exists():
    known = set(json.loads(snapshot.read_text()))
    added = [u for u in latest if u not in known]
    if added:
        print(f"New followers of @{username}:")
        for u in added:
            print(f"  @{u}")
    else:
        print("No new followers.")
else:
    print(f"Saved the newest {len(latest)} followers of @{username}. Run again later to see who is new.")

# Note: an account missing from one call is NOT an unfollow (a page can be one row short).
snapshot.write_text(json.dumps(latest))
