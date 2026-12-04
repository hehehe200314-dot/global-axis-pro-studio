
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUT = ROOT / "output"

WIDTH = 1280
HEIGHT = 720
FPS = 24
SCENE_SECONDS = 5
FADE_SECONDS = 0.8

VIDEO = OUTPUT / "global_axis_pro.mp4"


def get_font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"
    ]

    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)

    return ImageFont.load_default()


def read_script():
    topic_file = DATA / "topic.txt"
    script_file = DATA / "script.txt"

    if not topic_file.exists() or not script_file.exists():
        raise FileNotFoundError(
            "Create data/topic.txt and data/script.txt first."
        )

    topic = topic_file.read_text(encoding="utf-8").strip()
    script = script_file.read_text(encoding="utf-8").strip()

    paragraphs = [
        p.strip()
        for p in script.split("\n\n")
        if p.strip()
    ]

    if not topic or not paragraphs:
        raise ValueError("Topic or script is empty.")

    return topic, paragraphs


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def draw_background(draw, frame_number):
    # Animated grid
    offset = (frame_number * 1.2) % 80

    for x in range(-80, WIDTH + 80, 80):
        xpos = int(x + offset)
        draw.line(
            (xpos, 0, xpos, HEIGHT),
            fill=(20, 36, 57),
            width=1
        )

    for y in range(0, HEIGHT, 80):
        draw.line(
            (0, y, WIDTH, y),
            fill=(20, 36, 57),
            width=1
        )

    # Moving decorative circles
    for i in range(5):
        x = int((frame_number * 2 + i * 290) % (WIDTH + 200)) - 100
        y = 130 + i * 105
        radius = 65 + int(8 * math.sin(frame_number / 18 + i))

        draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius),
            outline=(25, 67, 100),
            width=2
        )


def make_scene(topic, paragraph, scene_index, frame_number):
    image = Image.new("RGB", (WIDTH, HEIGHT), (7, 14, 27))
    draw = ImageDraw.Draw(image)

    draw_background(draw, frame_number)

    title_font = get_font(25, True)
    body_font = get_font(43)
    small_font = get_font(19, True)

    # Channel name
    draw.text(
        (75, 55),
        "GLOBAL AXIS",
        font=title_font,
        fill=(100, 190, 255)
    )

    # Animated horizontal accent
    line_width = int(180 + 100 * abs(math.sin(frame_number / 25)))
    draw.rounded_rectangle(
        (75, 105, 75 + line_width, 110),
        radius=3,
        fill=(50, 160, 255)
    )

    # Topic label
    draw.text(
        (75, 145),
        topic.upper()[:65],
        font=small_font,
        fill=(140, 165, 195)
    )

    # Main paragraph
    lines = wrap_text(draw, paragraph, body_font, 1080)
    line_height = 64
    total_height = len(lines) * line_height
    start_y = (HEIGHT - total_height) // 2

    # Smooth text entrance
    entrance = min(1.0, frame_number / (FPS * 0.8))
    entrance = 1 - (1 - entrance) ** 3

    x_offset = int(65 * (1 - entrance))

    for i, line in enumerate(lines):
        y = start_y + i * line_height

        draw.text(
            (75 + x_offset, y),
            line,
            font=body_font,
            fill=(int(245 * entrance), int(248 * entrance),
                  int(255 * entrance))
        )

    # Bottom progress indicator
    progress = min(1.0, frame_number / (FPS * SCENE_SECONDS))

    draw.rounded_rectangle(
        (75, 650, 1205, 655),
        radius=3,
        fill=(35, 49, 68)
    )

    draw.rounded_rectangle(
        (75, 650, 75 + int(1130 * progress), 655),
        radius=3,
        fill=(60, 165, 255)
    )

    draw.text(
        (75, 675),
        f"GEOPOLITICS  /  SCENE {scene_index:02d}",
        font=small_font,
        fill=(115, 140, 170)
    )

    return image


def blend_fade(current, previous, alpha):
    return Image.blend(previous, current, alpha)


def render_video(topic, paragraphs):
    OUTPUT.mkdir(parents=True, exist_ok=True)

    total_scenes = len(paragraphs) + 1
    total_frames = total_scenes * SCENE_SECONDS * FPS

    command = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS),
        "-i", "-",
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(VIDEO)
    ]

    process = subprocess.Popen(command, stdin=subprocess.PIPE)

    try:
        previous = None
        frame_number = 0

        # Opening title scene
        scenes = [
            ("HOW THE WORLD WORKS", topic)
        ]

        scenes.extend(
            (f"SCENE {i:02d}", paragraph)
            for i, paragraph in enumerate(paragraphs, start=1)
        )

        for scene_index, (heading, paragraph) in enumerate(scenes, start=1):
            for local_frame in range(SCENE_SECONDS * FPS):
                current = make_scene(
                    heading,
                    paragraph,
                    scene_index,
                    local_frame
                )

                fade_frames = int(FADE_SECONDS * FPS)

                if previous is not None and local_frame < fade_frames:
                    alpha = (local_frame + 1) / fade_frames
                    current = blend_fade(current, previous, alpha)

                process.stdin.write(current.tobytes())
                previous = current
                frame_number += 1

                if frame_number % (FPS * 5) == 0:
                    print(
                        f"Rendered {frame_number}/{total_frames} frames"
                    )

    finally:
        process.stdin.close()

    return_code = process.wait()

    if return_code != 0:
        raise RuntimeError("FFmpeg video rendering failed.")

    if not VIDEO.exists() or VIDEO.stat().st_size == 0:
        raise RuntimeError("Output video was not created.")

    print(f"SUCCESS: {VIDEO}")


def main():
    topic, paragraphs = read_script()

    print("GLOBAL AXIS PRO STUDIO")
    print("Starting cinematic animation engine...")
    print(f"Topic: {topic}")
    print(f"Scenes: {len(paragraphs) + 1}")

    render_video(topic, paragraphs)

    print("VIDEO RENDERING COMPLETED!")


if __name__ == "__main__":
    main()
