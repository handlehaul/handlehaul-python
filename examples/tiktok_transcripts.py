"""Transcripts of a TikTok account's newest videos.

    HANDLEHAUL_API_KEY=hh_test_... python examples/tiktok_transcripts.py tiktok 5

Fetches the account's posts (newest first, after any pinned ones), then the caption-based transcript of each
video. 1 credit per page of posts and 1 credit per transcript.
"""

import sys

from handlehaul import HandleHaul, HandleHaulError

handle = sys.argv[1] if len(sys.argv) > 1 else "tiktok"
count = int(sys.argv[2]) if len(sys.argv) > 2 else 5
hh = HandleHaul()

for video in hh.tiktok.posts.iterate(handle, limit=count):
    if video.get("media_type") != "video":
        continue
    views = (video.get("counts") or {}).get("views")
    print(f"\n{video['url']}  ({views} views)")
    try:
        transcript = hh.tiktok.transcript(video["id"]).data
    except HandleHaulError as e:
        print(f"  no transcript: {e.code}")
        continue
    if not transcript.get("available"):
        print("  (no captions on this video)")
        continue
    print("  " + transcript.get("text", "")[:300])
