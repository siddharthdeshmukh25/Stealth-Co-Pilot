"""Render the source icon into Windows ICO and tray PNG assets using Pillow.

The mark is five rounded lime bars (an audio meter) on a dark rounded square.
It reads clearly at 16 px and matches the app's neon-lime accent.
"""
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parent
SIZE = 1024


def _gradient_background(size: int, top: str, bottom: str, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    top_rgb = tuple(int(top[i:i + 2], 16) for i in (1, 3, 5))
    bottom_rgb = tuple(int(bottom[i:i + 2], 16) for i in (1, 3, 5))
    grad = Image.new("RGB", (size, size))
    pixels = grad.load()
    for y in range(size):
        t = y / (size - 1)
        row = tuple(round(a + (b - a) * t) for a, b in zip(top_rgb, bottom_rgb))
        for x in range(size):
            pixels[x, y] = row
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    image.paste(grad, (0, 0), mask)
    return image


def render() -> Image.Image:
    image = _gradient_background(SIZE, "#1B2129", "#0B0E12", radius=232)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((6, 6, SIZE - 7, SIZE - 7), radius=226, outline="#343D49", width=6)

    bars = (300, 470, 640, 470, 300)
    bar_w = 86
    gap = 52
    total = len(bars) * bar_w + (len(bars) - 1) * gap
    x = (SIZE - total) // 2
    centre = SIZE // 2
    for height in bars:
        top = centre - height // 2
        draw.rounded_rectangle((x, top, x + bar_w, top + height), radius=bar_w // 2, fill="#C4F53C")
        x += bar_w + gap
    return image.resize((512, 512), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    icon = render()
    icon.save(ROOT / "stealth_copilot.png", optimize=True)
    icon.save(ROOT / "stealth_copilot.ico", format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("Generated stealth_copilot.png and stealth_copilot.ico")
