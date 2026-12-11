"""Premium reel, one theme per page (themes.py). Hook (0-2.4s) -> eligibility checks that unlock one by one
-> payoff. 9 seconds, music from beds.py. Usage: render(job, handle, page_cfg, stem, out_dir)."""
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import render_reels as R
import beds
from themes import THEMES

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
FACES = {  # family: (headline file, weight), (body bold file, weight), (body regular file, weight)
    "inter": (("InterDisplay-Black.otf", 0), ("InterDisplay-SemiBold.otf", 0), ("Inter-Medium.otf", 0)),
    "mono": (("DejaVuSansMono-Bold.ttf", 0),) * 3,
    "lora": (("Lora-Variable.ttf", 700), ("Lora-Variable.ttf", 600), ("Lora-Variable.ttf", 500)),
    "anton": (("Anton-Regular.ttf", 0),) * 3,
    "montserrat": (("Montserrat[wght].ttf", 900), ("Montserrat[wght].ttf", 700), ("Montserrat[wght].ttf", 500)),
    "poppins": (("Poppins-Bold.ttf", 0), ("Poppins-Bold.ttf", 0), ("Poppins-Medium.ttf", 0)),
    "dm": (("DMSans-Variable.ttf", 900), ("DMSans-Variable.ttf", 700), ("DMSans-Variable.ttf", 500)),
    "fira": (("FiraSans-Black.ttf", 0),) * 3,
    "archivo": (("ArchivoBlack-Regular.ttf", 0),) * 3,
}
def face(family, role):
    fn, wght = FACES[family][role]
    def make(size):
        f = ImageFont.truetype(F + fn, size)
        if wght: f.set_variation_by_axes([40 if size > 40 else 14, wght] if fn.startswith("DMSans") else [wght])
        return f
    return make

W, H, FPS, DUR, BEAT = 1080, 1920, R.FPS, R.DUR, R.BEAT
L, RT, CW = 80, 940, 860
T_CHECK, T_CTA = BEAT * 5, BEAT * 13
T_ROW = [BEAT * 6, BEAT * 8.5, BEAT * 11]

def clamp(t): return max(0.0, min(1.0, t))
def ease(t): return 1 - (1 - clamp(t)) ** 3
_d = ImageDraw.Draw(Image.new("RGB", (4, 4)))

def lines_for(text, font, w):
    out = [""]
    for word in text.replace(" - ", "\u00a0- ").split(" "):   # a dash never starts a line
        c = (out[-1] + " " + word).strip()
        if _d.textlength(c, font=font) <= w or not out[-1]: out[-1] = c
        else: out.append(word)
    return out

def fit(text, fontf, size, w, max_lines):
    while True:
        f = fontf(size); ls = lines_for(text, f, w)
        if size <= 28 or (len(ls) <= max_lines and all(_d.textlength(l, font=f) <= w for l in ls)): return f, ls
        size -= 4

def grad_fill(w, h, stops):
    x = np.linspace(0, 1, w)[None, :] * 0.75 + np.linspace(0, 1, h)[:, None] * 0.25
    st = np.array(stops, float); at = np.linspace(0, 1, len(stops))
    rgb = np.stack([np.interp(x, at, st[:, i]) for i in range(3)], -1)
    return Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA")

def block(text, fontf, size, w=CW, max_lines=3, fill=(255, 255, 255), grad=None, lead=1.08, align="left"):
    """pre-rendered text sprite"""
    f, ls = fit(text, fontf, size, w, max_lines)
    asc, desc = f.getmetrics()
    lh = int(f.size * lead)
    im = Image.new("L", (w + 20, lh * (len(ls) - 1) + asc + desc), 0); d = ImageDraw.Draw(im)
    for i, l in enumerate(ls):
        d.text(((w - d.textlength(l, font=f)) / 2 if align == "center" else 0, i * lh), l, font=f, fill=255)
    out = grad_fill(*im.size, grad) if grad else Image.new("RGBA", im.size, tuple(fill) + (255,))
    out.putalpha(im); return out

