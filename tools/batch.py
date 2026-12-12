"""Render one batch of hand-posting reels.
Usage (repo root): python3 tools/batch.py DATE N
Input:  reels/DATE/jobs-bN.json  (list of {page, company, role, location, eligibility, salary?, last_date?, apply})
Output: reels/DATE/<page>-bN.mp4 (silent poster reels), per-job pages in docs/j/, updated docs/ page lists,
        reels/DATE/batch-N.json = [{page, video, caption, dm, link}] in send order, and reels/DATE/jobs.json (all batches)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); os.chdir(os.path.join(ROOT, "tools"))
import poster, job_pages
date, n = sys.argv[1], int(sys.argv[2])
day = os.path.join(ROOT, "reels", date)
PAGES = json.load(open("pages.json"))
jobs = json.load(open(os.path.join(day, f"jobs-b{n}.json")))
allf = os.path.join(day, "jobs.json")
everything = json.load(open(allf)) if os.path.exists(allf) else []
seen = {(j["company"], j["role"], j["page"]) for j in everything}
everything += [j for j in jobs if (j["company"], j["role"], j["page"]) not in seen]
json.dump(everything, open(allf, "w"), indent=1, ensure_ascii=False)
links = {(j["page"], j["company"], j["role"]): u for j, u in job_pages.build(date)}
out = []
for j in jobs:
    h = j["page"]; stem = f"{h.replace('.', '-')}-b{n}"
    f = poster.render(j, h, stem, day)
    cap = [f"{j['company']} is hiring: {j['role']} 🚀", "", f"📍 {j['location']}", f"🎓 {j['eligibility']}"]
    if j.get("salary"): cap.append(f"💰 {j['salary']}")
    if j.get("last_date"): cap.append(f"⏰ Last date: {j['last_date']}")
    cap += ["", "👉 Comment JOB and we'll DM you the official apply link.", "📩 Check your message requests after commenting.",
            "Free to apply. Never pay anyone for a job.", "", "💾 Save this & share with a friend who needs a job.",
            f"Follow @{h} for daily fresher jobs.", "", PAGES[h]["tags"]]
    link = links[(h, j["company"], j["role"])]
    dm = (f"Hi! 👋 {j['company']} is hiring: {j['role']}\n📍 {j['location']}\n🎓 {j['eligibility']}\n\n"
          f"Apply here (official link): {link}\n\nFree to apply. Never pay anyone for a job. All the best! 🚀")
    out.append({"page": h, "video": os.path.join(day, f), "caption": "\n".join(cap), "dm": dm, "link": link})
    print(h, f, flush=True)
json.dump(out, open(os.path.join(day, f"batch-{n}.json"), "w"), indent=1, ensure_ascii=False)
os.system(f"cd {ROOT} && python3 tools/build_pages.py > /dev/null")
print("batch", n, "reels:", len(out))
