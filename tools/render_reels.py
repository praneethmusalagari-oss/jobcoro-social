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
    t1 = STYLE["cta"]; t2 = "We'll DM you the apply link"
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

def render(job, idx, stem=None, theme=None, hook=0):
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
    stem = stem or f"{job['page'].replace('.', '-')}-reel-{idx}"
    wav = f"{TMP}/{stem}.wav"; music(wav, sum(map(ord, stem)))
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
        if t < T_CARD + 0.15:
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
        imp = min([abs(t - x) if t >= x else 9 for x in IMPACTS])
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

def music(path, seed):
    """Smooth lo-fi bed: warm electric-piano chords, soft bass, gentle half-time drums.
    Tempo is half of the animation tempo so visual pulses still land on the beat."""
    sr = 44100; n = sr * DUR; tt = np.arange(n) / sr
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    def add(s, sig):
        s = int(s); L = max(0, min(len(sig), n - s))
        if L > 0: out[s:s + L] += sig[:L]
    mb = BEAT * 2                      # music beat (~62 bpm)
    keys = [
        [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]],   # Fmaj7 Em7 Dm7 Cmaj7
        [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 65]],   # Am7 Fmaj7 Cmaj7 G7
        [[50, 53, 57, 60], [55, 59, 62, 65], [48, 52, 55, 59], [45, 48, 52, 55]],   # Dm7 G7 Cmaj7 Am7
    ]
    prog = keys[seed % len(keys)]
    bar = mb * 2                       # two music beats per chord
    def epiano(f, L):
        t = np.arange(L) / sr
        env = (1 - np.exp(-t * 60)) * np.exp(-t * 1.1)
        trem = 1 + 0.06 * np.sin(2 * np.pi * 4.5 * t)
        tone = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3) \
               + 0.5 * np.sin(2 * np.pi * f * 1.003 * t)
        return tone * env * trem
    for ci in range(int(DUR / bar) + 1):
        ch = prog[ci % 4]; st = ci * bar
        for k, m in enumerate(ch):                     # slightly strummed chord
            add((st + k * 0.025) * sr, 0.055 * epiano(440 * 2 ** ((m - 69) / 12), int(bar * 1.3 * sr)))
        fb = 440 * 2 ** ((ch[0] - 24 - 69) / 12)       # round bass
        tb = np.arange(int(bar * sr)) / sr
        add(st * sr, 0.13 * np.sin(2 * np.pi * fb * tb) * (1 - np.exp(-tb * 40)) * np.exp(-tb * 0.8))
        # little melody note on the off-beat
        m2 = ch[(ci + 2) % 4] + 12; tm = np.arange(int(0.9 * sr)) / sr
        add((st + mb * 1.5) * sr, 0.03 * np.sin(2 * np.pi * 440 * 2 ** ((m2 - 69) / 12) * tm) * np.exp(-tm * 2.5))
    for b in range(int(DUR / mb) + 1):                 # soft kick on 1, rim/snap on 2, brushed hats
        t0 = b * mb; tk = np.arange(int(0.35 * sr)) / sr
        if b % 2 == 0:
            add(t0 * sr, 0.32 * np.sin(2 * np.pi * (45 + 50 * np.exp(-tk * 25)) * tk) * np.exp(-tk * 9))
        else:
            nz = rng.standard_normal(5000); nz = np.convolve(nz, np.ones(6) / 6, "same")
            add(t0 * sr, 0.07 * nz * np.exp(-np.arange(5000) / 700))
        for h in (0.5,):
            hz = rng.standard_normal(2500); hz = hz - np.convolve(hz, np.ones(4) / 4, "same")
            add((t0 + mb * h) * sr, 0.025 * hz * np.exp(-np.arange(2500) / 400))
    # warm it up: gentle low-pass + soft vinyl noise
    k = np.ones(5) / 5; out = np.convolve(out, k, "same")
    out += 0.004 * np.convolve(rng.standard_normal(n), np.ones(20) / 20, "same")
    out *= np.minimum(1, tt / 0.4) * np.minimum(1, (DUR - tt) / 1.0)
    out = (out / (np.max(np.abs(out)) + 1e-9) * 0.62 * 32767).astype(np.int16)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(out.tobytes())
