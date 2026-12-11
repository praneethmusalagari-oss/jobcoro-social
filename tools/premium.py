"""Premium reel: dark editorial look. Hook (0-2.4s) -> eligibility checks that unlock one by one -> payoff.
Same 9 seconds and music as render_reels. Usage: render(job, handle, page_cfg, stem, out_dir)."""
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import render_reels as R

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
def BLACK(s): return ImageFont.truetype(F + "InterDisplay-Black.otf", s)
def SEMI(s):  return ImageFont.truetype(F + "InterDisplay-SemiBold.otf", s)
def BOLD(s):  return ImageFont.truetype(F + "Inter-Bold.otf", s)
def MED(s):   return ImageFont.truetype(F + "Inter-Medium.otf", s)

W, H, FPS, DUR, BEAT = 1080, 1920, R.FPS, R.DUR, R.BEAT
L, RT, CW = 80, 940, 860
WHITE, MUTED, INK = (246, 244, 238), (158, 160, 176), (12, 12, 18)
GOLD = [(176, 134, 62), (255, 232, 178), (214, 170, 92)]
T_CHECK, T_CTA = BEAT * 5, BEAT * 13
T_ROW = [BEAT * 6, BEAT * 8.5, BEAT * 11]

def clamp(t): return max(0.0, min(1.0, t))
def ease(t): return 1 - (1 - clamp(t)) ** 3
_d = ImageDraw.Draw(Image.new("RGB", (4, 4)))

def lines_for(text, font, w):
    out = [""]
    for word in text.split():
        c = (out[-1] + " " + word).strip()
        if _d.textlength(c, font=font) <= w or not out[-1]: out[-1] = c
        else: out.append(word)
    return out

def fit(text, fontf, size, w, max_lines):
    while True:
        f = fontf(size); ls = lines_for(text, f, w)
        if size <= 28 or (len(ls) <= max_lines and all(_d.textlength(l, font=f) <= w for l in ls)): return f, ls
        size -= 4

def gold_fill(w, h):
    x = np.linspace(0, 1, w)[None, :] * 0.75 + np.linspace(0, 1, h)[:, None] * 0.25
    stops = np.array(GOLD, float)
    rgb = np.stack([np.interp(x, [0, 0.5, 1], stops[:, i]) for i in range(3)], -1)
    return Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA")

def block(text, fontf, size, w=CW, max_lines=3, fill=WHITE, gold=False, lead=1.08):
    """pre-rendered text sprite"""
    f, ls = fit(text, fontf, size, w, max_lines)
    lh = int(f.size * lead)
    im = Image.new("L", (w + 20, lh * len(ls) + int(f.size * 0.35)), 0); d = ImageDraw.Draw(im)
    for i, l in enumerate(ls): d.text((0, i * lh), l, font=f, fill=255)
    out = gold_fill(*im.size) if gold else Image.new("RGBA", im.size, tuple(fill) + (255,))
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

def backdrop():
    yy, xx = np.mgrid[0:H, 0:W]
    v = np.clip(1 - np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.42) / H) ** 2) * 1.3, 0, 1)[..., None]
    base = np.array((7, 8, 13)) + v * np.array((12, 13, 22))
    base += np.random.default_rng(3).normal(0, 1.6, (H, W, 1))
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    rings = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(rings)
    for r in range(3):  # faint hairline arcs, top right
        d.ellipse([W - 250 - r * 80, -250 - r * 80, W + 250 + r * 80, 250 + r * 80], outline=(232, 196, 120, 34), width=2)
    im.alpha_composite(rings)
    return im

def glass(w, h, border=(255, 255, 255, 38), fill=(255, 255, 255, 16), radius=34):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=fill, outline=border, width=2)
    return im

def tick(canvas, cx, cy, k):
    d = ImageDraw.Draw(canvas)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(232, 196, 120, 255))
    pts = [(cx - 15, cy + 1), (cx - 4, cy + 12), (cx + 17, cy - 11)]
    a = clamp(k * 2); b = clamp(k * 2 - 1)
    def mix(p, q, t): return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    d.line([pts[0], mix(pts[0], pts[1], a)], fill=INK, width=8)
    if b > 0: d.line([pts[1], mix(pts[1], pts[2], b)], fill=INK, width=8)

