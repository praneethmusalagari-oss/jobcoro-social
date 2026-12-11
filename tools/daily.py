"""Render one day's reels from jobs.json and write posts.json for Buffer scheduling.

Usage (from the repo root):
    python3 tools/daily.py 2026-12-09

Input:  reels/<date>/jobs.json   - list of jobs, each with "page" (Instagram handle) and
        company, role, location, eligibility, [salary], [last_date], [badge], apply
Output: reels/<date>/<handle>-<n>.mp4 and reels/<date>/posts.json
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "tools"))
date = sys.argv[1]
day_dir = os.path.join(ROOT, "reels", date)
os.environ["REELS_DIR"] = day_dir
os.environ["TMP_DIR"] = "/tmp/reel-tmp"
import render_reels as R

PAGES = json.load(open("pages.json"))
CHANNELS = json.load(open("channels.json"))
RAW = "https://raw.githubusercontent.com/praneethmusalagari-oss/jobcoro-social/main/reels/"
THEMES = ["vivid", "night", "sunset", "paper", "ocean"]
SLOTS = ["09:00", "13:30", "19:00"]
day_no = datetime.date.fromisoformat(date).toordinal() if date[0].isdigit() else 0

def caption(j, p):
    lines = [f"{j['company']} is hiring: {j['role']} 🚀", "", f"📍 {j['location']}", f"🎓 {j['eligibility']}"]
    if j.get("salary"): lines.append(f"💰 {j['salary']}")
    if j.get("last_date"): lines.append(f"⏰ Last date: {j['last_date']}")
    lines += ["", f"👉 Follow @{j['page']} and comment JOB. The apply link is DMed to followers only.", "Free to apply. Never pay anyone for a job.",
              "", "Follow for daily verified fresher jobs.", "", p["tags"]]
    return "\n".join(lines)

jobs = json.load(open(os.path.join(day_dir, "jobs.json")))
order = list(PAGES)
TEST = json.load(open("opening_test.json")) if os.path.exists("opening_test.json") else None

def opening_for(h, pi, n):
    """A/B test: alternate openings by slot, flipping daily, so each page and time slot gets both."""
    if not TEST or not TEST["start"] <= date <= TEST["end"] or h not in TEST["pages"]: return "classic"
    return "direct" if (day_no + pi + n) % 2 == 0 else "classic"
count, posts = {}, []
for j in jobs:
    h = j["page"]
    if h not in PAGES: print("unknown page", h); continue
    n = count[h] = count.get(h, 0) + 1
    if n > len(SLOTS): print("extra job skipped for", h); continue
    pi = order.index(h)
    theme = PAGES[h].get("style", {}).get("theme") or THEMES[(day_no + pi + n) % len(THEMES)]
    stem = f"{h.replace('.', '-')}-{n}"
    opening = opening_for(h, pi, n)
    f = R.render(dict(j), n, stem=stem, theme=theme, hook=day_no + pi * 2 + n, opening=opening)
    hh, mm = map(int, SLOTS[n - 1].split(":"))
    h2, m2 = divmod(hh * 60 + mm + 4 * pi, 60)  # per-page stagger, rolls over the hour
    due = f"{date}T{h2:02d}:{m2:02d}:00+05:30"
    posts.append({"page": h, "channelId": CHANNELS.get(h), "dueAt": due, "theme": theme, "opening": opening,
                  "video": RAW + f"{date}/{f}", "text": caption(j, PAGES[h])})
    print(h, n, theme, f, flush=True)
json.dump(posts, open(os.path.join(day_dir, "posts.json"), "w"), indent=1, ensure_ascii=False)
print("posts:", len(posts), "| without Buffer channel:", [p["page"] for p in posts if not p["channelId"]])
