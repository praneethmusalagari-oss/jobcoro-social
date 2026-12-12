"""Render one day's reels and swipe posts from jobs.json and write posts.json for Buffer scheduling.

Usage (from the repo root):
    python3 tools/daily.py 2026-12-09

Input:  reels/<date>/jobs.json   - list of jobs, each with "page" (Instagram handle) and
        company, role, location, eligibility, [salary], [last_date], [badge], apply
Output: reels/<date>/<handle>-<n>.mp4, <handle>-swipe-<n>.jpg and reels/<date>/posts.json
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT, "tools"))
date = sys.argv[1]
day_dir = os.path.join(ROOT, "reels", date)
os.environ["REELS_DIR"] = day_dir      # render_reels (imported by premium) reads these
os.environ["TMP_DIR"] = "/tmp/reel-tmp"
import premium
import swipe
import poster

PAGES = json.load(open("pages.json"))
CHANNELS = json.load(open("channels.json"))
RAW = "https://raw.githubusercontent.com/praneethmusalagari-oss/jobcoro-social/main/reels/"
SLOTS = ["09:00", "13:30", "19:00"]
SWIPE_SLOT = "16:00"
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
count, posts = {}, []

def due_at(slot, pi):
    hh, mm = map(int, slot.split(":"))
    h2, m2 = divmod(hh * 60 + mm + 4 * pi, 60)  # per-page stagger, rolls over the hour
    return f"{date}T{h2:02d}:{m2:02d}:00+05:30"

by_page, extra = {}, {}   # openings 1-3 become reels, 4-6 the swipe post
for j in jobs:
    h = j["page"]
    if h not in PAGES: print("unknown page", h); continue
    n = count[h] = count.get(h, 0) + 1
    if n > 2 * len(SLOTS): print("extra job skipped for", h); continue
    if n > len(SLOTS): extra.setdefault(h, []).append(j); continue
    pi = order.index(h)
    theme = premium.THEMES.get(h, premium.THEMES["offcampus.jobs.india"])["name"]
    stem = f"{h.replace('.', '-')}-{n}"
    f = poster.render(dict(j), h, stem, day_dir)   # poster format: readable in 2 seconds
    by_page.setdefault(h, []).append(j)
    posts.append({"page": h, "type": "reel", "channelId": CHANNELS.get(h), "dueAt": due_at(SLOTS[n - 1], pi), "theme": theme,
                  "video": RAW + f"{date}/{f}", "text": caption(j, PAGES[h])})
    print(h, n, theme, f, flush=True)
for h, today in by_page.items():
    js = extra.get(h, [])
    if len(js) < 2: print("swipe repeats the reel openings (too few extra ones) for", h); js = today
    if len(js) < 2: print("no swipe post (fewer than 2 openings) for", h); continue
    files = swipe.render(h, PAGES[h], js, day_dir)
    posts.append({"page": h, "type": "carousel", "channelId": CHANNELS.get(h), "dueAt": due_at(SWIPE_SLOT, order.index(h)),
                  "images": [RAW + f"{date}/{f}" for f in files], "text": swipe.caption(h, PAGES[h], js)})
    print(h, "swipe", len(files), "slides", flush=True)
json.dump(posts, open(os.path.join(day_dir, "posts.json"), "w"), indent=1, ensure_ascii=False)
print("posts:", len(posts), "| without Buffer channel:", [p["page"] for p in posts if not p["channelId"]])