def render(job, handle, page, stem, out_dir, tmp="/tmp/reel-tmp"):
    os.makedirs(tmp, exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    glow = tuple(min(255, int(c * 1.15) + 10) for c in page["color1"])
    glow2 = tuple(page["color2"])
    base = backdrop(); o1 = orb(glow, 620, 150); o2 = orb(glow2, 520, 105)
    company, role = job["company"], job["role"]
    pay = job.get("salary", "").replace("Rs", "₹")
    third = ("Pay", pay) if pay else ("Last date", job["last_date"]) if job.get("last_date") else ("Cost to apply", "Free, on the official site")
    rows = [("Who can apply", job["eligibility"]), ("Location", job["location"]), third]

    # scene 1: hook
    kicker = block(("CLOSING SOON" if job.get("badge") == "CLOSING SOON" else "NOW HIRING FRESHERS"), BOLD, 34, gold=True, max_lines=1)
    h_comp = block(company, BLACK, 220, max_lines=2, gold=True, lead=1.0)
    h_role = block(role, SEMI, 76, max_lines=3)
    h_ask = block("Can you apply?", BLACK, 72, max_lines=1)
    h_sub = block("3 quick checks. Stay till the end.", MED, 38, fill=MUTED, max_lines=1)
    # scene 2: checks
    c_title = block("Can you apply?", BLACK, 96, max_lines=1)
    c_sub = block(f"{company}  ·  {role}", MED, 36, fill=MUTED, max_lines=2, lead=1.25)
    row_h = 240
    labels = [block(k.upper(), BOLD, 27, fill=(214, 178, 108), max_lines=1) for k, _ in rows]
    values = [block(v, SEMI, 52, w=CW - 190, max_lines=2, lead=1.15) for _, v in rows]
    locked = glass(CW, row_h)
    ld = ImageDraw.Draw(locked)
    ld.rounded_rectangle([150, 108, 650, 138], radius=15, fill=(255, 255, 255, 30))
    ld.rounded_rectangle([150, 160, 470, 190], radius=15, fill=(255, 255, 255, 20))
    ld.ellipse([48, 86, 116, 154], outline=(255, 255, 255, 70), width=4)
    opened = glass(CW, row_h, border=(232, 196, 120, 150), fill=(255, 255, 255, 24))
    # scene 3: payoff
    p_big = block("Eligible?", BLACK, 170, max_lines=1, gold=True)
    p_sub = block("Get the official apply link", SEMI, 58, max_lines=2)
    pill = Image.new("RGBA", (CW, 170), (0, 0, 0, 0))
    mask = Image.new("L", pill.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, CW - 1, 169], radius=85, fill=255)
    pill = gold_fill(*pill.size); pill.putalpha(mask)
    pd = ImageDraw.Draw(pill); t = 'Comment  “JOB”'; f = BLACK(66)
    pd.text(((CW - pd.textlength(t, font=f)) / 2, 44), t, font=f, fill=INK)
    p_f1 = block(f"Follow @{handle}", SEMI, 46, max_lines=1)
    p_f2 = block("The link is DMed to followers only", MED, 36, fill=MUTED, max_lines=1)
    recap = glass(CW, 210)
    rc1 = block(company, BLACK, 52, w=CW - 100, max_lines=1); rc2 = block(role, MED, 34, w=CW - 100, max_lines=2, fill=MUTED, lead=1.2)
    recap.alpha_composite(rc1, (50, 34)); recap.alpha_composite(rc2, (50, 112))
    head = block("@" + handle, SEMI, 32, max_lines=1)

    wav = f"{tmp}/{stem}.wav"; R.music(wav, sum(map(ord, stem)), page.get("style", {}).get("music"))
    out = f"{out_dir}/{stem}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart", out], stdin=subprocess.PIPE)

    hook_h = [(kicker, 86), (h_comp, h_comp.height + 20), (h_role, h_role.height + 50)]
    first = None
    for fi in range(FPS * DUR):
        t = fi / FPS
        im = base.copy()
        im.alpha_composite(o1, (int(-420 + 130 * math.sin(t * 0.55)), int(80 + 110 * math.cos(t * 0.4))))
        im.alpha_composite(o2, (int(430 + 120 * math.cos(t * 0.5)), int(1020 + 130 * math.sin(t * 0.45))))
        d = ImageDraw.Draw(im)
        # story-style progress bar: shows how little is left
        marks = [0, T_CHECK, T_ROW[1], T_ROW[2], T_CTA, DUR]
        seg = (CW - 4 * 12) / 5
        for i in range(5):
            x = L + i * (seg + 12)
            d.rounded_rectangle([x, 150, x + seg, 158], radius=4, fill=(60, 62, 76, 255))
            k = clamp((t - marks[i]) / (marks[i + 1] - marks[i]))
            if k > 0.02: d.rounded_rectangle([x, 150, x + seg * k, 158], radius=4, fill=(232, 196, 120, 255))
        put(im, head, L, 186, 0.85)

        if t < T_CHECK + 0.25:                                  # ---- hook, readable from frame 0
            out_k = ease((t - (T_CHECK - 0.2)) / 0.35)
            a, lift = 1 - out_k, -140 * out_k
            drift = -14 * t
            y = 540
            for sp, step in hook_h:
                put(im, sp, L, y, a, lift + drift)
                if sp is h_comp and a > 0.9: shine(im, h_comp, L, y + drift, (t - 0.25) / 0.9)
                y += step
            d = ImageDraw.Draw(im)
            ln = ease((t - 0.5) / 0.6) * 220
            if a > 0.5 and ln > 2: d.rectangle([L, y + drift, L + ln, y + drift + 5], fill=(232, 196, 120, 255))
            put(im, h_ask, L, y + 60, a * ease((t - BEAT * 2) / 0.3), lift + 40 * (1 - ease((t - BEAT * 2) / 0.3)))
            put(im, h_sub, L, y + 165, a * ease((t - BEAT * 3) / 0.3), lift)

        if T_CHECK - 0.05 <= t < T_CTA + 0.25:                   # ---- checks unlock one by one
            out_k = ease((t - (T_CTA - 0.15)) / 0.3); a = 1 - out_k; lift = -140 * out_k
            k = ease((t - T_CHECK) / 0.35)
            put(im, c_title, L, 380, a * k, lift + 60 * (1 - k))
            put(im, c_sub, L, 505, a * k, lift + 60 * (1 - k))
            y = 660
            for i in range(3):
                ki = ease((t - T_CHECK - 0.08 * i) / 0.4)
                o = ease((t - T_ROW[i]) / 0.3)
                off = lift + 90 * (1 - ki)
                put(im, locked, L, y, a * ki * (1 - o), off)
                if o > 0:
                    put(im, opened, L, y, a * o, off)
                    put(im, labels[i], L + 150, y + (50 if values[i].height < 100 else 28), a * o, off + 20 * (1 - o))
                    put(im, values[i], L + 150, y + (96 if values[i].height < 100 else 76), a * o, off + 30 * (1 - o))
                    if a > 0.6: tick(im, L + 82, int(y + off + row_h / 2), (t - T_ROW[i]) / 0.35)
                y += row_h + 34

        if t >= T_CTA:                                           # ---- payoff
            k = lambda d_: ease((t - T_CTA - d_) / 0.35)
            put(im, p_big, L, 470, k(0), 80 * (1 - k(0)))
            shine(im, p_big, L, 470, (t - T_CTA - 0.4) / 0.8)
            put(im, p_sub, L, 680, k(0.1), 60 * (1 - k(0.1)))
            put(im, recap, L, 850, k(0.2), 60 * (1 - k(0.2)))
            ph = ((t - T_CTA) % BEAT) / BEAT
            sc = 1 + 0.035 * (1 - ease(ph * 2.5))
            pw, ph_ = int(CW * sc), int(170 * sc)
            put(im, pill.resize((pw, ph_), Image.BILINEAR), L - (pw - CW) / 2, 1130 - (ph_ - 170) / 2, k(0.3))
            put(im, p_f1, L, 1360, k(0.45)); put(im, p_f2, L, 1435, k(0.45))

        frame = im.convert("RGB")
        if first is None: first = frame
        if t > DUR - 0.25: frame = Image.blend(frame, first, ease((t - (DUR - 0.25)) / 0.25))  # seamless replay
        p.stdin.write(frame.tobytes())
    p.stdin.close(); p.wait()
    return os.path.basename(out)
