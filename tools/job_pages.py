"""One page per job, with the company name in the link:
https://praneethmusalagari-oss.github.io/jobcoro-social/j/<company>-<role>/"""
import json, os, re, sys, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://praneethmusalagari-oss.github.io/jobcoro-social/j/"
def slug(j):
    city = "wfh" if "home" in j["location"].lower() else re.split(r"[ /(,]", j["location"].strip())[0]
    s = re.sub(r"[^a-z0-9]+", "-", (j["company"] + " " + re.sub(r"\(.*?\)", "", j["role"]) + " " + city).lower()).strip("-")
    return s[:70].rstrip("-")
CSS = """body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f4f6fb;color:#111827}
.top{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:#fff;padding:34px 22px 28px}
.top small{font-size:16px;opacity:.9;font-weight:700;letter-spacing:.05em}.top h1{font-size:38px;margin:8px 0 4px}
.top h2{font-size:25px;margin:0;font-weight:700;opacity:.95}main{max-width:640px;margin:auto;padding:18px}
.card{background:#fff;border-radius:22px;padding:24px;box-shadow:0 2px 8px rgba(0,0,0,.06)}
.row{display:flex;gap:12px;padding:14px 0;border-bottom:1px solid #eef0f4;font-size:20px}.row b{min-width:120px;color:#1e3a8a}
.btn{display:block;text-align:center;margin:22px 0 10px;padding:22px;border-radius:18px;background:#16a34a;color:#fff;
text-decoration:none;font-weight:800;font-size:24px}.note{font-size:16px;color:#6b7280;text-align:center;line-height:1.5;margin:14px 6px 40px}"""
def page(j):
    e = html.escape
    rows = [("Company", j["company"]), ("Role", j["role"]), ("Location", j["location"]), ("Who can apply", j["eligibility"])]
    if j.get("salary"): rows.append(("Salary", j["salary"]))
    if j.get("last_date"): rows.append(("Last date", j["last_date"]))
    r = "".join(f'<div class="row"><b>{e(k)}</b><span>{e(v)}</span></div>' for k, v in rows)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(j['company'])} hiring: {e(j['role'])}</title><meta property="og:title" content="{e(j['company'])} is hiring: {e(j['role'])}">
<meta property="og:description" content="{e(j['location'])} · {e(j['eligibility'])} · Official apply link"><style>{CSS}</style></head><body>
<div class="top"><small>NOW HIRING · @{e(j['page'])}</small><h1>{e(j['company'])}</h1><h2>{e(j['role'])}</h2></div>
<main><div class="card">{r}<a class="btn" href="{e(j['apply'])}" rel="noopener">Apply on {e(j['company'])} official site →</a></div>
<p class="note">Free to apply. Never pay anyone for a job.<br>Part of the Jobcoro Network.</p></main></body></html>"""
def build(date):
    out = []
    for j in json.load(open(os.path.join(ROOT, "reels", date, "jobs.json"))):
        d = os.path.join(ROOT, "docs", "j", slug(j)); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w").write(page(j)); out.append((j, BASE + slug(j) + "/"))
    return out
if __name__ == "__main__":
    for j, u in build(sys.argv[1]): print(j["page"], u)
