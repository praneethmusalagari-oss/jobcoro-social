"""Jobcoro reel renderer: bold job reels (1080x1920, 9s) with built-in music. No Claude needed to run."""
import json, os, subprocess, textwrap, wave, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = os.environ.get("FONTS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")) + "/"
def P(w, s): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", s)
_FONTS = {"archivo": ("ArchivoBlack-Regular.ttf", None), "anton": ("Anton-Regular.ttf", None),
          "fira": ("FiraSans-Black.ttf", None), "montserrat": ("Montserrat[wght].ttf", 900),
          "bitter": ("Bitter[wght].ttf", 850)}
STYLE = {"font": "archivo", "radius": 44, "cta": 'COMMENT "JOB"'}
_fcache = {}
def ARC(s):
    key = (STYLE["font"], s)
    if key not in _fcache:
        fn, w = _FONTS.get(STYLE["font"], _FONTS["archivo"])
        f = ImageFont.truetype(GF + fn, s)
        if w:
            try: f.set_variation_by_axes([w])
            except Exception: pass
        _fcache[key] = f
    return _fcache[key]

W, H, FPS, DUR = 1080, 1920, 30, 9
OUT = os.environ.get("REELS_DIR", "./reels"); os.makedirs(OUT, exist_ok=True)
TMP = os.environ.get("TMP_DIR", "./tmp"); os.makedirs(TMP, exist_ok=True)
SAFE_L, SAFE_R = 70, 930          # keep clear of Instagram's right-side buttons
SAFE_TOP, SAFE_BOT = 150, 1580     # keep clear of top bar and bottom caption area

# page: (display name, gradient start, gradient end, accent for highlights)
PAGES = {
    "itfresher.jobs":       ("Software Fresher Jobs", (37, 99, 235),  (14, 165, 233), (250, 204, 21)),
    "offcampus.jobs.india": ("Off Campus Jobs",       (124, 58, 237), (219, 39, 119), (253, 224, 71)),
    "fresherjobs.daily":    ("Fresher Jobs Daily",    (5, 150, 105),  (16, 185, 129), (255, 255, 255)),
    "freshers.hiringnow":   ("Freshers Hiring Now",   (225, 29, 72),  (249, 115, 22), (255, 241, 118)),
    "graduatejobs.hub":     ("Graduate Jobs Hub",     (67, 56, 202),  (147, 51, 234), (110, 231, 183)),
    "nonit.fresherjobs":    ("Non-IT Fresher Jobs",   (234, 88, 12),  (245, 158, 11), (255, 255, 255)),
    "bpo.fresherjobs":      ("BPO Fresher Jobs",      (13, 148, 136), (8, 145, 178),  (254, 240, 138)),
}
PAGE_STYLE = {}
if os.path.exists(os.environ.get("PAGES_FILE", "pages.json")):
    for k, v in json.load(open(os.environ.get("PAGES_FILE", "pages.json"))).items():
        PAGES[k] = (v["name"], tuple(v["color1"]), tuple(v["color2"]), tuple(v["accent"]))
        PAGE_STYLE[k] = v.get("style", {})
INK = (17, 24, 39); WHITE = (255, 255, 255); MUTED = (107, 114, 128)
# visual themes, rotated so pages don't look copy-pasted
THEMES = {
 "vivid": dict(card_bg=WHITE, card_ink=INK, card_muted=MUTED, divider=(229, 231, 235), head=WHITE),
 "night": dict(card_bg=(24, 24, 32), card_ink=WHITE, card_muted=(156, 163, 175), divider=(55, 55, 70), head=WHITE),
 "paper": dict(card_bg=None, card_ink=WHITE, card_muted=(235, 235, 245), divider=(255, 255, 255), head=INK),
 "sunset": dict(card_bg=WHITE, card_ink=INK, card_muted=MUTED, divider=(229, 231, 235), head=WHITE),
 "ocean": dict(card_bg=WHITE, card_ink=INK, card_muted=MUTED, divider=(229, 231, 235), head=WHITE),
}
TH = dict(THEMES["vivid"], name="vivid")
def set_theme(name, c1, c2):
    TH.clear(); TH.update(THEMES[name]); TH["name"] = name
    if name == "paper": TH["card_bg"] = c1
    return {"vivid": (c1, c2),
            "night": (tuple(int(v * 0.12) + 8 for v in c1), tuple(int(v * 0.30) + 10 for v in c2)),
            "paper": ((250, 247, 240), tuple(int(240 + (v - 240) * 0.18) for v in c2)),
            "sunset": ((244, 63, 94), (251, 146, 60)),
            "ocean": ((8, 47, 73), (14, 165, 233))}[name]
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def back(t, s=1.7):
    t = max(0.0, min(1.0, t)); t -= 1; return t * t * ((s + 1) * t + s) + 1

