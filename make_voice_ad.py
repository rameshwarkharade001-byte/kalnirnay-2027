import os, math, wave, struct, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 720, 1280, 30
OUT_MP4 = "/sdcard/Download/Kalnirnay-2027-Voice-Ad.mp4"
VOICE = "mr-IN-ManoharNeural"

# 6 Scenes with natural Marathi Voiceover (~35-40 seconds total)
SCENES = [
    ("hook", "२०२७ सुरू होतंय, आणि तुम्ही अजूनही तिथी, सण किंवा शुभ मुहूर्तासाठी गुगलवर शोधत बसता का?"),
    ("reveal", "आता त्याची अजिबात गरज नाही! कारण तुमच्या मोबाईलमध्ये आलंय, अस्सल मराठी कालनिर्णय २०२७ ॲप."),
    ("phone", "यात तुम्हाला भिंतीवरच्या कॅलेंडरसारखीच अचूक तिथी, नक्षत्र, सूर्योदय, सूर्यास्त आणि राहुकाळाची माहिती एका क्लिकवर मिळेल."),
    ("features", "इतकंच नाही, तर २४ एकादशी, संकष्टी चतुर्थी, अमावस्या-पौर्णिमेची अचूक वेळ, विवाह मुहूर्त आणि संपूर्ण २०२७ चं राशिभविष्य सुद्धा!"),
    ("benefits", "हे ॲप फक्त ५ एमबी चं आहे, पूर्णपणे ऑफलाईन चालतं, आणि मराठी, हिंदी व इंग्लिश तिन्ही भाषांमध्ये उपलब्ध आहे."),
    ("cta", "मग वाट कसली बघताय? आजच कालनिर्णय २०२७ फ्री मध्ये डाउनलोड करा! डाउनलोड लिंक बायो आणि कमेंटमध्ये आहे."),
]

os.makedirs("ad_tmp", exist_ok=True)
scene_durs = []
audio_files = []

print("🎙️ मराठी व्हॉइसओव्हर तयार होत आहे...")
for idx, (tag, text) in enumerate(SCENES):
    mp3 = f"ad_tmp/s{idx}.mp3"
    if not os.path.exists(mp3) or os.path.getsize(mp3) < 1000: subprocess.run([
        "python3", "-m", "edge_tts",
        "--voice", VOICE, "--rate=+5%",
        "--text", text, "--write-media", mp3
    ], check=True)
    dur_str = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", mp3
    ]).decode().strip()
    dur = float(dur_str) + 0.45  # natural breath pause after each line
    scene_durs.append(dur)
    audio_files.append(mp3)

TOTAL_DUR = sum(scene_durs)
print(f"⏱️ एकूण व्हिडिओ कालावधी: {TOTAL_DUR:.1f} सेकंद")

# Build padded voiceover track synced with exact scene durations
fc_parts = []
cmd_vo = ["ffmpeg", "-y"]
for idx, (mp3, dur) in enumerate(zip(audio_files, scene_durs)):
    cmd_vo += ["-i", mp3]
    fc_parts.append(f"[{idx}:a]apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[a{idx}]")
concat_in = "".join(f"[a{i}]" for i in range(len(audio_files)))
fc = ";".join(fc_parts) + f";{concat_in}concat=n={len(audio_files)}:v=0:a=1[vo]"
VO_WAV = "ad_tmp/vo.wav"
cmd_vo += ["-filter_complex", fc, "-map", "[vo]", "-ar", "44100", "-ac", "1", VO_WAV]
subprocess.run(cmd_vo, check=True, stderr=subprocess.DEVNULL)

# Synthesize soft warm ambient background music (NO harsh beats!)
print("🎹 सॉफ्ट बॅकग्राऊंड म्युझिक मिक्स होत आहे...")
SR = 22050
N = int(SR * TOTAL_DUR)
BG_WAV = "ad_tmp/bg.wav"
chords = [
    (261.63, 329.63, 392.00),  # C major
    (220.00, 261.63, 329.63),  # A minor
    (174.61, 220.00, 261.63),  # F major
    (196.00, 246.94, 293.66),  # G major
]
bg_samples = bytearray()
for i in range(N):
    t = i / SR
    c_idx = int(t / 4.0) % len(chords)
    c_pos = t % 4.0
    env = math.sin(math.pi * min(1.0, c_pos / 4.0)) ** 0.5
    f1, f2, f3 = chords[c_idx]
    val = (
        0.38 * math.sin(2 * math.pi * f1 * t) +
        0.28 * math.sin(2 * math.pi * f2 * t) +
        0.24 * math.sin(2 * math.pi * f3 * t) +
        0.10 * math.sin(2 * math.pi * (f1 * 0.5) * t)
    ) * (0.55 + 0.45 * env)
    fade = min(1.0, t / 1.0) * min(1.0, max(0.0, (TOTAL_DUR - t) / 1.5))
    s = max(-1.0, min(1.0, val * fade * 0.45))
    bg_samples += struct.pack("<h", int(s * 30000))

