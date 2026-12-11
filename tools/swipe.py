"""Daily swipe (carousel) post: a cover plus one slide per opening, 1080x1350 JPEG."""
import os
from PIL import Image, ImageDraw, ImageFont

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
def P(w, s): return ImageFont.truetype(F + f"Poppins-{w}.ttf", s)
def A(s): return ImageFont.truetype(F + "ArchivoBlack-Regular.ttf", s)
W, H, M = 1080, 1350, 80
INK, WHITE, GREY = (17, 24, 39), (255, 255, 255), (107, 114, 128)

def _bg(c1, c2):
    g = Image.new("RGB", (1, H))
    for y in range(H): g.putpixel((0, y), tuple(int(c1[i] + (c2[i] - c1[i]) * y / H) for i in range(3)))
    return g.resize((W, H))

def _wrap(d, text, f, w):
    out = [""]
    for word in text.split():
        c = (out[-1] + " " + word).strip()
        if d.textlength(c, font=f) <= w or not out[-1]: out[-1] = c
        else: out.append(word)
    return out

def _text(d, text, y, font, sizes, fill, x=M, w=W - 2 * M):
    for s in sizes:
        f = font(s); lines = _wrap(d, text, f, w)
        if len(lines) <= 3 and all(d.textlength(l, font=f) <= w for l in lines): break
    for line in lines:
        d.text((x, y), line, font=f, fill=fill); y += int(s * 1.2)
    return y

def render(handle, page, jobs, out_dir):
    """Write the slides and return their file names."""
    c1, c2 = tuple(page["color1"]), tuple(page["color2"])
    n, slides = len(jobs), []
    def new():
        im = _bg(c1, c2); d = ImageDraw.Draw(im); slides.append(im)
        # dark text shadow keeps the header readable on light gradients
        for off, col in ((2, (0, 0, 0)), (0, WHITE)):
            d.text((M + off, 70 + off), page["name"], font=P("Bold", 36), fill=col)
            d.text((M + off, 118 + off), "@" + handle, font=P("Medium", 28), fill=col)
        return d
    d = new()
    d.text((M, 300), str(n), font=A(300), fill=WHITE)
    y = _text(d, "OPENINGS FOR FRESHERS", 690, A, [96, 84], WHITE)
    _text(d, " · ".join(dict.fromkeys(j["company"] for j in jobs)), y + 30, lambda s: P("Bold", s), [48, 40], WHITE)
    d.text((M, H - 150), "Swipe  →", font=A(52), fill=WHITE)
    for i, j in enumerate(jobs, 1):
        d = new()
        d.rounded_rectangle([50, 220, W - 50, H - 150], radius=40, fill=WHITE)
        x, w = 100, W - 200
        d.text((x, 270), f"{i} of {n}", font=P("Bold", 32), fill=GREY)
        y = _text(d, j["company"], 330, A, [84, 68], INK, x, w)
        y = _text(d, j["role"], y + 20, A, [60, 52], INK, x, w) + 50
        rows = [("Location", j["location"]), ("Who can apply", j["eligibility"])]
        if j.get("salary"): rows.append(("Pay", j["salary"].replace("Rs", "₹")))
        if j.get("last_date"): rows.append(("Last date", j["last_date"]))
        for k, v in rows:
            d.text((x, y), k.upper(), font=P("Bold", 28), fill=GREY)
            y = _text(d, v, y + 44, lambda s: P("Medium", s), [44, 38], INK, x, w) + 30
        d.rounded_rectangle([50, H - 125, W - 50, H - 35], radius=24, fill=INK)
        cta = 'Comment "JOB" for the link · Save & share'
        d.text(((W - d.textlength(cta, font=P("Bold", 34))) / 2, H - 103), cta, font=P("Bold", 34), fill=WHITE)
    stem, files = handle.replace(".", "-"), []
    for k, im in enumerate(slides, 1):
        files.append(f"{stem}-swipe-{k}.jpg"); im.save(os.path.join(out_dir, files[-1]), quality=90)
    return files

def caption(handle, page, jobs):
    lines = [f"{len(jobs)} openings for freshers. Swipe, save, and send to a friend who is job hunting.", ""]
    lines += [f"{i}. {j['company']}: {j['role']} ({j['location']})" for i, j in enumerate(jobs, 1)]
    lines += ["", f"👉 Follow @{handle} and comment JOB. The apply link is DMed to followers only.",
              "Free to apply. Never pay anyone for a job.", "", page["tags"]]
    return "\n".join(lines)
