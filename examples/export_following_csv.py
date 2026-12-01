"""Export who an Instagram account follows to CSV, newest first.

    HANDLEHAUL_API_KEY=kd_test_... python examples/export_following_csv.py natgeo 1000

About 200 accounts a page, 1 credit a page.
"""

import csv
import sys

from handlehaul import HandleHaul

username = sys.argv[1] if len(sys.argv) > 1 else "natgeo"
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
hh = HandleHaul()

path = f"{username}-following.csv"
fields = ["position", "id", "username", "full_name", "is_verified", "is_private"]
rows = 0
with open(path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for user in hh.instagram.following.iterate(username, limit=limit):
        writer.writerow(user)
        rows += 1

print(f"Wrote {rows} rows to {path}")
