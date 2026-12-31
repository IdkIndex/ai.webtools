#!/usr/bin/env python3
"""
Phase 3: Font-based glyph rendering for Character Map images.

Renders Unicode characters from system fonts using Pillow and saves them as PNG files.
Characters with no font coverage are skipped (image stays null).
"""

import os
import json
import time

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOGUE_DIR = os.path.join(BASE_DIR, "characters_catalouge")
BLOCKS_DIR = os.path.join(CATALOGUE_DIR, "blocks")
IMAGES_DIR = os.path.join(CATALOGUE_DIR, "images")

IMAGE_SIZE = 64

# Font files to try, in priority order (Segoe UI Symbol first for broad symbol coverage)
FONT_FILES = [
    r"C:\Windows\Fonts\seguisym.ttf",
    r"C:\Windows\Fonts\seguiemj.ttf",
    r"C:\Windows\Fonts\cambriab.ttf",
    r"C:\Windows\Fonts\symbol.ttf",
    r"C:\Windows\Fonts\bsym7.ttf",
    r"C:\Windows\Fonts\simsunb.ttf",
    r"C:\Windows\Fonts\SimsunExtG.ttf",
    r"C:\Windows\Fonts\malgun.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arial.ttf",
]

SUBDIRS = ['symbols', 'mathematical', 'historic', 'rare', 'geometric', 'technical']


def image_subdir(record):
    bn = (record.get('block') or '').lower()
    gc = record.get('category', {}).get('general', '')
    browsing = record.get('category', {}).get('browsing', '')

    historic_keywords = ['cuneiform', 'hieroglyph', 'linear', 'cypriot', 'ugaritic',
                        'old persian', 'deseret', 'gothic', 'oshic', 'ancient',
                        'historic', 'egyptian', 'anatolian', 'seal', 'tangut',
                        'jurchen', 'military', 'bamum', 'medefaidrin',
                        'miao', 'yi syllable', 'ornamental', 'chess', 'dice',
                        'mahjong', 'playing cards', 'alchemical', 'arabic math',
                        'ostrian', 'caucasian', 'kharoshthi', 'brahmi',
                        'kaithi', 'syriac', 'manichaean', 'parthian',
                        'chancery', 'mongolian', 'phags', 'tai tham',
                        'new tai', 'tai le', 'buginese', 'balinese',
                        'sundanese', 'batak', 'lepcha', 'limbu',
                        'tai viet', 'tien shih', 'saurashtra',
                        'devanagari', 'bengali', 'gurmukhi', 'gujarati',
                        'oriya', 'tamil', 'telugu', 'kannada', 'malayalam',
                        'sinhala', 'thai', 'lao', 'tibetan', 'myanmar',
                        'ethiopic', 'cherokee', 'canadian', 'ogham',
                        'runic', 'tagalog', 'hanunoo', 'buhid', 'tagbanwa',
                        'yi', 'vai', 'tirhuta', 'sora sompeng', 'chakma',
                        'sharada', 'takri', 'newa', 'aksha', 'siddham',
                        'modi', 'ahom', 'dogra', 'nandinagari', 'wancho',
                        'marchen', 'masaram gondi', 'ganas', 'cham',
                        'mro', 'tulu', 'vaidu', 'kawi', 'carian',
                        'lycian', 'lydian', 'phoenician', 'old italic',
                        'musical symbols', 'epigraphic', 'inscriptional']

    if any(k in bn for k in historic_keywords):
        return 'historic'

    if 'math' in bn or gc in ('Sm',):
        return 'mathematical'

    if gc == 'So' or 'symbol' in bn or 'dingbat' in bn:
        return 'symbols'

    if 'arrow' in bn:
        return 'symbols'

    if 'geometric' in bn:
        return 'geometric'

    if 'technical' in bn or 'optical' in bn or 'control pictures' in bn:
        return 'technical'

    if browsing == 'Historic Scripts':
        return 'historic'

    if browsing == 'CJK Ideographs' and ('Extension' in (record.get('block') or '') or 'Seal' in (record.get('block') or '') or 'Jurchen' in (record.get('block') or '') or 'Tangut' in (record.get('block') or '')):
        return 'historic'

    return 'symbols'


def font_has_glyph(font, char):
    """Check if a font has a non-zero bounding box for the character."""
    try:
        bbox = font.getbbox(char)
        if bbox is None:
            return False
        return (bbox[2] > bbox[0] or bbox[3] > bbox[1])
    except Exception:
        return False


