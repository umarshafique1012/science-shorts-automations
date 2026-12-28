
import os
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS

# Output directory
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

# Sample interesting fact
TITLE = "DID YOU KNOW?"
FACT = (
    "An octopus has three hearts. "
    "Two hearts pump blood to the gills, "
    "while the third pumps blood to the rest of its body!"
)

# Video dimensions
WIDTH = 1080
HEIGHT = 1920

# Create background
image = Image.new("RGB", (WIDTH, HEIGHT))
pixels = image.load()

# Dark blue gradient background
for y in range(HEIGHT):
    ratio = y / HEIGHT
    r = int(10 + ratio * 15)
    g = int(15 + ratio * 15)
    b = int(45 + ratio * 45)

    for x in range(WIDTH):
        pixels[x, y] = (r, g, b)

draw = ImageDraw.Draw(image)

# Load fonts
font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
title_font = ImageFont.truetype(font_path, 85)
fact_font = ImageFont.truetype(font_path, 64)

# Draw title
title_box = draw.textbbox((0, 0), TITLE, font=title_font)
title_width = title_box[2] - title_box[0]

draw.text(
    ((WIDTH - title_width) / 2, 420),
    TITLE,
    font=title_font,
    fill=(255, 210, 70)
)

# Wrap fact according to image width
words = FACT.split()
lines = []
current_line = ""

for word in words:
    test_line = (current_line + " " + word).strip()
    if draw.textbbox((0, 0), test_line, font=fact_font)[2] < 900:
        current_line = test_line
    else:
        lines.append(current_line)
        current_line = word

if current_line:
    lines.append(current_line)

# Draw fact in center
line_height = 100
total_height = len(lines) * line_height
start_y = (HEIGHT - total_height) / 2

for i, line in enumerate(lines):
    box = draw.textbbox((0, 0), line, font=fact_font)
    text_width = box[2] - box[0]

    draw.text(
        ((WIDTH - text_width) / 2, start_y + i * line_height),
        line,
        font=fact_font,
        fill="white"
    )

# Save background
background_path = OUTPUT_DIR / "background.png"
image.save(background_path)

# Generate voiceover
audio_path = OUTPUT_DIR / "voice.mp3"

tts = gTTS(text=TITLE + " " + FACT, lang="en", slow=False)
tts.save(str(audio_path))

# Render vertical video with FFmpeg
video_path = OUTPUT_DIR / "short.mp4"

command = [
    "ffmpeg",
    "-y",
    "-loop", "1",
    "-i", str(background_path),
    "-i", str(audio_path),
    "-c:v", "libx264",
    "-tune", "stillimage",
    "-c:a", "aac",
    "-b:a", "192k",
    "-pix_fmt", "yuv420p",
    "-shortest",
    "-movflags", "+faststart",
    str(video_path)
]

subprocess.run(command, check=True)

print("SUCCESS: YouTube Short generated!")
print(f"Video location: {video_path}")
