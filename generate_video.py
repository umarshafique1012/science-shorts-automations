import math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS

OUT = Path("output"); OUT.mkdir(exist_ok=True)
W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# (spoken line, big caption, which hearts light up)
SCENES = [
    ("This animal has three hearts.", "3 HEARTS?!", (1, 1, 1)),
    ("It's the octopus.", "THE OCTOPUS", (1, 1, 1)),
    ("Two hearts push blood through the gills.", "2 FEED THE GILLS", (1, 0, 1)),
    ("The third sends it around the body.", "1 FEEDS THE BODY", (0, 1, 0)),
    ("And when it swims, that third heart stops.", "SWIMMING? IT STOPS", (1, 0, 1)),
]

def run(*cmd):
    subprocess.run(cmd, check=True, capture_output=True)

def heart(d, x, y, s, color):
    pts = []
    for i in range(100):
        t = i / 100 * 2 * math.pi
        px = 16 * math.sin(t) ** 3
        py = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        pts.append((x + px * s, y - py * s))
    d.polygon(pts, fill=color)

def circle(d, x, y, r, **k):
    d.ellipse([x-r, y-r, x+r, y+r], **k)

def along(a, b, k):
    return a[0] + (b[0]-a[0])*k, a[1] + (b[1]-a[1])*k

def frame(scene, caption, lit, t, clock, progress):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 8):                      # water gradient
        k = y / H
        d.rectangle([0, y, W, y+8], fill=(int(20-12*k), int(110-85*k), int(160-100*k)))
    swim = scene == 4
    for i in range(35):                            # bubbles
        speed = (90 + i % 5 * 40) * (3 if swim else 1)
        circle(d, (i*197) % W + 20*math.sin(clock*2+i), H - (i*331 + clock*speed) % H,
               5 + i % 4*4, outline=(150, 210, 235), width=3)
    for i in range(14):                            # seaweed
        x = i*85 + 20
        pts = [(x + math.sin(clock*1.5 + i + j*.5)*j*5, H - j*(25 + i % 3*8)) for j in range(12)]
        d.line(pts, fill=(25, 105, 80), width=24, joint="curve")

    cx = W/2 + math.sin(clock*.9)*(130 if swim else 40)
    cy = 1150 + math.sin(clock*2.2)*(70 if swim else 30)
    skin, dark = (235, 110, 120), (190, 70, 95)
    for i in range(8):                             # tentacles
        side = (i - 3.5) / 3.5
        x, y = cx + side*170, cy + 120
        for j in range(26):
            wave = math.sin(clock*(9 if swim else 4) - j*.35 + i)*j*1.6
            spread = side*j*(3 if swim else 10)
            circle(d, x + spread + wave, y + j*(19 if swim else 15), 38 - j*1.3,
                   fill=dark if i % 2 else skin)
    d.ellipse([cx-250, cy-340, cx+250, cy+180], fill=skin)
    for sx in (-1, 1):                             # eyes, blinking
        ex, ey = cx + sx*90, cy - 180
        if clock % 2.7 < .12:
            d.line([ex-45, ey, ex+45, ey], fill=dark, width=10)
        else:
            circle(d, ex, ey, 55, fill="white")
            look = math.sin(clock*1.3)*15
            circle(d, ex+look, ey+5, 28, fill=(20, 20, 40))
            circle(d, ex+look+9, ey-6, 9, fill="white")

    left, mid, right = (cx-150, cy-20), (cx, cy+80), (cx+150, cy-20)
    if scene >= 2:                                 # gills and moving blood
        gl, gr = (cx-225, cy-90), (cx+225, cy-90)
        for gx, gy in (gl, gr):
            for j in range(5):
                d.arc([gx-30, gy-50+j*18, gx+30, gy+j*18], 0, 180, fill=(255, 220, 230), width=7)
        paths = [(left, gl, 0), (right, gr, 2), (mid, (cx, cy+330), 1)]
        for start, end, n in paths:
            d.line([start, end], fill=dark, width=14)
            if lit[n]:
                for q in range(4):
                    circle(d, *along(start, end, (clock*1.3 + q/4) % 1), 13, fill=(255, 30, 60))
    beat = 1 + .18*max(0, math.sin(clock*2*math.pi*1.6))**4
    for (x, y), on in zip((left, mid, right), lit):
        heart(d, x, y, 4.6*(beat if on else 1), (255, 30, 70) if on else (120, 120, 145))

    words = caption.split()                        # big words that pop in
    shown = min(len(words), 1 + int(t*6))
    for i, word in enumerate(words[:shown]):
        size = 135 if i < shown-1 else int(135*min(1.1, .8 + (t*6 % 1)*.6))
        d.text((W/2, 210 + i*140), word, font=ImageFont.truetype(FONT, size), anchor="mm",
               fill=(255, 214, 70), stroke_width=10, stroke_fill=(10, 15, 35))
    d.rectangle([0, 0, W*progress, 14], fill=(255, 214, 70))
    return img

# one voice clip per line, so captions always match the audio
clips = []
for i, (line, _, _) in enumerate(SCENES):
    raw, wav = OUT / f"v{i}.mp3", OUT / f"v{i}.wav"
    gTTS(line, lang="en").save(str(raw))
    run("ffmpeg", "-y", "-i", str(raw), "-af", "atempo=1.15", "-ar", "44100", "-ac", "1", str(wav))
    secs = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", str(wav)]))
    clips.append((wav, secs))

total, done, parts = sum(s for _, s in clips), 0, []
for i, ((_, caption, lit), (wav, secs)) in enumerate(zip(SCENES, clips)):
    n = math.ceil(secs * FPS)
    part = OUT / f"s{i}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav), "-af", "apad",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(part)],
        stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(frame(i, caption, lit, f / FPS, done + f / FPS, (done + f / FPS) / total).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    done += secs
    parts.append(part)

(OUT / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT / "list.txt"),
    "-c", "copy", "-movflags", "+faststart", str(OUT / "short.mp4"))
print("Done:", OUT / "short.mp4")
