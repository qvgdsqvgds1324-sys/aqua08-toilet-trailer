"""Raster previews and basic PDF QA for the trailer drawing."""
from __future__ import annotations

import argparse
from pathlib import Path

import pymupdf


def render(pdf: Path, out_dir: Path, dpi: int = 120, pages: list[int] | None = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    for i, page in enumerate(doc):
        if pages and (i + 1) not in pages:
            continue
        pix = page.get_pixmap(dpi=dpi, alpha=False)
        target = out_dir / f'{pdf.stem}_p{i+1}.png'
        pix.save(target)
        print(target, pix.width, pix.height)
    print('pages', doc.page_count, 'size_mm', [(round(p.rect.width / 72 * 25.4, 1), round(p.rect.height / 72 * 25.4, 1)) for p in doc])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf')
    ap.add_argument('--out', default='_review')
    ap.add_argument('--dpi', type=int, default=120)
    ap.add_argument('--pages', default='')
    a = ap.parse_args()
    pages = [int(x) for x in a.pages.split(',') if x.strip()] or None
    render(Path(a.pdf), Path(a.out), a.dpi, pages)