def gradient(c1, c2):
    y, x = np.mgrid[0:H, 0:W]
    t = ((x / W) * 0.35 + (y / H) * 0.65)[..., None]
    arr = (np.array(c1) * (1 - t) + np.array(c2) * t).astype(np.uint8)
    return Image.fromarray(arr, "RGB")

def bg_frame(base, t, acc):
    im = base.copy().convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i, (cx, cy, r, sp) in enumerate([(880, 300, 260, 0.6), (150, 1500, 320, 0.45), (950, 1650, 180, 0.8)]):
        dx = 40 * math.sin(t * sp + i); dy = 30 * math.cos(t * sp * 0.8 + i)
        d.ellipse([cx - r + dx, cy - r + dy, cx + r + dx, cy + r + dy], fill={'paper': tuple(acc) + (70,), 'night': tuple(acc) + (34,)}.get(TH['name'], (255, 255, 255, 26)))
    for gx in range(0, W, 60):                     # dotted texture
        for gy in range(0, H, 60):
            d.ellipse([gx, gy, gx + 4, gy + 4], fill=(255, 255, 255, 18))
    return Image.alpha_composite(im, ov)

def header(d, page, name, acc):
    d.ellipse([SAFE_L, SAFE_TOP + 10, SAFE_L + 70, SAFE_TOP + 80], fill=WHITE if TH["head"] == WHITE else INK)
    ini = "".join(w[0] for w in name.split()[:2]).upper()
    f = P("Bold", 28); tw = d.textlength(ini, font=f)
    d.text((SAFE_L + 35 - tw / 2, SAFE_TOP + 26), ini, font=f, fill=INK if TH["head"] == WHITE else WHITE)
    d.text((SAFE_L + 90, SAFE_TOP + 12), name, font=P("Bold", 32), fill=TH["head"])
    d.text((SAFE_L + 90, SAFE_TOP + 52), "@" + page, font=P("Medium", 24), fill=TH["head"])

