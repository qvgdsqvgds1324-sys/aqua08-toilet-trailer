"""Automated sanity checks for the final PDF package."""
from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

import pymupdf


def area(rect):
    return max(0.0, rect.x1 - rect.x0) * max(0.0, rect.y1 - rect.y0)


def overlap(a, b):
    r = pymupdf.Rect(a)
    r.intersect(pymupdf.Rect(b))
    return area(r)


def check(pdf: Path):
    doc = pymupdf.open(pdf)
    print('document:', pdf.name, 'pages:', doc.page_count, 'metadata:', doc.metadata)
    assert doc.page_count == 4
    required = {
        0: ['4000', '2000', '5220', '945', '930', '2150', '250', '400', '2900', 'ТУАЛЕТНЫЙ ПРИЦЕП НА 8 КАБИН'],
        1: ['ФАСАД', 'РАЗРЕЗ 1-1', '3000', '750', '2150', 'ВИД СЗАДИ'],
        2: ['ПЛАН ТИПОВОЙ КАБИНЫ', '945', '930', '650', '230', '800', 'ИНТЕРЬЕР КАБИНЫ', '2150'],
        3: ['ПРИНЦИПИАЛЬНАЯ СХЕМА', 'БАК ПРЕСНОЙ ВОДЫ', 'БАК СТОКОВ', '250', '400', 'ВАКУУМНАЯ СТАНЦИЯ'],
    }
    bad_tokens = ['\ufffd', '□', 'Equipment']
    for i, page in enumerate(doc):
        mmw, mmh = page.rect.width / 72 * 25.4, page.rect.height / 72 * 25.4
        print(f'page {i+1}: {mmw:.1f} × {mmh:.1f} mm, images {len(page.get_images())}, fonts {len(page.get_fonts())}')
        assert abs(mmw - 594) < 0.1 and abs(mmh - 420) < 0.1
        text = page.get_text('text')
        for tok in required[i]:
            if tok not in text:
                print('  MISSING required token:', tok)
        for tok in bad_tokens:
            if tok in text:
                print('  BAD TOKEN:', repr(tok))
        # embedded fonts
        used_fonts = Counter()
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    used_fonts[span['font']] += 1
        print('  used span fonts:', dict(used_fonts))
        for f in page.get_fonts(full=True):
            # (xref, ext, type, basefont, name, encoding, referencer)
            base = f[3].split('+')[-1]
            is_used = any(base == name or base == name.replace(' ', '') for name in used_fonts)
            if f[1] == 'n/a' and is_used:
                print('  font not embedded:', f)
        # word overlap candidates
        words = page.get_text('words')
        issues = []
        for a in range(len(words)):
            wa = words[a]
            ra = pymupdf.Rect(wa[:4])
            for b in range(a + 1, len(words)):
                wb = words[b]
                rb = pymupdf.Rect(wb[:4])
                # only consider words on a similar baseline/area
                inter = overlap(ra, rb)
                if inter > 0.28 * min(area(ra), area(rb)) and inter > 0.8:
                    issues.append((round(inter, 1), wa[4], wb[4], wa[:4], wb[:4]))
        print(f'  overlapping word-pair candidates: {len(issues)}')
        for it in sorted(issues, reverse=True)[:12]:
            print('   ', it)
        # text outside the page
        outside = [w[4] for w in words if pymupdf.Rect(w[:4]).x0 < -0.2 or pymupdf.Rect(w[:4]).x1 > page.rect.width + 0.2
                   or pymupdf.Rect(w[:4]).y0 < -0.2 or pymupdf.Rect(w[:4]).y1 > page.rect.height + 0.2]
        print('  words outside page:', outside[:10])
    doc.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf')
    args = ap.parse_args()
    check(Path(args.pdf))
