"""Generate high-resolution monochrome icons for Deutsch using Instrument Serif.

Renders at 2048x2048 and downsamples with Lanczos filtering so taskbar,
titlebar, Alt-Tab, and manifest icons stay sharp at every Windows DPI scale.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
ICONS = APP / "assets" / "icons"
FONT_PATH = APP / "assets" / "fonts" / "InstrumentSerif-Regular.ttf"

INK = (21, 21, 21, 255)        # #151515
PAPER = (250, 250, 250, 255)   # #FAFAFA
BORDER = (58, 58, 58, 255)     # Subtle hairline so dark icon separates on black taskbars

PNG_SIZES = (32, 48, 180, 192, 256, 512)
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def render_master(canvas_size=2048):
    # Inset slightly for clean rounded-square silhouette on Windows taskbar & Alt-Tab.
    img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = round(canvas_size * 0.04)
    radius = round(canvas_size * 0.21)
    border_w = max(2, round(canvas_size * 0.014))
    draw.rounded_rectangle(
        (pad, pad, canvas_size - pad - 1, canvas_size - pad - 1),
        radius=radius,
        fill=INK,
        outline=BORDER,
        width=border_w,
    )

    # Render 'D' in Instrument Serif Regular and optically center it by ink bounds.
    font = ImageFont.truetype(str(FONT_PATH), round(canvas_size * 0.72))
    glyph_layer = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glyph_layer)
    gdraw.text((canvas_size // 2, canvas_size // 2), "D", font=font, fill=PAPER, anchor="mm")
    bbox = glyph_layer.getbbox()
    if bbox is None:
        raise RuntimeError("Failed to render glyph")
    cropped = glyph_layer.crop(bbox)
    gw, gh = cropped.size
    # Slight optical nudge (+0.5% x) balances the vertical stem vs curved bowl of serif D.
    x = round((canvas_size - gw) / 2 + canvas_size * 0.005)
    y = round((canvas_size - gh) / 2)
    img.alpha_composite(cropped, (x, y))
    return img


def build():
    ICONS.mkdir(parents=True, exist_ok=True)
    master = render_master(2048)

    for size in PNG_SIZES:
        resized = master.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(ICONS / f"icon-{size}.png", format="PNG", optimize=True)

    # Multi-resolution ICO with explicit Lanczos-filtered frames (up to 256x256 PNG-compressed inside ICO).
    ico_frames = [master.resize((s, s), Image.Resampling.LANCZOS) for s in ICO_SIZES]
    ico_frames[-1].save(
        APP / "favicon.ico",
        format="ICO",
        sizes=[(s, s) for s in ICO_SIZES],
        append_images=ico_frames[:-1],
    )
    print(f"Generated {len(PNG_SIZES)} PNGs in {ICONS.relative_to(ROOT)} and multi-size app/favicon.ico ({ICO_SIZES}).")


if __name__ == "__main__":
    build()
