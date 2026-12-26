"""New Instagram followers since the last run.

    HANDLEHAUL_API_KEY=hh_test_... python examples/new_followers_diff.py natgeo

Instagram does not share follow dates, so we save the follower ids to a file and
compare on the next run (run it on a schedule, e.g. daily with cron).
The list does not promise an order, so this reads the whole list each time:
2 credits per 25 followers.
"""

import json
import pathlib
import sys

from handlehaul import HandleHaul

username = sys.argv[1] if len(sys.argv) > 1 else "natgeo"
snapshot = pathlib.Path(f"{username}-follower-ids.json")
MAX = 5000  # stop here (400 credits). Raise it for larger accounts.
hh = HandleHaul()

# Look the account up once and use its numeric id: ids skip the handle lookup credit.
user_id = hh.instagram.profile(username).data["id"]

# id -> username (ids never change)
now = {}
truncated = False
for page in hh.instagram.followers.pages(user_id, limit=MAX):
    now.update({u["id"]: u["username"] for u in page.data})
    truncated = truncated or page.truncated
if len(now) >= MAX:
    # A partial list cannot tell a new follower from an older one we did not read.
    sys.exit(f"@{username} has more than {MAX} followers: raise MAX to compare the whole list.")
if truncated:
    sys.exit(f"The list of @{username} ended early (meta.truncated), so there is nothing to compare. Try again later.")

known = set()

if snapshot.exists():
    known = set(json.loads(snapshot.read_text()))
    added = [name for uid, name in now.items() if uid not in known]
    if added:
        print(f"New followers of @{username}:")
        for u in added:
            print(f"  @{u}")
    else:
        print("No new followers.")
else:
    print(f"Saved {len(now)} followers of @{username}. Run again later to see who is new.")

# Note: an account missing from one call is NOT an unfollow (a page can be one row short).
# So keep the ids we already knew: if one comes back, it is not a new follower.
snapshot.write_text(json.dumps(sorted(known | set(now))))