def hl_line(im, text, font, x, y, box, ink, scale):
    """caption-style highlighted text with a pop animation"""
    if scale <= 0.02: return 0
    d0 = ImageDraw.Draw(im)
    tw = d0.textlength(text, font=font); bb = font.getbbox("Ag"); th = bb[3] - bb[1]
    padx, pady = 26, 16
    layer = Image.new("RGBA", (int(tw + 2 * padx), int(th + 2 * pady + 10)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([0, 0, layer.width - 1, layer.height - 1], radius=min(18, STYLE["radius"]), fill=box)
    ld.text((padx, pady - bb[1]), text, font=font, fill=ink)
    w2, h2 = max(1, int(layer.width * scale)), max(1, int(layer.height * scale))
    layer = layer.resize((w2, h2), Image.LANCZOS)
    im.alpha_composite(layer, (int(x), int(y + (layer.height - h2) / 2)))
    return th + 2 * pady + 10

def _tail(job):
    if job.get("last_date"):
        return "APPLY BY " + " ".join(job["last_date"].split()[:2]).rstrip(",").upper()
    if job.get("salary"):
        return job["salary"].replace("Rs", "₹").upper()
    loc = job["location"].split("/")[0].split("(")[0].strip()
    return ("IN " + loc).upper() if len(loc) <= 14 else "APPLY TODAY"

HOOK_VARIANT = [0]
def hook_lines(job):
    c = job["company"]; v = HOOK_VARIANT[0] % 5
    return [["FRESHERS!", f"{c} is hiring", _tail(job)],
            ["NO EXPERIENCE?", f"{c} wants freshers", _tail(job)],
            ["LOOKING FOR A JOB?", f"{c} is hiring", _tail(job)],
            ["JOB ALERT!", f"{c} is hiring now", _tail(job)],
            ["DON'T MISS THIS", f"{c} is hiring", _tail(job)]][v]

def fit(text, max_w, sizes, fontf, d):
    for s in sizes:
        f = fontf(s)
        if d.textlength(text, font=f) <= max_w: return f, [text]
    f = fontf(sizes[-1])
    lines = []; cur = ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= max_w: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return f, lines

def icon(d, kind, cx, cy, col):
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=col)
    w = WHITE
    if kind == "pin":
        d.ellipse([cx - 13, cy - 18, cx + 13, cy + 8], fill=w); d.polygon([(cx - 11, cy + 2), (cx + 11, cy + 2), (cx, cy + 20)], fill=w)
        d.ellipse([cx - 5, cy - 10, cx + 5, cy], fill=col)
    elif kind == "cap":
        d.polygon([(cx - 22, cy - 4), (cx, cy - 16), (cx + 22, cy - 4), (cx, cy + 8)], fill=w)
        d.rectangle([cx - 12, cy + 2, cx + 12, cy + 14], fill=w); d.line([cx + 18, cy - 4, cx + 18, cy + 14], fill=w, width=3)
    elif kind == "money":
        f = P("Bold", 38); tw = d.textlength("₹", font=f); d.text((cx - tw / 2, cy - 27), "₹", font=f, fill=w)
    elif kind == "cal":
        d.rounded_rectangle([cx - 18, cy - 14, cx + 18, cy + 18], radius=4, outline=w, width=4)
        d.rectangle([cx - 18, cy - 14, cx + 18, cy - 4], fill=w)
        d.line([cx - 9, cy - 22, cx - 9, cy - 10], fill=w, width=4); d.line([cx + 9, cy - 22, cx + 9, cy - 10], fill=w, width=4)

def c_icon(c): return tuple(min(255, int(v * 1.25)) for v in c)

def build_card(job, col, acc):
    """render the white job card once; return image (RGBA)"""
    cw = SAFE_R - SAFE_L; tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    inner = cw - 2 * 56
    cf, clines = fit(job["company"], inner - 0, [92, 84, 76, 68, 60], ARC, tmp)
    rf, rlines = fit(job["role"], inner, [52, 48, 44], lambda s: P("Bold", s), tmp)
    rows = [("pin", "Location", job["location"]), ("cap", "Who can apply", job["eligibility"])]
    if job.get("salary"): rows.append(("money", "Salary", job["salary"].replace("Rs", "₹")))
    if job.get("last_date"): rows.append(("cal", "Last date", job["last_date"]))
    vf = P("Medium", 36); lf = P("Bold", 22)
    wrapped = []
    for k, lab, v in rows:
        _, vl = fit(v, inner - 100, [36], lambda s: P("Medium", s), tmp); wrapped.append((k, lab, vl))
    h = 56 + 54 + 20 + len(clines) * (cf.size + 8) + 6 + len(rlines) * (rf.size + 14) + 30 + 2 + 30
    for _, _, vl in wrapped: h += 34 + len(vl) * 48 + 30
    h += 26
    card = Image.new("RGBA", (cw, h), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, cw - 1, h - 1], radius=STYLE["radius"], fill=TH["card_bg"])
    x = 56; y = 56
    badge = job.get("badge", "NOW HIRING"); bfnt = P("Bold", 26); bw = d.textlength(badge, font=bfnt)
    bcol = acc if TH["name"] in ("night", "paper") else col
    d.rounded_rectangle([x, y, x + bw + 44, y + 54], radius=27, fill=bcol)
    d.text((x + 22, y + 10), badge, font=bfnt, fill=INK if bcol == acc else WHITE); y += 54 + 20
    for ln in clines: d.text((x, y), ln, font=cf, fill=TH["card_ink"]); y += cf.size + 8
    y += 6
    for ln in rlines: d.text((x, y), ln, font=rf, fill=acc if TH["name"] in ("night", "paper") else col); y += rf.size + 14
    y += 30; d.line([x, y, cw - 56, y], fill=TH["divider"], width=2); y += 32
    for k, lab, vl in wrapped:
        icon(d, k, x + 34, y + 40, INK if TH["name"] == "paper" else (c_icon(col) if TH["name"] == "night" else col))
        d.text((x + 96, y), lab.upper(), font=lf, fill=TH["card_muted"]); y += 34
        for ln in vl: d.text((x + 96, y), ln, font=vf, fill=TH["card_ink"]); y += 48
        y += 30
    return card

