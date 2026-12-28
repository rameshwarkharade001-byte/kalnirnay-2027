import os, math, wave, struct, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 720, 1280, 30, 22
TOTAL_FRAMES = FPS * DUR
OUT_WAV = "kalnirnay_ad_audio.wav"
OUT_MP4 = "/sdcard/Download/Kalnirnay-2027-Promo-Ad.mp4"

# ---------- 1. SYNTHESIZE BEAT + SFX AUDIO ----------
print("🎵 म्युझिक आणि साउंड इफेक्ट्स तयार होत आहेत...")
SR = 22050
N = SR * DUR
samples = [0.0] * N
BPM = 124.0
BEAT = 60.0 / BPM

def clamp(x): return max(-1.0, min(1.0, x))

# Hook alert pings (0.2s & 0.45s) + Riser whoosh (1.4s to 2.5s)
for i in range(int(SR * 2.5)):
    t = i / SR
    val = 0.0
    if 0.15 <= t <= 0.30:
        val += 0.35 * math.sin(2 * math.pi * 880 * t) * math.exp(-(t - 0.15) * 18)
    if 0.35 <= t <= 0.55:
        val += 0.35 * math.sin(2 * math.pi * 660 * t) * math.exp(-(t - 0.35) * 14)
    if 1.3 <= t <= 2.5:
        p = (t - 1.3) / 1.2
        freq = 120 + 680 * (p ** 2)
        val += 0.30 * p * math.sin(2 * math.pi * freq * t)
    samples[i] = val

# Main electronic beat drop from 2.5s to 22.0s
notes = [110.0, 110.0, 130.81, 146.83, 110.0, 164.81, 146.83, 130.81]
for i in range(int(SR * 2.5), N):
    t = i / SR
    bt = t - 2.5
    b_idx = int(bt / BEAT)
    b_pos = bt % BEAT
    sub_pos = bt % (BEAT / 2.0)

    # Punchy kick on every beat
    kick = 0.0
    if b_pos < 0.16:
        kfreq = 140.0 * math.exp(-b_pos * 24.0) + 42.0
        kick = 0.65 * math.sin(2 * math.pi * kfreq * b_pos) * math.exp(-b_pos * 14.0)

    # Sub bassline
    bfreq = notes[b_idx % len(notes)]
    bass = 0.25 * math.sin(2 * math.pi * bfreq * t) * math.exp(-sub_pos * 5.0)

    # Crisp synth arp
    afreq = bfreq * (4.0 if (int(bt / (BEAT / 2)) % 2 == 0) else 3.0)
    arp = 0.12 * math.sin(2 * math.pi * afreq * t) * math.exp(-sub_pos * 10.0)

    # Impact hit on flash cards (14, 15, 16, 17s)
    hit = 0.0
    for mark in (2.5, 5.5, 10.0, 14.0, 15.0, 16.0, 17.0):
        if 0 <= t - mark < 0.25:
            dt = t - mark
            hit += 0.4 * math.sin(2 * math.pi * (260 * math.exp(-dt * 12)) * dt) * math.exp(-dt * 10)

    fade_out = 1.0 if t < 20.5 else max(0.0, (22.0 - t) / 1.5)
    samples[i] = clamp((kick + bass + arp + hit) * fade_out)

with wave.open(OUT_WAV, "w") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(b"".join(struct.pack("<h", int(clamp(s) * 30000)) for s in samples))

# ---------- 2. FONTS & LOGO ----------
def get_font(size, bold=True):
    paths = [
        "/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf",
        "/system/fonts/DroidSans-Bold.ttf" if bold else "/system/fonts/DroidSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            try: return ImageFont.truetype(p, size)
            except: pass
    return ImageFont.load_default()

F_HUGE  = get_font(86, True)
F_BIG   = get_font(62, True)
F_TITLE = get_font(46, True)
F_MED   = get_font(32, True)
F_BODY  = get_font(26, False)
F_SMALL = get_font(22, True)
F_TINY  = get_font(18, False)

logo_img = None
for lp in ("app/src/main/assets/logo.png", "app/src/main/res/drawable/ic_app.png"):
    if os.path.exists(lp):
        logo_img = Image.open(lp).convert("RGBA")
        break

def round_logo(size):
    if logo_img is None:
        im = Image.new("RGBA", (size, size), (139, 0, 0, 255))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, size-1, size-1], radius=size//5, fill=(139, 0, 0, 255), outline=(249, 168, 37, 255), width=6)
        return im
    im = logo_img.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size-1, size-1], radius=size//5, fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out

