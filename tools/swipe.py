"""Daily swipe (carousel) post: a cover plus one slide per opening, 1080x1350 JPEG."""
import os
from PIL import Image, ImageDraw, ImageFont

from PIL import Image, ImageDraw
import premium as P

W, H, M = 1080, 1350, 80
CW = W - 2 * M

def render(handle, page, jobs, out_dir):
    """Write the slides in the page's theme and return their file names."""
    th = P.THEMES.get(handle, P.THEMES["offcampus.jobs.india"])
    HEAD, BOLD, MED = P.face(th["head"], 0), P.face(th["body"], 1), P.face(th["body"], 2)
    al, text, muted, accent, ink = th["align"], th["text"], th["muted"], th["accent"], th["card_ink"]
    up = (lambda s: s.upper()) if th["upper"] else (lambda s: s)
    light = sum(th["bg"][0]) > 400
    base = P.backdrop(th).crop((0, 100, W, 100 + H))
    base.alpha_composite(P.orb(th["glow"][0], 560, 80 if light else 130), (0, 0), (300, 200))
    T = lambda s, f, size, **kw: P.block(s, f, size, w=CW, align=al, **kw)
    n, slides = len(jobs), []
    def new():
        im = base.copy(); slides.append(im)
        P.put(im, T("@" + handle, BOLD, 32, fill=muted, max_lines=1), M, 70)
        return im
    def stack(im, y, sprites):
        for sp, gap in sprites:
            P.put(im, sp, M, y); y += sp.height + gap
        return y

    im = new()
    stack(im, 250, [(T(str(n), HEAD, 300, grad=accent, max_lines=1), 20),
                    (T(up("openings for freshers"), HEAD, 92, fill=text, max_lines=3), 40),
                    (T(" · ".join(dict.fromkeys(j["company"] for j in jobs)), BOLD, 44, fill=muted, max_lines=3), 0)])
    P.put(im, T("Swipe  →", BOLD, 50, grad=accent, max_lines=1), M, H - 140)

    for i, j in enumerate(jobs, 1):
        im = new()
        im.alpha_composite(P.card(th, W - 100, H - 330, True), (50, 160))
        x, w = 110, W - 220
        def line(s, f, size, y, fill, gap, grad=None, lines=3):
            sp = P.block(s, f, size, w=w, fill=fill, grad=grad, max_lines=lines, lead=1.2)
            P.put(im, sp, x, y); return y + sp.height + gap
        y = line(f"{i} of {n}", BOLD, 32, 205, th["label"], 24)
        y = line(up(j["company"]), HEAD, 80, y, ink, 16, lines=2)
        y = line(j["role"], BOLD, 56, y, ink, 50)
        rows = [("Location", j["location"]), ("Who can apply", j["eligibility"])]
        if j.get("salary"): rows.append(("Pay", j["salary"].replace("Rs", "₹")))
        if j.get("last_date"): rows.append(("Last date", j["last_date"]))
        for k, v in rows:
            y = line(k.upper(), BOLD, 28, y, th["label"], 6)
            y = line(v, MED, 42, y, ink, 34)
        pill = P.grad_fill(W - 100, 100, accent)
        mask = Image.new("L", pill.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pill.width - 1, 99], radius=min(50, th["radius"] * 2), fill=255)
        pill.putalpha(mask); im.alpha_composite(pill, (50, H - 140))
        cta = P.block('Comment "JOB" for the link · Save & share', BOLD, 36, w=W - 160, max_lines=1,
                      fill=th["pill_ink"], align="center")
        P.put(im, cta, 80, H - 90 - cta.height / 2)

    stem, files = handle.replace(".", "-"), []
    for k, im in enumerate(slides, 1):
        files.append(f"{stem}-swipe-{k}.jpg"); im.convert("RGB").save(os.path.join(out_dir, files[-1]), quality=90)
    return files

def caption(handle, page, jobs):
    lines = [f"{len(jobs)} openings for freshers. Swipe, save, and send to a friend who is job hunting.", ""]
    lines += [f"{i}. {j['company']}: {j['role']} ({j['location']})" for i, j in enumerate(jobs, 1)]
    lines += ["", f"👉 Follow @{handle} and comment JOB. The apply link is DMed to followers only.",
              "Free to apply. Never pay anyone for a job.", "", page["tags"]]
    return "\n".join(lines)