def render_glyph(char, font, size=IMAGE_SIZE):
    """Render a character to a transparent PNG surface. Returns PIL Image or None."""
    try:
        # Get bounding box to determine if glyph exists
        bbox = font.getbbox(char)
        if bbox is None:
            return None
        if bbox[2] <= bbox[0] and bbox[3] <= bbox[1]:
            return None

        # Create transparent canvas
        canvas = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        # Calculate position to center the glyph
        glyph_w = bbox[2] - bbox[0]
        glyph_h = bbox[3] - bbox[1]
        x = (size - glyph_w) // 2 - bbox[0]
        y = (size - glyph_h) // 2 - bbox[1]

        # Draw the glyph in black
        draw.text((x, y), char, font=font, fill=(0, 0, 0, 255))

        return canvas
    except Exception:
        return None


def main():
    print("Phase 3: Font-based glyph rendering (Pillow)", flush=True)
    print("=" * 50, flush=True)

    # Ensure image directories exist
    for subdir in SUBDIRS:
        os.makedirs(os.path.join(IMAGES_DIR, subdir), exist_ok=True)

    block_files = sorted([f for f in os.listdir(BLOCKS_DIR) if f.endswith('.json')])
    print(f"Found {len(block_files)} block files", flush=True)

    # Pre-load fonts
    fonts = []
    for font_file in FONT_FILES:
        if not os.path.exists(font_file):
            print(f"  Font not found: {font_file}", flush=True)
            continue
        try:
            font = ImageFont.truetype(font_file, IMAGE_SIZE * 1.5)
            fonts.append((font_file, font))
        except Exception as e:
            print(f"  Failed to load {font_file}: {e}", flush=True)

    print(f"Loaded {len(fonts)} fonts", flush=True)

    total_processed = 0
    images_generated = 0
    images_updated = 0
    start_time = time.time()

    for block_idx, block_file in enumerate(block_files):
        block_path = os.path.join(BLOCKS_DIR, block_file)
        try:
            with open(block_path, 'r', encoding='utf-8') as f:
                block_data = json.load(f)
        except Exception:
            continue

        updated = False

        for record in block_data.get('characters', []):
            rtype = record.get('type', '')
            if rtype in ('surrogate', 'unassigned', 'noncharacter', 'private-use'):
                continue

            char = record.get('character')
            if char is None:
                continue

            gc = record.get('category', {}).get('general', '')
            browsing = record.get('category', {}).get('browsing', '')

            # Skip ordinary letters/numbers
            if gc in ('Lu', 'Ll', 'Lt') and record.get('block') == 'Basic Latin':
                continue
            if gc in ('Lu', 'Ll', 'Lt') and 'Latin' in (record.get('block') or ''):
                continue
            if gc in ('Nd', 'Nl', 'No'):
                continue
            if gc in ('Lu', 'Ll', 'Lt', 'Lm', 'Lo'):
                if browsing in ('Historic Scripts', 'CJK Ideographs', 'Hangul'):
                    pass
                elif 'Extension' in (record.get('block') or '') or 'Seal' in (record.get('block') or '') or 'Jurchen' in (record.get('block') or '') or 'Tangut' in (record.get('block') or ''):
                    pass
                else:
                    continue

            total_processed += 1

            # Try each font for coverage
            found = False
            for font_file, font in fonts:
                if not font_has_glyph(font, char):
                    continue

                canvas = render_glyph(char, font, IMAGE_SIZE)
                if canvas is None:
                    continue

                code_hex = record['code'][2:].upper()
                subdir = image_subdir(record)
                filename = f"{code_hex}.png"
                image_path = os.path.join(IMAGES_DIR, subdir, filename)

                if not os.path.exists(image_path):
                    canvas.save(image_path)
                    record['image'] = os.path.join('images', subdir, filename)
                    images_generated += 1
                    updated = True
                else:
                    record['image'] = os.path.join('images', subdir, filename)
                    images_updated += 1
                    updated = True
                found = True
                break

            if total_processed % 5000 == 0:
                elapsed = time.time() - start_time
                print(f"  Processed {total_processed} chars | {images_generated} new | {images_updated} existing | {elapsed:.0f}s", flush=True)

        if updated:
            with open(block_path, 'w', encoding='utf-8') as f:
                json.dump(block_data, f, ensure_ascii=False, indent=2)

    elapsed = time.time() - start_time
    print()
    print("=" * 50, flush=True)
    print("Rendering complete.", flush=True)
    print(f"  Characters processed: {total_processed}", flush=True)
    print(f"  Images generated: {images_generated}", flush=True)
    print(f"  Images updated: {images_updated}", flush=True)
    print(f"  Elapsed: {elapsed:.0f}s", flush=True)
    print()


if __name__ == '__main__':
    main()