def cta_bubble(acc, col):
    f = ARC(50); tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    t1 = "FOLLOW + " + STYLE["cta"]; t2 = "Apply link is DMed to followers only"
    while tmp.textlength(t1, font=f) > SAFE_R - SAFE_L - 90: f = ARC(f.size - 2)
    w = int(max(tmp.textlength(t1, font=f), tmp.textlength(t2, font=P("Medium", 32))) + 90)
    h = 170
    b = Image.new("RGBA", (w, h + 34), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.rounded_rectangle([0, 0, w - 1, h], radius=min(40, STYLE["radius"]), fill=INK)
    d.polygon([(70, h - 2), (120, h - 2), (66, h + 32)], fill=INK)
    d.text((45, 26), t1, font=f, fill=acc)
    d.text((45, 104), t2, font=P("Medium", 32), fill=WHITE)
    return b


BPM = 124; BEAT = 60 / BPM
T_HOOK = [BEAT * 0.3, BEAT * 1.3, BEAT * 2.3]
T_CARD = BEAT * 5            # card slam
T_ROWS = BEAT * 6            # rows start
T_CTA  = BEAT * 13           # CTA slam
IMPACTS = T_HOOK + [T_CARD, T_CTA]

def direct_hook(job, styles):
    """Opening B: role, company and the key fact, all readable from the first frame."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    max_w = SAFE_R - SAFE_L - 60
    def block(text, sizes, fontf, style):
        f, lines = fit(text, max_w, sizes, fontf, d)
        while max(d.textlength(l, font=f) for l in lines) > max_w: f = fontf(f.size - 4)
        if len(lines) == 2:  # balance the two lines so a single word is never left on its own
            w = text.split()
            lines = min(([" ".join(w[:i]), " ".join(w[i:])] for i in range(1, len(w))),
                        key=lambda ls: max(d.textlength(l, font=f) for l in ls))
        return [(l, f, style) for l in lines]
    pay = job.get("salary", "").replace("Rs", "₹")
    groups = [block(job.get("badge", "NOW HIRING"), [48], ARC, styles[0]),
              block(job["role"].upper(), [128, 112, 100, 88], ARC, styles[1]),
              block("at " + job["company"], [76, 68, 60], ARC, styles[2]),
              block(pay or job["eligibility"], [54, 48, 44], ARC, styles[0]),
              block(job["location"], [42, 38], lambda s: P("Bold", s), styles[1])]
    def height(f): bb = f.getbbox("Ag"); return bb[3] - bb[1] + 42
    total = sum(height(f) + 8 for g in groups for _, f, _ in g) + 30 * (len(groups) - 1)
    y = max(SAFE_TOP + 140, (SAFE_TOP + 110 + SAFE_BOT - total) // 2)
    for g in groups:
        for line, f, (box, ink) in g:
            y += hl_line(layer, line, f, SAFE_L, y, box, ink, 1.0) + 8
        y += 30
    return layer

def render(job, idx, stem=None, theme=None, hook=0, opening="classic"):
    HOOK_VARIANT[0] = hook
    ps = PAGE_STYLE.get(job["page"], {})
    STYLE.update({"font": ps.get("font", "archivo"), "radius": ps.get("radius", 44), "cta": ps.get("cta", 'COMMENT "JOB"')})
    theme = theme or ps.get("theme", "vivid")
    name, c1, c2, acc = PAGES[job["page"]]
    g1, g2 = set_theme(theme, c1, c2)
    base = gradient(g1, g2); col = c1
    card = build_card(job, col, acc); bubble = cta_bubble(acc, col)
    total = card.height + 40 + bubble.height
    top_y = max(SAFE_TOP + 130, (SAFE_TOP + 110 + SAFE_BOT - total) // 2)
    if top_y + total > SAFE_BOT:
        s = (SAFE_BOT - (SAFE_TOP + 120) - 40 - bubble.height) / card.height
        card = card.resize((int(card.width * s), int(card.height * s)), Image.LANCZOS)
        top_y = SAFE_TOP + 120
    card_y = top_y; bub_y = card_y + card.height + 40
    shadow = Image.new("RGBA", (card.width + 80, card.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([40, 50, card.width + 40, card.height + 40], radius=STYLE["radius"], fill=(0, 0, 0, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    hooks = hook_lines(job); hfonts = [ARC(70), ARC(92), ARC(84)]
    styles = [(acc, INK), (WHITE, INK), (INK, acc)]
    if theme == "paper": styles = [(c1, WHITE), (INK, WHITE), (c1, WHITE)]
    arrow = c1 if theme == "paper" else acc
    direct = direct_hook(job, styles) if opening == "direct" else None
    impacts = [T_CARD, T_CTA] if direct else IMPACTS
    stem = stem or f"{job['page'].replace('.', '-')}-reel-{idx}"
    wav = f"{TMP}/{stem}.wav"; music(wav, sum(map(ord, stem)), ps.get("music"))
    out = f"{OUT}/{stem}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    rng = np.random.default_rng(7)
    # stripes layer that scrolls
    stripes = Image.new("RGBA", (W + 400, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(stripes)
    for x in range(-H, W + 400, 90):
        sd.polygon([(x, H), (x + 40, H), (x + 40 + H, 0), (x + H, 0)], fill=(255, 255, 255, 14))
    for fi in range(FPS * DUR):
        t = fi / FPS
        im = bg_frame(base, t, acc)
        im.alpha_composite(stripes.crop((int((t * 160) % 90), 0, int((t * 160) % 90) + W, H)))
        d = ImageDraw.Draw(im)
        header(d, job["page"], name, acc)
        # ---- HOOK: lines slam in on the beat
        if direct and t < T_CARD + 0.15:
            gone = ease((t - (T_CARD - 0.12)) / 0.2)
            if gone < 1: im.alpha_composite(direct, (-int(gone * W), 0))
        elif not direct and t < T_CARD + 0.15:
            gone = ease((t - (T_CARD - 0.12)) / 0.2)
            y = 700
            for i, line in enumerate(hooks):
                k = (t - T_HOOK[i]) / 0.18
                if k < 0: break
                sc = 1.0 + 0.7 * (1 - ease(k))          # zoom slam from 1.7x to 1x
                sc *= (1 - gone)
                f = hfonts[i]
                while d.textlength(line, font=f) > SAFE_R - SAFE_L - 60: f = ARC(f.size - 4)
                # pulse the last line on each beat
                if i == 2 and k > 1:
                    ph = ((t - T_HOOK[2]) % BEAT) / BEAT; sc *= 1 + 0.05 * (1 - ease(ph * 3))
                hgt = hl_line(im, line, f, SAFE_L, y, styles[i][0], styles[i][1], sc)
                y += (hgt or f.size + 42) + 22
        # ---- CARD: whips up with overshoot
        if t >= T_CARD - 0.1:
            a = back((t - (T_CARD - 0.1)) / 0.35, 1.4)
            yoff = int((1 - a) * 1100)
            # rows reveal: cover the lower part of the card and wipe it away row by row
            c2im = card.copy()
            reveal = ease((t - T_ROWS) / (BEAT * 4))
            cut = int(c2im.height * (0.34 + 0.66 * reveal))
            if cut < c2im.height:
                ImageDraw.Draw(c2im).rectangle([0, cut, c2im.width, c2im.height], fill=(0, 0, 0, 0))
                ImageDraw.Draw(c2im).rounded_rectangle([0, cut - STYLE["radius"], c2im.width - 1, cut], radius=STYLE["radius"], fill=TH["card_bg"])
            sh = shadow.crop((0, 0, shadow.width, min(shadow.height, cut + 60))) if cut < c2im.height else shadow
            im.alpha_composite(sh, (SAFE_L - 40, card_y - 40 + yoff))
            im.alpha_composite(c2im, (SAFE_L, card_y + yoff))
        # ---- CTA bubble slam + beat bounce
        if t >= T_CTA:
            k = (t - T_CTA) / 0.2
            sc = 1.0 + 0.6 * (1 - ease(k))
            ph = ((t - T_CTA) % BEAT) / BEAT; sc *= 1 + 0.06 * (1 - ease(ph * 3)) if k > 1 else 1
            bw, bh = int(bubble.width * sc), int(bubble.height * sc)
            im.alpha_composite(bubble.resize((bw, bh), Image.BILINEAR), (SAFE_L - (bw - bubble.width) // 2, bub_y - (bh - bubble.height) // 2))
            # arrow pointing to the comment button (right side)
            if k > 1:
                bob = int(14 * math.sin((t - T_CTA) * 2 * math.pi / BEAT))
                ax, ay = 960, 1480 + bob
                d.polygon([(ax - 30, ay - 40), (ax + 30, ay - 40), (ax, ay + 10)], fill=arrow)
                d.rectangle([ax - 10, ay - 90, ax + 10, ay - 38], fill=arrow)
        frame = im.convert("RGB")
        # ---- global beat zoom-pulse + impact shake + flash
        ph = (t % BEAT) / BEAT
        z = 1 + 0.018 * (1 - ease(ph * 2.5))
        imp = min([abs(t - x) if t >= x else 9 for x in impacts])
        if imp < 0.18:
            z += 0.035 * (1 - imp / 0.18)
        if z > 1.001:
            cw_, ch_ = int(W / z), int(H / z)
            sx = (W - cw_) // 2; sy = (H - ch_) // 2
            if imp < 0.15:
                amp = int(16 * (1 - imp / 0.15)); sx += int(rng.integers(-amp, amp + 1)); sy += int(rng.integers(-amp, amp + 1))
                sx = max(0, min(W - cw_, sx)); sy = max(0, min(H - ch_, sy))
            frame = frame.crop((sx, sy, sx + cw_, sy + ch_)).resize((W, H), Image.BILINEAR)
        if imp < 0.08:
            frame = Image.blend(frame, Image.new("RGB", (W, H), WHITE), 0.55 * (1 - imp / 0.08))
        p.stdin.write(frame.tobytes())
    p.stdin.close(); p.wait()
    return os.path.basename(out)

def music(path, seed, style=None):
    """High-energy track, 124 bpm, synced to the animation.
    Build-up with hits on the hook slams + riser, DROP on the card slam (beat 5),
    second lift on the CTA slam (beat 13). 3 styles rotate: house, phonk, edm."""
    sr = 44100; n = int(sr * DUR); tt = np.arange(n) / sr
    rng = np.random.default_rng(seed)
    style = style or ["house", "phonk", "edm"][seed % 3]
    L = np.zeros(n); R = np.zeros(n)
    def add(s, sig, pan=0.0, g=1.0):
        s = int(s)
        if s >= n: return
        sig = sig[:n - s] * g
        L[s:s + len(sig)] += sig * (1 - max(0, pan)); R[s:s + len(sig)] += sig * (1 + min(0, pan))
    B = BEAT; DROP = 5 * B; CTA = 13 * B
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    progs = {
        "house": [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]],   # Am F C G
        "phonk": [[50, 53, 57], [50, 53, 57], [46, 50, 53], [45, 49, 52]],   # Dm Dm Bb A
        "edm":   [[53, 57, 60], [55, 59, 62], [57, 60, 64], [52, 55, 59]],   # F G Am Em
    }
    prog = progs[style]
    shift = rng.integers(-2, 3)
    prog = [[m + shift for m in c] for c in prog]
    # ---------- instruments ----------
    def kick(g=1.0, punch=1.0):
        t = np.arange(int(0.45 * sr)) / sr
        f = 48 + 160 * punch * np.exp(-t * 32)
        ph = 2 * np.pi * np.cumsum(f) / sr
        body = np.tanh(2.2 * np.sin(ph)) * np.exp(-t * 7)
        click = rng.standard_normal(len(t)) * np.exp(-t * 400) * 0.25
        return g * (body + click)
    def clap():
        t = np.arange(int(0.25 * sr)) / sr
        nz = rng.standard_normal(len(t)); nz -= np.convolve(nz, np.ones(8) / 8, "same")
        env = sum(np.exp(-np.maximum(t - d, 0) * 60) * (t >= d) for d in (0, 0.011, 0.022)) / 3 + np.exp(-t * 18) * 0.6
        return nz * env
    def snare():
        t = np.arange(int(0.22 * sr)) / sr
        nz = rng.standard_normal(len(t)); nz -= np.convolve(nz, np.ones(4) / 4, "same")
        return 0.7 * nz * np.exp(-t * 22) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    def hat(open_=False):
        T = 0.18 if open_ else 0.05
        t = np.arange(int(T * sr)) / sr
        nz = rng.standard_normal(len(t)); nz -= np.convolve(nz, np.ones(3) / 3, "same")
        return nz * np.exp(-t * (14 if open_ else 90))
    def saw(f, T, det=(-0.12, 0, 0.12)):
        t = np.arange(int(T * sr)) / sr; s = np.zeros(len(t))
        for d in det:
            ff = f * 2 ** (d / 12); s += 2 * ((t * ff + rng.random()) % 1) - 1
        return s / len(det)
    def lp(x, k):          # cheap low-pass
        k = max(1, int(k)); return np.convolve(x, np.ones(k) / k, "same")
    def cowbell(f, T=0.22):
        t = np.arange(int(T * sr)) / sr
        s = np.sign(np.sin(2 * np.pi * f * t)) + np.sign(np.sin(2 * np.pi * f * 1.48 * t))
        return lp(s, 3) * np.exp(-t * 14)
    def pluck(f, T=0.28):
        t = np.arange(int(T * sr)) / sr
        return (saw(f, T, (-0.08, 0.08)) * 0.6 + np.sin(2 * np.pi * f * t)) * np.exp(-t * 11)
    def b808(f0, f1, T):
        t = np.arange(int(T * sr)) / sr
        f = f1 + (f0 - f1) * np.exp(-t * 18)
        return np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(f) / sr)) * np.minimum(1, (T - t) / 0.03)
    # ---------- arrangement ----------
    nb = int(DUR / B) + 2
    # sidechain envelope (pump) from beat 5
    side = np.ones(n)
    for b in range(5, nb):
        s = int(b * B * sr); e = min(n, s + int(0.32 * sr))
        if s < n: side[s:e] = 1 - 0.75 * np.exp(-np.arange(e - s) / sr * 11)
    pad = np.zeros(n)
    # build-up (beats 0-5): impact hits on hook slams, filtered chords, riser, snare roll
    for hb in (0.3, 1.3, 2.3):
        add(hb * B * sr, kick(1.2, 1.4)); add(hb * B * sr, clap(), g=0.5)
        imp = np.arange(int(0.6 * sr)) / sr
        add(hb * B * sr, np.sin(2 * np.pi * 55 * imp) * np.exp(-imp * 4), g=0.5)
    for b in range(0, 5):                      # filtered chord stabs in intro
        ch = prog[0 if b < 3 else 1]
        st = sum(saw(hz(m), B * 0.9) for m in ch) / 3
        add(b * B * sr, lp(st, 30) * np.exp(-np.arange(len(st)) / sr * 3), g=0.22)
    rs = int(3 * B * sr); re_ = int(DROP * sr)            # riser + snare roll into drop
    t = np.arange(re_ - rs) / sr
    nz = rng.standard_normal(len(t)); nz -= np.convolve(nz, np.ones(10) / 10, "same")
    add(rs, nz * (t / t[-1]) ** 2, g=0.28)
    sweep = np.sin(2 * np.pi * np.cumsum(200 + 1400 * (t / t[-1]) ** 2) / sr)
    add(rs, sweep * (t / t[-1]) ** 2, g=0.12)
    for i in range(16):                        # 16th snare roll accelerating volume
        add((3 * B + i * B / 8) * sr, snare(), g=0.12 + 0.35 * i / 15)
    add(DROP * sr - 0.15 * sr, np.zeros(1))    # tiny gap feel
    # crash on drop & CTA
    for c in (DROP, CTA):
        tc = np.arange(int(1.6 * sr)) / sr
        nz = rng.standard_normal(len(tc)); nz -= np.convolve(nz, np.ones(2) / 2, "same")
        add(c * sr, nz * np.exp(-tc * 2.5), g=0.22, pan=-0.2)
        add(c * sr, nz[::-1][:len(tc)] * np.exp(-tc * 2.5), g=0.22, pan=0.2)
    # DROP section
    for b in range(5, nb):
        t0 = b * B; bar = (b - 5) // 4; ch = prog[bar % 4]; root = ch[0] - 24
        energy = 1.15 if b >= 13 else 1.0
        add(t0 * sr, kick(1.25 * energy))
        if style != "phonk" or b % 2 == 0: pass
        if b % 2 == 0: add(t0 * sr, clap() if style != "edm" else snare(), g=0.55)
        for q in range(4):                     # hats
            add((t0 + q * B / 4) * sr, hat(open_=(q == 2 and style == "house")), g=0.10 if q % 2 else 0.06,
                pan=0.3 if q % 2 else -0.3)
        if style == "house":                   # rolling off-beat bass + chord stabs
            bs = saw(hz(root + 12), B * 0.4, (0,)); bs = lp(bs, 12) * np.exp(-np.arange(len(bs)) / sr * 6)
            add((t0 + B / 2) * sr, np.tanh(3 * bs), g=0.45)
            st = sum(saw(hz(m + 12), B * 0.35) for m in ch) / 3
            add((t0 + B / 2) * sr, lp(st, 4) * np.exp(-np.arange(len(st)) / sr * 9), g=0.30, pan=0.15)
        elif style == "phonk":                 # 808 slides + cowbell melody
            if b % 2 == 0:
                add(t0 * sr, b808(hz(root + 7), hz(root), B * 1.9), g=0.55)
            mel = [ch[2] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24, ch[2] + 12, ch[1] + 12, ch[0] + 12, ch[1] + 12]
            for q in range(2):
                add((t0 + q * B / 2) * sr, cowbell(hz(mel[(b * 2 + q) % 8])), g=0.20, pan=0.1)
        else:                                  # edm: big supersaw chords (pumped) + bass
            if (b - 5) % 2 == 0:
                for m in ch:
                    s = saw(hz(m + 12), B * 2, (-0.2, -0.07, 0.07, 0.2))
                    i0 = int(t0 * sr)
                    if i0 < n:
                        seg = lp(s, 3)[:n - i0]; pad[i0:i0 + len(seg)] += seg * 0.11
            bs = saw(hz(root + 12), B * 0.9, (0, 0.1)); add(t0 * sr, lp(np.tanh(2 * bs), 10), g=0.35)
        # catchy lead hook (all styles): 8th-note arp across the chord
        if style != "phonk":
            arp = [ch[0], ch[2], ch[1] + 12, ch[2], ch[0] + 12, ch[2], ch[1] + 12, ch[2] + 12]
            for q in range(2):
                add((t0 + q * B / 2) * sr, pluck(hz(arp[(b * 2 + q) % 8] + 12)), g=0.16 * energy,
                    pan=-0.25 if q else 0.25)
    pad *= side
    L += pad * 0.9; R += pad * 1.1
    # pump non-drum melodic elements lightly by applying sidechain to whole mix gently after drop
    mixL = L * (0.75 + 0.25 * side); mixR = R * (0.75 + 0.25 * side)
    dyn = np.where(tt < 3 * B, 0.62, np.where(tt < DROP, 0.62 + 0.3 * (tt - 3 * B) / (2 * B), 1.0))
    fade = dyn * np.minimum(1, tt / 0.05) * np.minimum(1, (DUR - tt) / 0.6)
    st = np.stack([mixL * fade, mixR * fade], 1)
    st = np.tanh(st / (np.max(np.abs(st)) + 1e-9) * 1.6)          # glue + loudness
    st = (st / np.max(np.abs(st)) * 0.92 * 32767).astype(np.int16)
    with wave.open(path, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(st.tobytes())
    return style