def put(canvas, sprite, x, y, alpha=1.0, dy=0):
    if alpha <= 0.01: return
    s = sprite
    if alpha < 0.99:
        s = sprite.copy(); s.putalpha(sprite.getchannel("A").point(lambda v: int(v * alpha)))
    canvas.alpha_composite(s, (int(x), int(y + dy)))

def shine(canvas, sprite, x, y, phase):
    """a light sweep across gold lettering"""
    if not 0 <= phase <= 1: return
    w, h = sprite.size
    cx = -150 + (w + 300) * phase
    xs = np.arange(w)[None, :] + np.arange(h)[:, None] * 0.5
    band = np.clip(1 - np.abs(xs - cx) / 90, 0, 1) * 200
    a = (band * (np.asarray(sprite.getchannel("A")) / 255)).astype(np.uint8)
    s = Image.new("RGBA", (w, h), (255, 255, 255, 0)); s.putalpha(Image.fromarray(a))
    canvas.alpha_composite(s, (int(x), int(y)))

def orb(color, r, strength):
    n = r * 2
    yy, xx = np.mgrid[0:n, 0:n]
    dist = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    a = (np.clip(1 - dist, 0, 1) ** 1.8 * strength).astype(np.uint8)
    im = Image.new("RGBA", (n, n), tuple(color) + (0,)); im.putalpha(Image.fromarray(a)); return im

