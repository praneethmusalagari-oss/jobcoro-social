"""Poster-style job reel (the format that performs on Instagram job pages):
one clear, readable screen with every detail, a big 'Comment JOB' box, slow zoom, music bed.
1080x1920, 7 s. Colours come from the page's theme accent so each page keeps its identity."""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "fonts") + "/"
W, H, DUR = 1080, 1920, 7
NAVY, INK, MUTED, WHITE = (12, 28, 74), (20, 30, 50), (90, 100, 120), (255, 255, 255)

def font(kind, size):
    return ImageFont.truetype(F + {"b": "Poppins-Bold.ttf", "m": "Poppins-Medium.ttf", "r": "Poppins-Regular.ttf"}[kind], size)

def wrap(d, text, f, w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=f) <= w or not cur: cur = t
        else: lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def fit(d, text, kind, size, w, max_lines, min_size=34):
    while size > min_size:
        f = font(kind, size); ls = wrap(d, text, f, w)
        if len(ls) <= max_lines and all(d.textlength(l, font=f) <= w for l in ls): return f, ls
        size -= 4
    f = font(kind, min_size); return f, wrap(d, text, f, w)[:max_lines]

def accent_of(handle):
    try:
        import themes
        th = themes.THEMES[handle]
        a = th["accent"][0]
        # light accents (lime, gold, mint) are unreadable on white: use the theme's label/darker colour
        if sum(a) > 520: a = th["label"] if sum(th["label"]) < 520 else (20, 110, 90)
        return tuple(a)
    except Exception:
        return (37, 99, 235)

def tint(c, k):  # mix colour with white
    return tuple(int(255 - (255 - v) * k) for v in c)

def poster(job, handle, path):
    A = accent_of(handle)
    im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im)
    # soft background shapes
    d.polygon([(640, 0), (W, 0), (W, 760), (900, 900)], fill=tint(A, 0.10))
    d.polygon([(860, 0), (W, 0), (W, 420)], fill=tint(A, 0.22))
    d.polygon([(0, 1880), (0, 1500), (260, H), (0, H)], fill=tint(A, 0.08))
    # header: handle + badge
    d.text((70, 150), "@" + handle, font=font("m", 34), fill=MUTED)
    badge = job.get("badge") or ("WALK-IN DRIVE" if job.get("walkin") else "HIRING")
    bf = font("b", 52); bw = d.textlength(badge, font=bf) + 110
    x0 = W - bw - 40
    d.polygon([(x0 + 30, 220), (W - 40, 220), (W - 70, 320), (x0, 320)], fill=A)
    d.text((x0 + 55, 236), badge, font=bf, fill=WHITE)
    y = 360
    # company
    f, ls = fit(d, job["company"], "b", 78, 900, 2)
    for l in ls: d.text((70, y), l, font=f, fill=NAVY); y += int(f.size * 1.15)
    y += 6
    # role (big) + "Freshers" in accent
    f, ls = fit(d, job["role"], "b", 92, 930, 3, 52)
    for l in ls: d.text((70, y), l, font=f, fill=INK); y += int(f.size * 1.12)
    tag = "Freshers can apply"
    d.text((70, y + 4), tag, font=font("b", 60), fill=A); y += 96
    d.rectangle([70, y + 6, 290, y + 14], fill=A); y += 50
    # info rows
    rows = [("Company", job["company"]), ("Eligibility", job["eligibility"]), ("Location", job["location"])]
    if job.get("salary"): rows.append(("Salary", job["salary"].replace("Rs ", "₹").replace("Rs", "₹")))
    if job.get("vacancies"): rows.append(("Vacancies", str(job["vacancies"])))
    if job.get("last_date"): rows.append(("Last date", job["last_date"]))
    lf, rh = font("b", 36), 96
    for k, v in rows:
        vf, vl = fit(d, v, "m", 38, 520, 2, 28)
        h = rh if len(vl) == 1 else rh + int(vf.size * 1.2)
        d.rounded_rectangle([60, y, 950, y + h - 14], radius=22, fill=tint(A, 0.09))
        d.ellipse([84, y + 24, 120, y + 60], fill=A)
        d.text((140, y + 20), k, font=lf, fill=NAVY)
        d.line([(372, y + 18), (372, y + h - 32)], fill=tint(A, 0.45), width=3)
        vy = y + 22 if len(vl) == 1 else y + 16
        for l in vl: d.text((396, vy), l, font=vf, fill=INK); vy += int(vf.size * 1.2)
        y += h
    y += 10
    gx = 70
    for t in ("Official company link", "Free to apply"):
        d.line([(gx, y + 26), (gx + 12, y + 38), (gx + 34, y + 12)], fill=(22, 128, 74), width=7)
        d.text((gx + 50, y), t, font=font("m", 34), fill=(22, 128, 74)); gx += 50 + d.textlength(t, font=font("m", 34)) + 40
    y += 70
    # CTA box (kept above Instagram's caption area)
    cy = max(y, 1360); cy = min(cy, 1520)
    d.rounded_rectangle([50, cy + 8, W - 50, cy + 168], radius=80, fill=tint(A, 0.55))
    d.rounded_rectangle([50, cy, W - 50, cy + 156], radius=80, fill=A)
    cf = font("b", 54); t1 = 'Comment "JOB"'; t2 = "to get the apply link in DM"
    d.text(((W - d.textlength(t1, font=cf)) / 2, cy + 18), t1, font=cf, fill=WHITE)
    sf = font("m", 36)
    d.text(((W - d.textlength(t2, font=sf)) / 2, cy + 92), t2, font=sf, fill=WHITE)
    # footer
    fy = cy + 200
    d.line([(70, fy), (W - 70, fy)], fill=tint(A, 0.35), width=2)
    ft = "Follow @" + handle + " for daily jobs  ·  Save & share"
    ff = font("m", 32)
    while d.textlength(ft, font=ff) > W - 140: ff = font("m", ff.size - 2)
    d.text(((W - d.textlength(ft, font=ff)) / 2, fy + 22), ft, font=ff, fill=MUTED)
    im.save(path, quality=95)
    return path

def render(job, handle, stem, out_dir, tmp="/tmp/reel-tmp"):
    os.makedirs(tmp, exist_ok=True)
    png = os.path.join(tmp, stem + ".png"); poster(job, handle, png)
    wav = os.path.join(tmp, stem + ".wav")
    try:
        import beds; beds.make(wav, handle, sum(map(ord, stem)))
    except Exception:
        import render_reels as R; R.music(wav, sum(map(ord, stem)))
    out = os.path.join(out_dir, stem + ".mp4")
    vf = (f"scale=w='trunc(1080*(1+0.04*t/{DUR})/2)*2':h=-2:eval=frame,crop=1080:1920,"
          "fade=t=in:st=0:d=0.25,format=yuv420p")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-t", str(DUR), "-i", png,
                    "-i", wav, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
    return os.path.basename(out)

if __name__ == "__main__":
    j = {"company": "Capgemini", "role": "Associate Business Advisor", "location": "Noida / Bengaluru",
         "eligibility": "Any graduate, 0-3 years, good English", "last_date": "18 Dec 2026"}
    poster(j, "fresherjobs.daily", "/tmp/sample_poster.jpg")
    j2 = {"company": "Genpact", "role": "Associate - Customer Care (Blended)", "location": "Hyderabad",
          "eligibility": "Any graduate, freshers", "salary": "Rs 2.5-3.5 LPA"}
    poster(j2, "firstjob.alerts", "/tmp/sample_poster2.jpg")
