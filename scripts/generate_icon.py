"""Generate assets/flightdeck.ico — a simple quadcopter drone icon.

Run once (requires Pillow):  python scripts/generate_icon.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 256
BG = (21, 24, 29, 255)        # matches app background
BODY = (79, 156, 249, 255)    # accent blue
ROTOR = (232, 234, 237, 255)  # light grey
ARM = (154, 163, 175, 255)


def draw_drone(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 256.0

    # Rounded-square background
    d.rounded_rectangle([8 * s, 8 * s, 248 * s, 248 * s], radius=48 * s, fill=BG)

    cx = cy = 128 * s
    offset = 62 * s            # rotor hub distance from centre
    hubs = [(cx - offset, cy - offset), (cx + offset, cy - offset),
            (cx - offset, cy + offset), (cx + offset, cy + offset)]

    # Arms (X frame)
    for hx, hy in hubs:
        d.line([cx, cy, hx, hy], fill=ARM, width=max(1, int(14 * s)))

    # Rotors: outer ring + hub
    rotor_r = 34 * s
    for hx, hy in hubs:
        d.ellipse([hx - rotor_r, hy - rotor_r, hx + rotor_r, hy + rotor_r],
                  outline=ROTOR, width=max(1, int(8 * s)))
        hub_r = 11 * s
        d.ellipse([hx - hub_r, hy - hub_r, hx + hub_r, hy + hub_r], fill=ROTOR)

    # Body
    body_r = 36 * s
    d.ellipse([cx - body_r, cy - body_r, cx + body_r, cy + body_r], fill=BODY)
    # Camera lens
    lens_r = 13 * s
    d.ellipse([cx - lens_r, cy - lens_r + 8 * s, cx + lens_r, cy + lens_r + 8 * s],
              fill=BG)
    return img


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "assets" / "flightdeck.ico"
    out.parent.mkdir(parents=True, exist_ok=True)
    base = draw_drone(SIZE)
    base.save(out, format="ICO",
              sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    # PNG copy is handy for docs / linux taskbars.
    base.save(out.with_suffix(".png"))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