def backdrop(th):
    top, mid = th["bg"]
    yy, xx = np.mgrid[0:H, 0:W]
    v = np.clip(1 - np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.42) / H) ** 2) * 1.3, 0, 1)[..., None]
    base = np.array(top) + v * (np.array(mid) - np.array(top))
    base += np.random.default_rng(3).normal(0, 1.4, (H, W, 1))
    im = Image.new("RGB", (W, H)); im.paste(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB"))
    im = im.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    ac = tuple(th["accent"][0]); m = th["motif"]
    c = lambda a: ac + (a,)
    if m == "rings":
        for r in range(3): d.ellipse([W - 250 - r * 80, -250 - r * 80, W + 250 + r * 80, 250 + r * 80], outline=c(40), width=2)
    elif m == "grid":
        for x in range(0, W, 72): d.line([x, 0, x, H], fill=c(16))
        for y in range(0, H, 72): d.line([0, y, W, y], fill=c(16))
        for y in range(0, H, 6): d.line([0, y, W, y], fill=(0, 0, 0, 28))
    elif m == "frame":
        d.rectangle([34, 110, W - 34, 1660], outline=c(110), width=2); d.rectangle([46, 122, W - 46, 1648], outline=c(50), width=1)
    elif m == "beams":
        for x, wd, a in ((560, 150, 40), (790, 60, 70), (900, 20, 120)):
            d.polygon([(x, 0), (x + wd, 0), (x + wd - 520, H), (x - 520, H)], fill=c(a // 2))
    elif m == "arches":
        for r in range(4): d.arc([W / 2 - 330 - r * 70, 1450 - r * 70, W / 2 + 330 + r * 70, 2110 + r * 70], 180, 360, fill=c(70 - r * 12), width=3)
    elif m == "circles":
        d.ellipse([700, -190, 1260, 370], fill=(244, 122, 60, 120)); d.ellipse([-260, 1520, 380, 2160], fill=(222, 76, 92, 90))
        d.ellipse([850, 1380, 1000, 1530], outline=c(150), width=6)
    elif m == "waves":
        for k in range(7):
            pts = [(x, 1560 + k * 55 + 34 * math.sin(x / 120 + k * 0.7)) for x in range(0, W + 20, 20)]
            d.line(pts, fill=c(70 - k * 7), width=3)
    elif m == "dots":
        for x in range(40, W, 56):
            for y in range(40, H, 56):
                if x + (H - y) < 760 or (W - x) + y < 760: d.ellipse([x, y, x + 7, y + 7], fill=c(70))
    elif m == "blueprint":
        for x in range(0, W, 54): d.line([x, 0, x, H], fill=(255, 255, 255, 30 if x % 270 == 0 else 12))
        for y in range(0, H, 54): d.line([0, y, W, y], fill=(255, 255, 255, 30 if y % 270 == 0 else 12))
        d.ellipse([760, 1420, 1180, 1840], outline=(255, 255, 255, 50), width=2); d.line([700, 1630, W, 1630], fill=(255, 255, 255, 50))
        d.line([970, 1360, 970, H], fill=(255, 255, 255, 50))
    elif m == "stripes":
        d.rectangle([0, 0, 22, H], fill=c(255))
        for x in range(520, 1100, 46): d.polygon([(x, 1700), (x + 22, 1700), (x + 120, 1590), (x + 98, 1590)], fill=c(150))
    im.alpha_composite(ov)
    return im

def card(th, w, h, open_):
    """fact card: locked (dim placeholder) or open"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    kind, fill, ac, r = th["card"], tuple(th["card_fill"]), tuple(th["accent"][0]), min(th["radius"], h // 2)
    k = 1.0 if open_ else 0.45
    a = lambda v: int(v * k)
    box = [0, 0, w - 1, h - 1]
    if kind == "glass": d.rounded_rectangle(box, r, fill=fill + (a(28),), outline=(ac if open_ else fill) + (a(150 if open_ else 70),), width=2)
    elif kind == "solid": d.rounded_rectangle(box, r, fill=fill + (255 if open_ else 80,))
    elif kind == "outline": d.rounded_rectangle(box, r, fill=fill + (a(18),), outline=fill + (a(210),), width=3)
    elif kind == "line": d.line([0, h - 2, w, h - 2], fill=fill + (a(150),), width=2)
    elif kind == "bar":
        d.rounded_rectangle(box, r, fill=fill + (255 if open_ else 90,))
        d.rectangle([0, r // 2, 12, h - r // 2], fill=ac + (a(255),))
    if not open_:
        ph = (th["card_ink"] if kind not in ("line", "outline") else th["text"])
        ph = tuple(ph)
        d.rounded_rectangle([150, 100, 650, 130], radius=min(15, r), fill=ph + (36,))
        d.rounded_rectangle([150, 152, 470, 182], radius=min(15, r), fill=ph + (24,))
        d.ellipse([48, 86, 116, 154], outline=ph + (80,), width=4)
    return im

def tick(canvas, cx, cy, k, th):
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([cx - 34, cy - 34, cx + 34, cy + 34], radius=min(34, th["radius"]), fill=tuple(th["accent"][0]) + (255,))
    pts = [(cx - 15, cy + 1), (cx - 4, cy + 12), (cx + 17, cy - 11)]
    a = clamp(k * 2); b = clamp(k * 2 - 1)
    def mix(p, q, t): return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    d.line([pts[0], mix(pts[0], pts[1], a)], fill=tuple(th["pill_ink"]), width=8)
    if b > 0: d.line([pts[1], mix(pts[1], pts[2], b)], fill=tuple(th["pill_ink"]), width=8)

def progress(d, t, marks, th):
    ac = tuple(th["accent"][0]) + (255,); off = tuple(th["muted"]) + (255,)
    done = clamp(t / DUR)
    if th["bar"] == "line":
        d.rectangle([L, 152, L + CW, 156], fill=off); d.rectangle([L, 150, L + max(4, CW * done), 158], fill=ac)
    elif th["bar"] == "dots":
        x0 = W / 2 - 4 * 48 / 2 - 20
        for i in range(5):
            on = t >= marks[i]; x = x0 + i * 48
            d.ellipse([x, 144, x + 18, 162], fill=ac if on else off)
    else:
        seg = (CW - 4 * 12) / 5
        for i in range(5):
            x = L + i * (seg + 12); d.rectangle([x, 150, x + seg, 158], fill=off)
            k = clamp((t - marks[i]) / (marks[i + 1] - marks[i]))
            if k > 0.02: d.rectangle([x, 150, x + seg * k, 158], fill=ac)

def render(job, handle, page, stem, out_dir, tmp="/tmp/reel-tmp"):
    os.makedirs(tmp, exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    th = THEMES.get(handle, THEMES["offcampus.jobs.india"])
    HEAD, BOLD, MED = face(th["head"], 0), face(th["body"], 1), face(th["body"], 2)
    al, text, muted, accent = th["align"], th["text"], th["muted"], th["accent"]
    light = sum(th["bg"][0]) > 400
    up = (lambda s: s.upper()) if th["upper"] else (lambda s: s)
    base = backdrop(th)
    o1 = orb(th["glow"][0], 620, 80 if light else 135); o2 = orb(th["glow"][1], 520, 70 if light else 95)
    company, role = job["company"], job["role"]
    pay = job.get("salary", "").replace("Rs", "₹")
    third = ("Pay", pay) if pay else ("Last date", job["last_date"]) if job.get("last_date") else ("Cost to apply", "Free, on the official site")
    rows = [("Who can apply", job["eligibility"]), ("Location", job["location"]), third]
    T = lambda s, f, size, **kw: block(s, f, size, align=kw.pop("align", al), **kw)

    # scene 1: hook
    kicker = T("CLOSING SOON" if job.get("badge") == "CLOSING SOON" else "NOW HIRING FRESHERS", BOLD, 34, grad=accent, max_lines=1)
    if th["order"] == "role":   # role is the hero
        hero = T(up(role), HEAD, 150, max_lines=3, grad=accent, lead=1.08)
        second = T("at " + company, BOLD, 72, max_lines=2, fill=text)
    else:                       # company is the hero
        hero = T(up(company), HEAD, 210, max_lines=2, grad=accent, lead=1.04)
        second = T(role, BOLD, 74, max_lines=3, fill=text)
    h_ask = T(up("Can you apply?"), HEAD, 70, max_lines=1, fill=text)
    h_sub = T("3 quick checks. Stay till the end.", MED, 36, fill=muted, max_lines=1)
    # scene 2: checks
    c_title = T(up("Can you apply?"), HEAD, 92, max_lines=1, fill=text)
    c_sub = T(f"{company}  ·  {role}", MED, 34, fill=muted, max_lines=2, lead=1.25)
    row_h = 240
    ink = th["card_ink"]
    labels = [block(k.upper(), BOLD, 27, fill=th["label"], max_lines=1) for k, _ in rows]
    values = [block(v, BOLD, 50, w=CW - 200, max_lines=2, lead=1.18, fill=ink) for _, v in rows]
    locked, opened = card(th, CW, row_h, False), card(th, CW, row_h, True)
    # scene 3: payoff
    p_big = T(up("Eligible?"), HEAD, 170, max_lines=1, grad=accent)
    p_sub = T("Get the official apply link", BOLD, 56, max_lines=2, fill=text)
    mask = Image.new("L", (CW, 170), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, CW - 1, 169], radius=min(85, th["radius"] * 2), fill=255)
    pill = grad_fill(CW, 170, accent); pill.putalpha(mask)
    pt = block("Comment “JOB”", HEAD, 62, w=CW - 80, max_lines=1, fill=th["pill_ink"], align="center")
    pill.alpha_composite(pt, (40, (170 - pt.height) // 2))
    p_f1 = T(f"Follow @{handle}", BOLD, 44, max_lines=1, fill=text)
    p_f2 = T("The link is DMed to followers only", MED, 34, fill=muted, max_lines=1)
    rc1 = T(company, HEAD, 52, max_lines=1, fill=text); rc2 = T(role, MED, 34, max_lines=2, fill=muted, lead=1.2)
    head = T("@" + handle, BOLD, 30, max_lines=1, fill=muted)

    wav = f"{tmp}/{stem}.wav"; beds.make(wav, handle, sum(map(ord, stem)))
    out = f"{out_dir}/{stem}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    marks = [0, T_CHECK, T_ROW[1], T_ROW[2], T_CTA, DUR]
    first = None
    for fi in range(FPS * DUR):
        t = fi / FPS
        im = base.copy()
        im.alpha_composite(o1, (int(-420 + 130 * math.sin(t * 0.55)), int(80 + 110 * math.cos(t * 0.4))))
        im.alpha_composite(o2, (int(430 + 120 * math.cos(t * 0.5)), int(1020 + 130 * math.sin(t * 0.45))))
        progress(ImageDraw.Draw(im), t, marks, th)
        put(im, head, L, 188, 0.95)

        if t < T_CHECK + 0.25:                                  # ---- hook, readable from frame 0
            out_k = ease((t - (T_CHECK - 0.2)) / 0.35)
            a, lift = 1 - out_k, -140 * out_k
            drift = -14 * t
            total = 80 + hero.height + 20 + second.height + 60 + 250
            y = max(330, 880 - total / 2)
            put(im, kicker, L, y, a, lift + drift); y += 80
            put(im, hero, L, y, a, lift + drift)
            if a > 0.9: shine(im, hero, L, y + drift, (t - 0.25) / 0.9)
            y += hero.height + 20
            put(im, second, L, y, a, lift + drift); y += second.height + 40
            ln = ease((t - 0.5) / 0.6) * 220
            if a > 0.5 and ln > 2:
                x0 = W / 2 - 20 - ln / 2 if al == "center" else L
                ImageDraw.Draw(im).rectangle([x0, y + drift, x0 + ln, y + drift + 5], fill=tuple(accent[0]) + (255,))
            put(im, h_ask, L, y + 50, a * ease((t - BEAT * 2) / 0.3), lift + 40 * (1 - ease((t - BEAT * 2) / 0.3)))
            put(im, h_sub, L, y + 160, a * ease((t - BEAT * 3) / 0.3), lift)

        if T_CHECK - 0.05 <= t < T_CTA + 0.25:                   # ---- checks unlock one by one
            out_k = ease((t - (T_CTA - 0.15)) / 0.3); a = 1 - out_k; lift = -140 * out_k
            k = ease((t - T_CHECK) / 0.35)
            put(im, c_title, L, 370, a * k, lift + 60 * (1 - k))
            put(im, c_sub, L, 510, a * k, lift + 60 * (1 - k))
            y = 660
            for i in range(3):
                ki = ease((t - T_CHECK - 0.08 * i) / 0.4)
                o = ease((t - T_ROW[i]) / 0.3)
                off = lift + 90 * (1 - ki)
                put(im, locked, L, y, a * ki * (1 - o), off)
                if o > 0:
                    put(im, opened, L, y, a * o, off)
                    vy = y + (row_h - values[i].height - 44) / 2
                    put(im, labels[i], L + 150, vy, a * o, off + 20 * (1 - o))
                    put(im, values[i], L + 150, vy + 44, a * o, off + 30 * (1 - o))
                    if a > 0.6: tick(im, L + 82, int(y + off + row_h / 2), (t - T_ROW[i]) / 0.35, th)
                y += row_h + 34

        if t >= T_CTA:                                           # ---- payoff
            k = lambda d_: ease((t - T_CTA - d_) / 0.35)
            put(im, p_big, L, 450, k(0), 80 * (1 - k(0)))
            shine(im, p_big, L, 450, (t - T_CTA - 0.4) / 0.8)
            put(im, p_sub, L, 690, k(0.1), 60 * (1 - k(0.1)))
            put(im, rc1, L, 850, k(0.2), 60 * (1 - k(0.2))); put(im, rc2, L, 850 + rc1.height + 6, k(0.2), 60 * (1 - k(0.2)))
            ph = ((t - T_CTA) % BEAT) / BEAT
            sc = 1 + 0.03 * (1 - ease(ph * 2.5))
            pw, ph_ = int(CW * sc), int(170 * sc)
            put(im, pill.resize((pw, ph_), Image.BILINEAR), L - (pw - CW) / 2, 1130 - (ph_ - 170) / 2, k(0.3))
            put(im, p_f1, L, 1360, k(0.45)); put(im, p_f2, L, 1435, k(0.45))

        frame = im.convert("RGB")
        if first is None: first = frame
        if t > DUR - 0.25: frame = Image.blend(frame, first, ease((t - (DUR - 0.25)) / 0.25))  # seamless replay
        p.stdin.write(frame.tobytes())
    p.stdin.close(); p.wait()
    return os.path.basename(out)
