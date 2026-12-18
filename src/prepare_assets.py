"""Prepare CAD preview cards for embedding in the PDF (rounded corners, RGBA)."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets'


def round_card(src: Path, dst: Path, radius: int = 46):
    im = Image.open(src).convert('RGBA')
    w, h = im.size
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    im.putalpha(mask)
    im.save(dst)
    print(dst, im.size)


if __name__ == '__main__':
    round_card(ASSETS / 'preview_exterior.png', ASSETS / 'preview_exterior_card.png')
    round_card(ASSETS / 'preview_roof_off.png', ASSETS / 'preview_roof_off_card.png')