LOGO_180 = round_logo(180)
LOGO_150 = round_logo(150)
LOGO_44  = round_logo(44)

# Pre-render dark dot-grid + subtle gold/maroon glow background
BASE_BG = Image.new("RGB", (W, H), (10, 8, 12))
bg_draw = ImageDraw.Draw(BASE_BG)
for gx in range(24, W, 42):
    for gy in range(24, H, 42):
        bg_draw.ellipse([gx-1, gy-1, gx+1, gy+1], fill=(42, 34, 40))

GLOW = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(GLOW)
gd.ellipse([W//2-260, H//2-320, W//2+260, H//2+200], fill=(185, 110, 15, 75))
GLOW = GLOW.filter(ImageFilter.GaussianBlur(90))
BASE_BG_GLOW = Image.alpha_composite(BASE_BG.convert("RGBA"), GLOW).convert("RGB")

def draw_center(draw, text, y, font, fill):
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    draw.text(((W - tw) // 2, y), text, font=font, fill=fill)

def ease_out(p): return 1 - (1 - max(0.0, min(1.0, p))) ** 3

# ---------- 3. RENDER FRAMES DIRECTLY TO FFMPEG ----------
print("🎬 22 सेकंदाचा HD Promo Video रेंडर होत आहे...")
cmd = [
    "ffmpeg", "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-i", OUT_WAV,
    "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "128k", "-shortest",
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

GOLD = (249, 178, 45)
MAROON = (158, 16, 28)
WHITE = (255, 255, 255)
MUTED = (185, 185, 195)
CARD = (20, 18, 26)

for f in range(TOTAL_FRAMES):
    t = f / FPS

    # --- SCENE 1: HOOK (0.0 - 2.5s) ---
    if t < 2.5:
        img = BASE_BG.copy()
        d = ImageDraw.Draw(img)
        p = ease_out(t / 0.45)
        cy = int(500 + (1 - p) * 60)
        d.rounded_rectangle([54, cy, W-54, cy+290], radius=24, fill=(28, 12, 16), outline=(220, 48, 48), width=3)
        d.rounded_rectangle([84, cy+30, 320, cy+72], radius=21, fill=(220, 48, 48))
        d.text((104, cy+38), "STILL CONFUSED?", font=F_SMALL, fill=WHITE)
        d.text((84, cy+96), "Wrong Tithi & Muhurt?", font=F_TITLE, fill=WHITE)
        d.text((84, cy+160), "Searching online for 2027 Festivals?", font=F_BODY, fill=MUTED)
        bar_w = int((W - 168) * min(1.0, 0.25 + t * 0.45))
        d.rounded_rectangle([84, cy+222, W-84, cy+252], radius=15, fill=(55, 24, 28))
        d.rounded_rectangle([84, cy+222, 84+bar_w, cy+252], radius=15, fill=(235, 64, 52))
        if t > 0.7:
            a = min(1.0, (t - 0.7) / 0.5)
            c = int(170 * a)
            draw_center(d, "No wall calendar in your pocket?", cy+340, F_MED, (c, c, c))

    # --- SCENE 2: LOGO REVEAL (2.5 - 5.5s) ---
    elif t < 5.5:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        lt = t - 2.5
        if lt < 1.1:
            r = int(80 + ease_out(lt / 1.1) * 280)
            d.ellipse([W//2-r, H//2-r-60, W//2+r, H//2+r-60], outline=GOLD, width=3)
        sc = ease_out(lt / 0.5)
        sz = max(40, int(180 * sc))
        lg = LOGO_180 if sz == 180 else round_logo(sz)
        img.paste(lg, (W//2 - sz//2, 370 - sz//2), lg)
        if lt > 0.45:
            p2 = ease_out((lt - 0.45) / 0.45)
            off = int((1 - p2) * 40)
            draw_center(d, "ALL IN ONE APP.", 510 + off, F_MED, GOLD)
            draw_center(d, "Kalnirnay 2027.", 570 + off, F_BIG, WHITE)
            draw_center(d, "365 Days Accurate Panchang.", 665 + off, F_MED, MUTED)

    # --- SCENE 3: PHONE MOCKUP SHOWCASE (5.5 - 10.0s) ---
    elif t < 10.0:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        lt = t - 5.5
        draw_center(d, "Tap. Check. Instant.", 76, F_BIG, WHITE)
        draw_center(d, "Traditional Wall Calendar in Your Pocket.", 156, F_BODY, GOLD)

        # Smartphone frame
        px1, py1, px2, py2 = 90, 230, W-90, 1100
        d.rounded_rectangle([px1, py1, px2, py2], radius=44, fill=(14, 14, 20), outline=(95, 85, 105), width=4)
        # App header inside phone
        d.rounded_rectangle([px1+14, py1+16, px2-14, py1+92], radius=24, fill=MAROON)
        img.paste(LOGO_44, (px1+28, py1+32), LOGO_44)
        d.text((px1+84, py1+36), "KALNIRNAY 2027", font=F_SMALL, fill=GOLD)
        d.rounded_rectangle([px2-135, py1+34, px2-26, py1+74], radius=16, fill=(24, 18, 20), outline=GOLD, width=2)
        d.text((px2-120, py1+42), "OFFLINE", font=F_TINY, fill=GOLD)

        # Mini animated calendar grid
        gx1, gy1, gx2, gy2 = px1+24, py1+110, px2-24, py1+470
        d.rounded_rectangle([gx1, gy1, gx2, gy2], radius=18, fill=(252, 248, 236), outline=GOLD, width=2)
        d.rounded_rectangle([gx1, gy1, gx2, gy1+46], radius=14, fill=(28, 34, 82))
        d.text((gx1+125, gy1+10), "JANUARY 2027 • SHAKE 1948", font=F_TINY, fill=GOLD)
        cols, rows = 5, 7
        cw = (gx2 - gx1 - 66) // cols
        rh = (gy2 - gy1 - 54) // rows
        days_lbl = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
        wcols = [(198,40,40),(21,101,192),(106,27,154),(46,125,50),(239,108,0),(173,20,87),(40,53,147)]
        active_cell = int(lt * 2.5) % 28 + 1
        for r in range(rows):
            ry = gy1 + 50 + r * rh
            d.rectangle([gx1+4, ry, gx1+62, ry+rh-2], fill=wcols[r])
            d.text((gx1+12, ry+12), days_lbl[r], font=F_TINY, fill=WHITE)
            for c in range(cols):
                cx = gx1 + 66 + c * cw
                day_num = c * 7 + r - 4
                if 1 <= day_num <= 31:
                    is_act = (day_num == active_cell)
                    bgc = (255, 236, 179) if is_act else (255, 255, 255)
                    olc = MAROON if is_act else (225, 215, 195)
                    d.rectangle([cx, ry, cx+cw-2, ry+rh-2], fill=bgc, outline=olc, width=2 if is_act else 1)
                    tc = (198, 40, 40) if r == 0 else (24, 30, 50)
                    d.text((cx+10, ry+10), str(day_num), font=F_SMALL, fill=tc)

        # 3 Feature cards inside phone
        cards = [
            ("DAILY PANCHANG", "TITHI • NAKSHATRA • RAHU KAAL"),
            ("2027 HOROSCOPE", "CAREER • FINANCE • HEALTH"),
            ("SHUBH MUHURT", "VIVAH • GRIHA PRAVESH • AARTI"),
        ]
        for idx, (ct, cs) in enumerate(cards):
            cy = py1 + 492 + idx * 114
            d.rounded_rectangle([px1+24, cy, px2-24, cy+98], radius=16, fill=(24, 22, 32), outline=(65, 58, 78), width=2)
            d.text((px1+44, cy+18), ct, font=F_SMALL, fill=WHITE)
            d.text((px1+44, cy+54), cs, font=F_TINY, fill=MUTED)
            d.rounded_rectangle([px2-135, cy+26, px2-40, cy+70], radius=18, fill=GOLD)
            d.text((px2-112, cy+36), "OPEN", font=F_TINY, fill=(20, 14, 10))

        # Bottom scrolling gold ticker
        d.rectangle([0, 1140, W, 1196], fill=GOLD)
        tick = "  24 EKADASHI  •  SANKASHTI  •  AMAVASYA & POURNIMA  •  VIVAH MUHURT  •  HOROSCOPE  •  "
        tx = -int(lt * 180) % 900
        d.text((tx, 1154), tick * 3, font=F_SMALL, fill=(25, 15, 10))

    # --- SCENE 4: STATS & CHECK BADGES (10.0 - 14.0s) ---
    elif t < 14.0:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        lt = t - 10.0
        draw_center(d, "COMPLETE 2027 PANCHANG", 320, F_MED, GOLD)
        cnt = int(1 + ease_out(lt / 1.2) * 364)
        draw_center(d, f"{cnt} DAYS", 385, F_HUGE, WHITE)

        # Progress bar
        d.rounded_rectangle([80, 515, W-80, 565], radius=25, fill=(26, 24, 34), outline=(70, 62, 80), width=2)
        pw = max(44, int((W - 168) * ease_out(lt / 1.2)))
        d.rounded_rectangle([84, 519, 84+pw, 561], radius=21, fill=GOLD)

        badges = [
            "100% OFFLINE CALENDAR",
            "MARATHI, HINDI & ENGLISH",
            "DAILY PANCHANG REMINDERS",
        ]
        for idx, btxt in enumerate(badges):
            bt = lt - (0.6 + idx * 0.45)
            if bt > 0:
                bp = ease_out(bt / 0.35)
                off = int((1 - bp) * 60)
                by = 635 + idx * 96 + off
                d.rounded_rectangle([72, by, W-72, by+76], radius=18, fill=CARD, outline=(85, 72, 48), width=2)
                d.ellipse([96, by+18, 136, by+58], fill=GOLD)
                d.text((108, by+24), "✓", font=F_SMALL, fill=(20, 14, 10))
                d.text((156, by+24), btxt, font=F_SMALL, fill=WHITE)

    # --- SCENE 5: KINETIC BEAT FLASH CARDS (14.0 - 17.0s) ---
    elif t < 17.0:
        if t < 15.0:
            img = Image.new("RGB", (W, H), GOLD)
            d = ImageDraw.Draw(img)
            draw_center(d, "ONLY", 510, F_HUGE, (18, 14, 10))
            draw_center(d, "5 MB.", 615, F_BIG, WHITE)
        elif t < 16.0:
            img = Image.new("RGB", (W, H), (10, 8, 12))
            d = ImageDraw.Draw(img)
            draw_center(d, "100%", 510, F_HUGE, GOLD)
            draw_center(d, "FREE.", 615, F_BIG, WHITE)
        else:
            img = Image.new("RGB", (W, H), MAROON)
            d = ImageDraw.Draw(img)
            draw_center(d, "ZERO", 510, F_HUGE, GOLD)
            draw_center(d, "LOGIN.", 615, F_BIG, WHITE)

    # --- SCENE 6: FINAL CTA SCREEN (17.0 - 22.0s) ---
    else:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        lt = t - 17.0
        img.paste(LOGO_150, (W//2 - 75, 340), LOGO_150)
        draw_center(d, "Kalnirnay 2027", 525, F_BIG, WHITE)
        draw_center(d, "Download Once. Use All Year.", 612, F_MED, MUTED)

        # CTA Button with shimmer sweep
        bx1, by1, bx2, by2 = 86, 740, W-86, 836
        d.rounded_rectangle([bx1, by1, bx2, by2], radius=48, fill=GOLD)
        sweep_x = int(bx1 + ((lt * 380) % (bx2 - bx1 + 140)) - 70)
        if bx1 < sweep_x < bx2:
            sx1, sx2 = max(bx1+10, sweep_x-28), min(bx2-10, sweep_x+28)
            d.rounded_rectangle([sx1, by1+6, sx2, by2-6], radius=24, fill=(255, 224, 130))
        draw_center(d, "DOWNLOAD FREE NOW", by1+26, F_MED, (24, 14, 8))

        draw_center(d, "LINK IN BIO & COMMENTS", 895, F_SMALL, GOLD)
        draw_center(d, "COMMENT '2027' FOR FREE DOWNLOAD", 942, F_TINY, MUTED)

    proc.stdin.write(img.tobytes())

proc.stdin.close()
proc.wait()
os.remove(OUT_WAV)
print(f"✅ तयार झाला! फाईल: {OUT_MP4}")
