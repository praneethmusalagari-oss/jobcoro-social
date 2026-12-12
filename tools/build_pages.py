"""Build one mobile 'Today's jobs' page per Instagram page (served by GitHub Pages from /docs).
Each job links straight to the official company careers page. Shows the last 4 days of jobs.
Usage: python3 tools/build_pages.py
"""
import json, os, glob, html, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = json.load(open(os.path.join(ROOT, "tools", "pages.json")))
DOCS = os.path.join(ROOT, "docs"); os.makedirs(DOCS, exist_ok=True)

days = sorted([d for d in os.listdir(os.path.join(ROOT, "reels")) if d[:2] == "20"], reverse=True)[:4]
by_page = {h: [] for h in PAGES}
for d in days:
    f = os.path.join(ROOT, "reels", d, "jobs.json")
    if not os.path.exists(f): continue
    for j in json.load(open(f)):
        if j.get("page") in by_page and j.get("apply"):
            by_page[j["page"]].append((d, j))
for h in by_page:  # a repeated opening is listed once, under its newest day
    seen = set()
    by_page[h] = [x for x in by_page[h] if not (x[1]["apply"] in seen or seen.add(x[1]["apply"]))]
for h in by_page: by_page[h].sort(key=lambda x: (x[0], not x[1].get('closed')), reverse=True)

def esc(x): return html.escape(str(x or ""))

def nice(d):
    dt = datetime.date.fromisoformat(d)
    return dt.strftime("%d %b %Y")

CSS = """*{box-sizing:border-box}body{margin:0;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
background:#f4f4f7;color:#111827}header{padding:36px 22px 30px;color:#fff;background:linear-gradient(135deg,var(--c1),var(--c2))}
h1{margin:0 0 6px;font-size:32px}header p{margin:0;opacity:.95;font-size:18px}main{padding:16px;max-width:640px;margin:auto}
.day{font-size:16px;font-weight:700;color:#6b7280;margin:18px 4px 8px;text-transform:uppercase;letter-spacing:.04em}
.card{background:#fff;border-radius:22px;padding:24px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.06)}
.co{font-size:28px;font-weight:800}.role{color:var(--c1);font-weight:800;font-size:22px;margin:4px 0 14px}
.row{font-size:19px;margin:8px 0;color:#374151}.btn{display:block;text-align:center;margin-top:18px;padding:20px;border-radius:16px;font-size:21px;
background:var(--c1);color:#fff;text-decoration:none;font-weight:700}.note{font-size:16px;color:#6b7280;text-align:center;margin:20px 8px 40px;line-height:1.5}
.badge{display:inline-block;background:#fde68a;color:#92400e;font-size:14px;font-weight:800;padding:3px 8px;border-radius:99px;margin-bottom:8px}"""

for h, p in PAGES.items():
    c1 = "rgb(%d,%d,%d)" % tuple(p["color1"]); c2 = "rgb(%d,%d,%d)" % tuple(p["color2"])
    items = by_page[h]; body = []; last = None
    for d, j in items:
        if d != last: body.append(f'<div class="day">{"Today" if d == days[0] else nice(d)}</div>'); last = d
        rows = [f'📍 {esc(j["location"])}', f'🎓 {esc(j["eligibility"])}']
        if j.get("salary"): rows.append(f'💰 {esc(j["salary"])}')
        if j.get("last_date"): rows.append(f'⏰ Last date: {esc(j["last_date"])}')
        badge = f'<div class="badge">{esc(j["badge"])}</div>' if j.get("badge") else ""
        if j.get("closed"):
            body.append(f'<div class="card" style="opacity:.6"><div class="badge" style="background:#e5e7eb;color:#374151">OPENING CLOSED</div><div class="co">{esc(j["company"])}</div><div class="role">{esc(j["role"])}</div><div class="row">This opening has closed. See their other openings:</div><a class="btn" style="background:#6b7280" href="{esc(j.get("careers") or j["apply"])}" target="_blank" rel="noopener">{esc(j["company"])} careers →</a></div>')
            continue
        body.append(f'<div class="card">{badge}<div class="co">{esc(j["company"])}</div><div class="role">{esc(j["role"])}</div>'
                    + "".join(f'<div class="row">{r}</div>' for r in rows)
                    + f'<a class="btn" href="{esc(j["apply"])}" target="_blank" rel="noopener">Apply on official site →</a></div>')
    if not items: body.append('<div class="card">New jobs are posted every day. Check back soon!</div>')
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(p['name'])} - Today's jobs</title><style>:root{{--c1:{c1};--c2:{c2}}}{CSS}</style></head><body>
<header><h1>{esc(p['name'])}</h1><p>@{esc(h)} · Fresher jobs, updated daily</p></header><main>{''.join(body)}
<div class="note">Every job links to the company's official careers page.<br>Free to apply. Never pay anyone for a job.</div></main></body></html>"""
    out = os.path.join(DOCS, h.replace(".", "-")); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w").write(page)
open(os.path.join(DOCS, ".nojekyll"), "w").write("")
print("built", len(PAGES), "pages from days", days)
