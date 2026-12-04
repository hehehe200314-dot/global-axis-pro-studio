
import math
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

# --------------------------------------------------
# GLOBAL AXIS PRO STUDIO
# First cinematic motion-graphics engine
# --------------------------------------------------

WIDTH = 1920
HEIGHT = 1080
FPS = 24
DURATION = 12
TOTAL_FRAMES = FPS * DURATION

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "global_axis_intro.mp4"


def load_font(size, bold=False):
    """Load a font available on GitHub's Ubuntu runner."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]

    for font_path in candidates:
        if os.path.exists(font_path):
            return ImageFont.truetype(font_path, size)

    return ImageFont.load_default()


TITLE_FONT = load_font(100, bold=True)
SUBTITLE_FONT = load_font(34)
SMALL_FONT = load_font(25, bold=True)


def smoothstep(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def create_background(time):
    """Create an animated dark cinematic background."""

    image = Image.new("RGB", (WIDTH, HEIGHT), (5, 12, 25))
    pixels = image.load()

    for y in range(HEIGHT):
        for x in range(WIDTH):
            distance = math.sqrt(
                ((x - WIDTH * 0.55) / WIDTH) ** 2
                + ((y - HEIGHT * 0.48) / HEIGHT) ** 2
            )

            glow = max(0, 1 - distance * 1.7)

            r = int(5 + glow * 5)
            g = int(12 + glow * 20)
            b = int(25 + glow * 45)

            pixels[x, y] = (r, g, b)

    draw = ImageDraw.Draw(image, "RGBA")

    # Animated horizontal grid
    offset = int(time * 35) % 90

    for x in range(-90, WIDTH + 90, 90):
        draw.line(
            (x + offset, 0, x + offset, HEIGHT),
            fill=(50, 130, 190, 22),
            width=1
        )

    for y in range(0, HEIGHT, 90):
        draw.line(
            (0, y, WIDTH, y),
            fill=(50, 130, 190, 22),
            width=1
        )

    return image


def draw_globe(image, time):
    """Draw a stylized rotating globe using animated orbital lines."""

    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")

    cx = WIDTH // 2
    cy = 490
    radius = 310

    # Outer orbital rings
    for i in range(3):
        box_radius = radius + 25 + i * 17

        draw.ellipse(
            (
                cx - box_radius,
                cy - box_radius,
                cx + box_radius,
                cy + box_radius
            ),
            outline=(40, 170, 230, 65 - i * 12),
            width=2
        )

    # Globe outline
    draw.ellipse(
        (
            cx - radius,
            cy - radius,
            cx + radius,
            cy + radius
        ),
        outline=(80, 190, 245, 180),
        width=4
    )

    # Latitude lines
    for angle in [-60, -30, 0, 30, 60]:
        vertical_radius = radius * math.cos(math.radians(angle))

        draw.ellipse(
            (
                cx - radius,
                cy - vertical_radius,
                cx + radius,
                cy + vertical_radius
            ),
            outline=(55, 145, 200, 95),
            width=2
        )

    # Animated longitude curves
    rotation = time * 0.8

    for i in range(1, 5):
        width = abs(math.sin(rotation + i * 0.8)) * radius

        if width < 8:
            width = 8

        draw.ellipse(
            (
                cx - width,
                cy - radius,
                cx + width,
                cy + radius
            ),
            outline=(65, 160, 220, 100),
            width=2
        )

    # Stylized continent-like shapes
    continents = [
        [
            (-170, -80), (-110, -130), (-40, -110),
            (-20, -40), (-70, 0), (-90, 90),
            (-145, 65), (-180, 0)
        ],
        [
            (20, -125), (90, -150), (160, -90),
            (130, -15), (75, 20), (50, 100),
            (0, 40), (-15, -35)
        ],
        [
            (-20, 100), (40, 120), (75, 190),
            (20, 250), (-25, 190)
        ]
    ]

    for shape in continents:
        points = []

        for x, y in shape:
            px = cx + x
            py = cy + y
            points.append((px, py))

        draw.polygon(
            points,
            fill=(25, 110, 135, 45),
            outline=(65, 190, 180, 130)
        )

    # Moving orbiting point
    orbit_angle = time * 1.5
    orbit_x = cx + math.cos(orbit_angle) * (radius + 45)
    orbit_y = cy + math.sin(orbit_angle) * (radius + 45)

    draw.ellipse(
        (orbit_x - 8, orbit_y - 8, orbit_x + 8, orbit_y + 8),
        fill=(100, 220, 255, 255)
    )

    image = Image.alpha_composite(image.convert("RGBA"), layer)
    return image.convert("RGB")


def draw_particles(image, time):
    """Add subtle moving particles."""

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    for i in range(65):
        x = (i * 317 + int(time * (15 + i % 9))) % WIDTH
        y = (i * 191 + int(time * (8 + i % 7))) % HEIGHT

        alpha = int(65 + 45 * math.sin(time * 2 + i))

        draw.ellipse(
            (x, y, x + 3, y + 3),
            fill=(110, 190, 255, alpha)
        )

    return Image.alpha_composite(
        image.convert("RGBA"),
        overlay
    ).convert("RGB")


def draw_text(image, time):
    """Display animated documentary title and subtitle."""

    draw = ImageDraw.Draw(image, "RGBA")

    # Fade in title
    fade = smoothstep(time / 2.0)
    alpha = int(255 * fade)

    title = "GLOBAL AXIS"
    subtitle = "UNDERSTANDING THE FORCES THAT SHAPE OUR WORLD"

    title_box = draw.textbbox((0, 0), title, font=TITLE_FONT)
    title_width = title_box[2] - title_box[0]

    title_x = (WIDTH - title_width) // 2
    title_y = 790

    # Animated title underline
    line_width = int(430 * smoothstep((time - 1.0) / 2.0))

    draw.line(
        (
            WIDTH // 2 - line_width // 2,
            920,
            WIDTH // 2 + line_width // 2,
            920
        ),
        fill=(70, 200, 235, alpha),
        width=4
    )

    draw.text(
        (title_x, title_y),
        title,
        font=TITLE_FONT,
        fill=(245, 250, 255, alpha),
        stroke_width=1,
        stroke_fill=(30, 90, 140, alpha)
    )

    subtitle_box = draw.textbbox((0, 0), subtitle, font=SUBTITLE_FONT)
    subtitle_width = subtitle_box[2] - subtitle_box[0]

    subtitle_x = (WIDTH - subtitle_width) // 2

    subtitle_alpha = int(
        230 * smoothstep((time - 2.0) / 2.0)
    )

    draw.text(
        (subtitle_x, 955),
        subtitle,
        font=SUBTITLE_FONT,
        fill=(165, 195, 220, subtitle_alpha)
    )

    # Top label
    draw.text(
        (90, 75),
        "GLOBAL AXIS  /  DOCUMENTARY SERIES",
        font=SMALL_FONT,
        fill=(95, 190, 225, alpha)
    )

    draw.text(
        (WIDTH - 240, 75),
        "01 / 001",
        font=SMALL_FONT,
        fill=(120, 155, 180, alpha)
    )

    return image


def create_frame(frame_number):
    time = frame_number / FPS

    image = create_background(time)
    image = draw_globe(image, time)
    image = draw_particles(image, time)
    image = draw_text(image, time)

    # Fade to black at the end
    fade_out = 1.0 - smoothstep((time - 10.5) / 1.5)

    if fade_out < 1:
        image = Image.blend(
            Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0)),
            image,
            fade_out
        )

    return image


def render_video():
    """Render frames directly into FFmpeg."""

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
        "-preset", "ultrafast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(OUTPUT_FILE)
    ]

    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE
    )

    try:
        for frame_number in range(TOTAL_FRAMES):
            frame = create_frame(frame_number)

            process.stdin.write(
                frame.tobytes()
            )

            if frame_number % FPS == 0:
                print(
                    f"Rendering: {frame_number // FPS}/{DURATION} seconds"
                )

        process.stdin.close()

        return_code = process.wait()

        if return_code != 0:
            raise RuntimeError("FFmpeg rendering failed.")

    except Exception:
        process.kill()
        raise

    print(f"Video successfully created: {OUTPUT_FILE}")


if __name__ == "__main__":
    render_video()