with wave.open(BG_WAV, "w") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(bg_samples)

FINAL_AUDIO = "ad_tmp/final_audio.m4a"
if not os.path.exists(mp3) or os.path.getsize(mp3) < 1000: subprocess.run([
    "ffmpeg", "-y", "-i", VO_WAV, "-i", BG_WAV,
    "-filter_complex", "[0:a]volume=1.35[v];[1:a]volume=0.18[b];[v][b]amix=inputs=2:duration=first:dropout_transition=2[out]",
    "-map", "[out]", "-c:a", "aac", "-b:a", "128k", FINAL_AUDIO
], check=True, stderr=subprocess.DEVNULL)

# ---------- FONTS & LOGO ----------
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

F_HUGE  = get_font(84, True)
F_BIG   = get_font(58, True)
F_TITLE = get_font(44, True)
F_MED   = get_font(30, True)
F_BODY  = get_font(25, False)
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

BASE_BG = Image.new("RGB", (W, H), (10, 8, 12))
bg_draw = ImageDraw.Draw(BASE_BG)
for gx in range(24, W, 42):
    for gy in range(24, H, 42):
        bg_draw.ellipse([gx-1, gy-1, gx+1, gy+1], fill=(42, 34, 40))

GLOW = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(GLOW).ellipse([W//2-260, H//2-320, W//2+260, H//2+200], fill=(185, 110, 15, 75))
GLOW = GLOW.filter(ImageFilter.GaussianBlur(90))
BASE_BG_GLOW = Image.alpha_composite(BASE_BG.convert("RGBA"), GLOW).convert("RGB")

def draw_center(draw, text, y, font, fill):
    bb = draw.textbbox((0, 0), text, font=font)
    draw.text(((W - (bb[2] - bb[0])) // 2, y), text, font=font, fill=fill)

def ease_out(p): return 1 - (1 - max(0.0, min(1.0, p))) ** 3

GOLD, MAROON, WHITE, MUTED, CARD = (249, 178, 45), (158, 16, 28), (255, 255, 255), (185, 185, 195), (20, 18, 26)

# Compute scene time boundaries
bounds = []
acc = 0.0
for d in scene_durs:
    bounds.append((acc, acc + d))
    acc += d

TOTAL_FRAMES = int(TOTAL_DUR * FPS)
print("🎬 HD व्हिडिओ रेंडर होत आहे...")
cmd = [
    "ffmpeg", "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-i", FINAL_AUDIO,
    "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
    "-c:a", "copy", "-shortest",
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

for f in range(TOTAL_FRAMES):
    t = f / FPS
    s_idx = 0
    for i, (st, en) in enumerate(bounds):
        if st <= t < en:
            s_idx = i
            lt = t - st
            sdur = en - st
            break
    else:
        s_idx = len(bounds) - 1
        lt = t - bounds[-1][0]
        sdur = bounds[-1][1] - bounds[-1][0]

    # SCENE 0: HOOK
    if s_idx == 0:
        img = BASE_BG.copy()
        d = ImageDraw.Draw(img)
        p = ease_out(lt / 0.5)
        cy = int(460 + (1 - p) * 60)
        d.rounded_rectangle([54, cy, W-54, cy+310], radius=24, fill=(28, 12, 16), outline=(220, 48, 48), width=3)
        d.rounded_rectangle([84, cy+30, 330, cy+72], radius=21, fill=(220, 48, 48))
        d.text((104, cy+38), "2027 IS COMING!", font=F_SMALL, fill=WHITE)
        d.text((84, cy+96), "Wrong Tithi & Muhurt?", font=F_TITLE, fill=WHITE)
        d.text((84, cy+162), "Still searching Google for Festivals?", font=F_BODY, fill=MUTED)
        bar_w = int((W - 168) * min(1.0, 0.2 + (lt / sdur) * 0.8))
        d.rounded_rectangle([84, cy+230, W-84, cy+262], radius=16, fill=(55, 24, 28))
        d.rounded_rectangle([84, cy+230, 84+bar_w, cy+262], radius=16, fill=(235, 64, 52))
        if lt > 1.2:
            draw_center(d, "STOP SEARCHING ONLINE!", cy+360, F_MED, GOLD)

    # SCENE 1: LOGO REVEAL
    elif s_idx == 1:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        if lt < 1.3:
            r = int(80 + ease_out(lt / 1.3) * 290)
            d.ellipse([W//2-r, H//2-r-60, W//2+r, H//2+r-60], outline=GOLD, width=3)
        sz = max(40, int(180 * ease_out(lt / 0.55)))
        lg = LOGO_180 if sz == 180 else round_logo(sz)
        img.paste(lg, (W//2 - sz//2, 370 - sz//2), lg)
        if lt > 0.45:
            off = int((1 - ease_out((lt - 0.45) / 0.45)) * 40)
            draw_center(d, "INTRODUCING", 505 + off, F_MED, GOLD)
            draw_center(d, "Kalnirnay 2027", 565 + off, F_BIG, WHITE)
            draw_center(d, "Traditional Marathi Wall Calendar", 655 + off, F_BODY, MUTED)

    # SCENE 2: PHONE MOCKUP
    elif s_idx == 2:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        draw_center(d, "Wall Calendar in Pocket", 74, F_TITLE, WHITE)
        draw_center(d, "Tithi • Nakshatra • Sunrise • Rahu Kaal", 140, F_BODY, GOLD)
        px1, py1, px2, py2 = 90, 215, W-90, 1095
        d.rounded_rectangle([px1, py1, px2, py2], radius=44, fill=(14, 14, 20), outline=(95, 85, 105), width=4)
        d.rounded_rectangle([px1+14, py1+16, px2-14, py1+92], radius=24, fill=MAROON)
        img.paste(LOGO_44, (px1+28, py1+32), LOGO_44)
        d.text((px1+84, py1+36), "KALNIRNAY 2027", font=F_SMALL, fill=GOLD)
        d.rounded_rectangle([px2-135, py1+34, px2-26, py1+74], radius=16, fill=(24, 18, 20), outline=GOLD, width=2)
        d.text((px2-120, py1+42), "OFFLINE", font=F_TINY, fill=GOLD)

        gx1, gy1, gx2, gy2 = px1+24, py1+110, px2-24, py1+475
        d.rounded_rectangle([gx1, gy1, gx2, gy2], radius=18, fill=(252, 248, 236), outline=GOLD, width=2)
        d.rounded_rectangle([gx1, gy1, gx2, gy1+46], radius=14, fill=(28, 34, 82))
        d.text((gx1+125, gy1+10), "JANUARY 2027 • SHAKE 1948", font=F_TINY, fill=GOLD)
        cw = (gx2 - gx1 - 66) // 5
        rh = (gy2 - gy1 - 54) // 7
        days_lbl = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
        wcols = [(198,40,40),(21,101,192),(106,27,154),(46,125,50),(239,108,0),(173,20,87),(40,53,147)]
        active_cell = int(lt * 2.2) % 28 + 1
        for r in range(7):
            ry = gy1 + 50 + r * rh
            d.rectangle([gx1+4, ry, gx1+62, ry+rh-2], fill=wcols[r])
            d.text((gx1+12, ry+12), days_lbl[r], font=F_TINY, fill=WHITE)
            for c in range(5):
                cx = gx1 + 66 + c * cw
                day_num = c * 7 + r - 4
                if 1 <= day_num <= 31:
                    is_act = (day_num == active_cell)
                    d.rectangle([cx, ry, cx+cw-2, ry+rh-2],
                        fill=(255, 236, 179) if is_act else (255, 255, 255),
                        outline=MAROON if is_act else (225, 215, 195), width=2 if is_act else 1)
                    d.text((cx+10, ry+10), str(day_num), font=F_SMALL, fill=(198,40,40) if r==0 else (24,30,50))

        cards = [
            ("DAILY PANCHANG", "EXACT TITHI & NAKSHATRA TIMINGS"),
            ("SUNRISE & SUNSET", "DAILY RAHU KAAL & ABHIJIT MUHURT"),
            ("PERSONAL NOTES", "SAVE REMINDERS ON ANY DATE"),
        ]
        for idx, (ct, cs) in enumerate(cards):
            cy = py1 + 495 + idx * 116
            d.rounded_rectangle([px1+24, cy, px2-24, cy+98], radius=16, fill=(24, 22, 32), outline=(65, 58, 78), width=2)
            d.text((px1+44, cy+18), ct, font=F_SMALL, fill=WHITE)
            d.text((px1+44, cy+54), cs, font=F_TINY, fill=MUTED)
            d.rounded_rectangle([px2-135, cy+26, px2-40, cy+70], radius=18, fill=GOLD)
            d.text((px2-112, cy+36), "VIEW", font=F_TINY, fill=(20, 14, 10))

        d.rectangle([0, 1140, W, 1196], fill=GOLD)
        tick = "  TITHI  •  NAKSHATRA  •  RAHU KAAL  •  ABHIJIT MUHURT  •  SUNRISE  •  "
        d.text((-int(lt * 170) % 780, 1154), tick * 3, font=F_SMALL, fill=(25, 15, 10))

    # SCENE 3: FESTIVALS, MUHURT & HOROSCOPE
    elif s_idx == 3:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        draw_center(d, "ALL 2027 FESTIVALS", 230, F_MED, GOLD)
        cnt = int(1 + ease_out(lt / 1.4) * 364)
        draw_center(d, f"{cnt} DAYS", 290, F_HUGE, WHITE)
        items = [
            ("24 EKADASHI & SANKASHTI", "Complete Vrat & Fasting Dates"),
            ("AMAVASYA & POURNIMA", "Exact Start & End Timings"),
            ("SHUBH VIVAH MUHURT", "Wedding, Griha Pravesh & Aarti"),
            ("2027 RASHIBHAVISHYA", "Detailed Horoscope for All 12 Signs"),
        ]
        for idx, (t1, t2) in enumerate(items):
            bt = lt - (0.35 + idx * 0.65)
            if bt > 0:
                off = int((1 - ease_out(bt / 0.35)) * 60)
                by = 450 + idx * 138 + off
                d.rounded_rectangle([64, by, W-64, by+112], radius=20, fill=CARD, outline=GOLD, width=2)
                d.ellipse([88, by+32, 134, by+78], fill=GOLD)
                d.text((102, by+40), "✓", font=F_MED, fill=(20, 14, 10))
                d.text((156, by+22), t1, font=F_SMALL, fill=WHITE)
                d.text((156, by+62), t2, font=F_TINY, fill=MUTED)

    # SCENE 4: BENEFITS (5MB / OFFLINE / 3 LANGUAGES)
    elif s_idx == 4:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        draw_center(d, "WHY KALNIRNAY 2027?", 250, F_TITLE, GOLD)
        pills = [
            ("ONLY 5 MB SIZE", "Super Fast & Lightweight App", MAROON),
            ("100% OFFLINE", "Works Without Internet Anytime", (24, 52, 92)),
            ("3 LANGUAGES", "Marathi • Hindi • English", (24, 92, 54)),
            ("DAILY ALERTS", "Morning Panchang Notifications", (120, 68, 12)),
        ]
        for idx, (t1, t2, col) in enumerate(pills):
            bt = lt - (idx * 0.45)
            if bt > 0:
                off = int((1 - ease_out(bt / 0.35)) * 55)
                by = 370 + idx * 145 + off
                d.rounded_rectangle([68, by, W-68, by+118], radius=24, fill=col, outline=GOLD, width=2)
                draw_center(d, t1, by+22, F_MED, WHITE)
                draw_center(d, t2, by+68, F_BODY, (235, 235, 240))

    # SCENE 5: FINAL CTA
    else:
        img = BASE_BG_GLOW.copy()
        d = ImageDraw.Draw(img)
        img.paste(LOGO_150, (W//2 - 75, 320), LOGO_150)
        draw_center(d, "Kalnirnay 2027", 505, F_BIG, WHITE)
        draw_center(d, "Download Once. Use All Year.", 590, F_MED, MUTED)

        bx1, by1, bx2, by2 = 86, 725, W-86, 825
        d.rounded_rectangle([bx1, by1, bx2, by2], radius=50, fill=GOLD)
        sweep_x = int(bx1 + ((lt * 380) % (bx2 - bx1 + 140)) - 70)
        if bx1 < sweep_x < bx2:
            d.rounded_rectangle([max(bx1+10, sweep_x-28), by1+6, min(bx2-10, sweep_x+28), by2-6], radius=24, fill=(255, 224, 130))
        draw_center(d, "DOWNLOAD FREE NOW", by1+28, F_MED, (24, 14, 8))

        draw_center(d, "LINK IN BIO & COMMENTS", 885, F_SMALL, GOLD)
        draw_center(d, "COMMENT '2027' FOR FREE LINK", 935, F_TINY, MUTED)

    proc.stdin.write(img.tobytes())

proc.stdin.close()
proc.wait()
print(f"✅ मराठी व्हॉइसओव्हर ॲड तयार! फाईल: {OUT_MP4}")
