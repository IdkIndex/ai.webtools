#!/usr/bin/env python3
"""
Character Map Catalogue Generator - Phase 2

Generates per-block JSON catalogue files from the Unicode Character Database (UCD 18.0.0).
Follows the approved schema from Phase 1 planning.

Sources:
  - UnicodeData.txt: code point, name, general category (with First/Last range expansion)
  - DerivedAge.txt: Unicode version introduced
  - Blocks.txt: block ranges
  - Scripts.txt / ScriptExtensions.txt: script assignments
  - NameAliases.txt: alternative names
  - DerivedCoreProperties.txt: derived properties (deprecated)
"""

import json
import os
import re
import sys
from collections import defaultdict

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UCD_DIR = os.path.join(BASE_DIR, "scripts", "ucd")
CATALOGUE_DIR = os.path.join(BASE_DIR, "characters_catalouge")
BLOCKS_DIR = os.path.join(CATALOGUE_DIR, "blocks")
IMAGES_DIR = os.path.join(CATALOGUE_DIR, "images")

VERSION = "18.0.0"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def code_point_str(cp):
    if cp <= 0xFFFF:
        return "U+%04X" % cp
    else:
        return "U+%X" % cp


def is_surrogate(cp):
    return 0xD800 <= cp <= 0xDFFF


def char_for_json(cp):
    """Return the character for JSON, or None if it's a surrogate (cannot be in JSON strings)."""
    if is_surrogate(cp):
        return None
    try:
        return chr(cp)
    except (ValueError, OverflowError):
        return None


# ---------------------------------------------------------------------------
# 1. Parse UnicodeData.txt with First/Last range expansion
# ---------------------------------------------------------------------------

def parse_unicode_data(path):
    """
    Returns dict: code_point -> {category, name, is_expanded}

    UnicodeData.txt format (semicolon-separated):
      0: code point
      1: name
      2: general category
      ...
      11: comment (actual name for control characters)
    """
    explicit = {}       # cp -> (category, name, comment)
    first_entries = {}  # cp -> (category, name)
    last_entries = {}   # cp -> (category, name)

    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            parts = line.split(';')
            if len(parts) < 2:
                continue
            cp_hex = parts[0].strip()
            if '..' in cp_hex:
                continue
            cp = int(cp_hex, 16)
            name = parts[1].strip() if len(parts) > 1 else None
            category = parts[2].strip() if len(parts) > 2 else None
            comment = parts[10].strip() if len(parts) > 10 else None

            if name and name.endswith(', First>'):
                first_entries[cp] = (category, name)
            elif name and name.endswith(', Last>'):
                last_entries[cp] = (category, name)
            else:
                explicit[cp] = (category, name, comment)

    # Expand First-Last ranges (they appear in corresponding order when sorted)
    expanded = {}
    sorted_firsts = sorted(first_entries.items())
    sorted_lasts = sorted(last_entries.items())

    for i, (first_cp, (cat, first_name)) in enumerate(sorted_firsts):
        if i < len(sorted_lasts):
            last_cp, (last_cat, last_name) = sorted_lasts[i]
            for cp in range(first_cp, last_cp + 1):
                if cp == first_cp:
                    expanded[cp] = (cat, first_name, False)
                elif cp == last_cp:
                    expanded[cp] = (last_cat, last_name, False)
                else:
                    expanded[cp] = (cat, None, True)
        else:
            expanded[first_cp] = (cat, first_name, False)

    # Build result, merging explicit entries
    result = {}
    for cp, (cat, name, is_exp) in expanded.items():
        result[cp] = {'category': cat, 'name': name, 'is_expanded': is_exp, 'comment': None}

    for cp, (cat, name, comment) in explicit.items():
        if cp in result:
            result[cp]['name'] = name
            result[cp]['is_expanded'] = False
            result[cp]['comment'] = comment
        else:
            result[cp] = {'category': cat, 'name': name, 'is_expanded': False, 'comment': comment}

    return result


def resolve_name(info, cp=None):
    """
    Resolve the display name for a character.
    For control characters, field 1 is '<control>' and field 10 (comment) has the real name.
    For CJK ideographs and other range-expanded entries without explicit names,
    generate algorithmic names.
    """
    name = info.get('name')
    comment = info.get('comment')

    if name == '<control>' and comment:
        return comment

    # Handle First/Last marker names - replace with algorithmic names
    if name and name.endswith(', First>') or name and name.endswith(', Last>'):
        name = None

    # For expanded entries with no name, generate algorithmic names
    if name is None and cp is not None:
        if 0x4E00 <= cp <= 0x9FFF:
            return 'CJK UNIFIED IDEOGRAPH-%04X' % cp
        if 0x3400 <= cp <= 0x4DBF:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION A-%04X' % cp
        if 0xAC00 <= cp <= 0xD7A3:
            return 'HANGUL SYLLABLE-%04X' % cp
        if 0x17000 <= cp <= 0x187FF:
            return 'TANGUT IDEOGRAPH-%05X' % cp
        if 0x18D00 <= cp <= 0x18D20:
            return 'TANGUT IDEOGRAPH SUPPLEMENT-%05X' % cp
        if 0x18E00 <= cp <= 0x19191:
            return 'JURCHEN CHARACTER-%05X' % cp
        if 0x20000 <= cp <= 0x2A6DF:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION B-%05X' % cp
        if 0x2A700 <= cp <= 0x2B73F:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION C-%05X' % cp
        if 0x2B740 <= cp <= 0x2B81F:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION D-%05X' % cp
        if 0x2B820 <= cp <= 0x2CEAF:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION E-%05X' % cp
        if 0x2CEB0 <= cp <= 0x2EBEF:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION F-%05X' % cp
        if 0x2EBF0 <= cp <= 0x2EE5F:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION I-%05X' % cp
        if 0x30000 <= cp <= 0x3134F:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION G-%05X' % cp
        if 0x31350 <= cp <= 0x323AF:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION H-%05X' % cp
        if 0x323B0 <= cp <= 0x323FF:
            return 'CJK UNIFIED IDEOGRAPH-EXTENSION J-%05X' % cp
        if 0x3D000 <= cp <= 0x3FC3F:
            return 'SEAL CHARACTER-%05X' % cp
        if 0xD800 <= cp <= 0xDFFF:
            return None  # Surrogates have no individual names

    return name


# ---------------------------------------------------------------------------
# 2. Parse Blocks.txt
# ---------------------------------------------------------------------------

def parse_blocks(path):
    blocks = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            m = re.match(r'^([0-9A-Fa-f]+)\s*\.\.\s*([0-9A-Fa-f]+)\s*;\s*(.+)$', line)
            if m:
                blocks.append({
                    'start': int(m.group(1), 16),
                    'end': int(m.group(2), 16),
                    'name': m.group(3).strip()
                })
    return blocks


# ---------------------------------------------------------------------------
# 3. Parse DerivedAge.txt
# ---------------------------------------------------------------------------

def parse_derived_age(path):
    ranges = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            m = re.match(r'^([0-9A-Fa-f]+)\s*\.\.\s*([0-9A-Fa-f]+)\s*;\s*(.+)$', line)
            if not m:
                m = re.match(r'^([0-9A-Fa-f]+)\s*;\s*(.+)$', line)
                if m:
                    start = int(m.group(1), 16)
                    end = start
                    version = m.group(2).strip()
                else:
                    continue
            else:
                start = int(m.group(1), 16)
                end = int(m.group(2), 16)
                version = m.group(3).strip()
            if ' #' in version:
                version = version.split(' #')[0].strip()
            ranges.append((start, end, version))
    return ranges


def age_to_added_on(version_str):
    if not version_str or version_str == 'Unassigned':
        return None
    return 'Unicode %s' % version_str


def build_age_map(age_ranges):
    age_map = {}
    for start, end, version in age_ranges:
        added_on = age_to_added_on(version)
        for cp in range(start, end + 1):
            age_map[cp] = added_on
    return age_map


# ---------------------------------------------------------------------------
# 4. Parse Scripts.txt and ScriptExtensions.txt
# ---------------------------------------------------------------------------

def parse_scripts(path):
    scripts = {}
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            m = re.match(r'^([0-9A-Fa-f]+)\s*\.\.\s*([0-9A-Fa-f]+)\s*;\s*(\S+)', line)
            if not m:
                m = re.match(r'^([0-9A-Fa-f]+)\s*;\s*(\S+)', line)
                if m:
                    start = int(m.group(1), 16)
                    end = start
                    script = m.group(2).strip()
                else:
                    continue
            else:
                start = int(m.group(1), 16)
                end = int(m.group(2), 16)
                script = m.group(3).strip()
            for cp in range(start, end + 1):
                scripts[cp] = script
    return scripts


def parse_script_extensions(path):
    ext = defaultdict(list)
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            m = re.match(r'^([0-9A-Fa-f]+)\s*\.\.\s*([0-9A-Fa-f]+)\s*;\s*([0-9A-Za-z ]+)', line)
            if not m:
                m = re.match(r'^([0-9A-Fa-f]+)\s*;\s*([0-9A-Za-z ]+)', line)
                if m:
                    start = int(m.group(1), 16)
                    end = start
                    scripts_str = m.group(2).strip()
                else:
                    continue
            else:
                start = int(m.group(1), 16)
                end = int(m.group(2), 16)
                scripts_str = m.group(3).strip()
            script_list = [s for s in scripts_str.split() if s]
            for cp in range(start, end + 1):
                ext[cp].extend(script_list)
    return ext


# ---------------------------------------------------------------------------
# 5. Parse NameAliases.txt
# ---------------------------------------------------------------------------

def parse_name_aliases(path):
    aliases = defaultdict(list)
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split(';')
            if len(parts) >= 2:
                cp = int(parts[0].strip(), 16)
                alias = parts[1].strip()
                alias_type = parts[2].strip() if len(parts) > 2 else ''
                if alias_type == 'control':
                    continue
                aliases[cp].append(alias)
    return aliases


# ---------------------------------------------------------------------------
# 6. Parse DerivedCoreProperties.txt for Deprecated
# ---------------------------------------------------------------------------

def parse_derived_core_properties(path):
    deprecated = set()
    current_property = None

    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line:
                continue
            m_prop = re.match(r'^# Derived Property:\s+(.+)', line)
            if m_prop:
                current_property = m_prop.group(1).strip()
                continue
            if line.startswith('#'):
                continue
            m = re.match(r'^([0-9A-Fa-f]+)\s*\.\.\s*([0-9A-Fa-f]+)\s*;\s*(\S+)', line)
            if not m:
                m = re.match(r'^([0-9A-Fa-f]+)\s*;\s*(\S+)', line)
                if m:
                    start = int(m.group(1), 16)
                    end = start
                    prop_name = m.group(2).strip()
                else:
                    continue
            else:
                start = int(m.group(1), 16)
                end = int(m.group(2), 16)
                prop_name = m.group(3).strip()
            if current_property == 'Deprecated':
                for cp in range(start, end + 1):
                    deprecated.add(cp)

    return deprecated


# ---------------------------------------------------------------------------
# 7. Noncharacter computation
# ---------------------------------------------------------------------------

def compute_noncharacters():
    ncs = set()
    for cp in range(0xFDD0, 0xFDF0):
        ncs.add(cp)
    for plane in range(0, 17):
        base = plane << 16
        ncs.add(base + 0xFFFE)
        ncs.add(base + 0xFFFF)
    return ncs


# ---------------------------------------------------------------------------
# 8. Browsing category mapping
# ---------------------------------------------------------------------------

def block_to_browsing(block_name, general_category):
    bn = block_name.lower()
    gc = general_category or ''

    if gc.startswith('C'):
        if gc == 'Cc':
            return 'Control Characters'
        if gc == 'Cf':
            return 'Format Characters'
        if gc == 'Cs':
            return 'Surrogates'
        if gc == 'Co':
            return 'Private Use'
        if gc == 'Cn':
            return 'Unassigned'

    if gc.startswith('Z'):
        return 'Separators'

    if gc.startswith('N'):
        return 'Numbers'

    if gc.startswith('P'):
        return 'Punctuation'

    if gc.startswith('S'):
        if 'math' in bn:
            return 'Mathematical Symbols'
        if 'currency' in bn:
            return 'Currency Symbols'
        if 'arrow' in bn:
            return 'Arrows'
        if 'technical' in bn:
            return 'Technical Symbols'
        if 'geometric' in bn:
            return 'Geometric Shapes'
        if 'dingbat' in bn:
            return 'Dingbats'
        if 'emoticon' in bn or 'pictograph' in bn:
            return 'Symbols & Pictographs'
        return 'Symbols'

    # Combining marks take priority over letters
    if gc in ('Mn', 'Mc', 'Me') or 'combining' in bn or 'diacritical' in bn:
        return 'Combining Marks'

    if gc.startswith('L'):
        if 'cjk' in bn or 'ideograph' in bn or 'seal' in bn or 'jurchen' in bn or 'tangut' in bn:
            return 'CJK Ideographs'
        if 'hangul' in bn:
            return 'Hangul'
        if 'kana' in bn or 'hiragana' in bn or 'katakana' in bn or 'bopomofo' in bn:
            return 'Kana'
        if 'greek' in bn:
            return 'Greek & Coptic'
        if 'cyrillic' in bn:
            return 'Cyrillic'
        if 'arabic' in bn:
            return 'Arabic'
        if 'hebrew' in bn:
            return 'Hebrew'
        if 'armenian' in bn:
            return 'Armenian'
        if 'georgian' in bn:
            return 'Georgian'
        if 'latin' in bn:
            return 'Latin Letters'
        if 'combining' in bn:
            return 'Combining Marks'
        return 'Letters'

    return 'Other'


# ---------------------------------------------------------------------------
# 9. Detail generation (factual only)
# ---------------------------------------------------------------------------

def generate_detail(cp, name, category):
    gc = category or ''

    if gc == 'Cc':
        if cp <= 0x1F:
            return 'C0 control character.'
        elif 0x80 <= cp <= 0x9F:
            return 'C1 control character.'
        return 'Control character.'

    if gc == 'Co':
        return 'Private-use code point; assigned for private/internal use with no standard interpretation.'

    if gc == 'Cs':
        return 'Surrogate code point; used in pairs to encode supplementary-plane characters in UTF-16.'

    if gc in ('Mn', 'Mc', 'Me'):
        return 'Combining mark; combines with a preceding base character.'

    if gc == 'Cf':
        return 'Format character; affects text processing but has no visible glyph.'

    if gc == 'Cn':
        return 'Unassigned code point with no assigned character.'

    if gc == 'Nd':
        return 'Decimal digit.'
    if gc == 'Nl':
        return 'Letter-like numeric character.'
    if gc == 'No':
        return 'Other numeric character.'

    if gc.startswith('P'):
        return 'Punctuation character.'

    if gc == 'Sc':
        return 'Currency symbol.'
    if gc == 'Sk':
        return 'Modifier symbol.'
    if gc == 'Sm':
        return 'Mathematical symbol.'
    if gc == 'So':
        return 'Other symbol.'

    if gc == 'Zs':
        return 'Space character.'
    if gc in ('Zl', 'Zp'):
        return 'Separator character.'

    if gc == 'Lu':
        return 'Uppercase letter.'
    if gc == 'Ll':
        return 'Lowercase letter.'
    if gc == 'Lt':
        return 'Titlecase letter.'
    if gc == 'Lm':
        return 'Modifier letter.'
    if gc == 'Lo':
        return 'Other letter (ideograph or unclassified letter).'

    return None


# ---------------------------------------------------------------------------
# 10. Image reference (not yet populated - Phase 3)
# ---------------------------------------------------------------------------

def build_image_ref():
    return None


# ---------------------------------------------------------------------------
# 11. Main processing
# ---------------------------------------------------------------------------

def main():
    print("Character Map Catalogue Generator")
    print("=" * 50)
    print(f"Unicode version: {VERSION}")
    print()

    os.makedirs(BLOCKS_DIR, exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)

    # ---- Load UCD data ----
    print("Loading UnicodeData.txt (with range expansion)...")
    ucd = parse_unicode_data(os.path.join(UCD_DIR, 'UnicodeData.txt'))
    print(f"  Loaded {len(ucd)} code points (including expanded ranges).")

    print("Loading Blocks.txt...")
    blocks = parse_blocks(os.path.join(UCD_DIR, 'Blocks.txt'))
    print(f"  Loaded {len(blocks)} blocks.")

    print("Loading DerivedAge.txt...")
    age_ranges = parse_derived_age(os.path.join(UCD_DIR, 'DerivedAge.txt'))
    age_map = build_age_map(age_ranges)

    print("Loading Scripts.txt...")
    scripts_map = parse_scripts(os.path.join(UCD_DIR, 'Scripts.txt'))

    print("Loading ScriptExtensions.txt...")
    script_ext_map = parse_script_extensions(os.path.join(UCD_DIR, 'ScriptExtensions.txt'))

    print("Loading NameAliases.txt...")
    aliases_map = parse_name_aliases(os.path.join(UCD_DIR, 'NameAliases.txt'))

    print("Loading DerivedCoreProperties.txt...")
    deprecated_set = parse_derived_core_properties(os.path.join(UCD_DIR, 'DerivedCoreProperties.txt'))
    noncharacter_set = compute_noncharacters()

    print(f"  Deprecated: {len(deprecated_set)}")
    print(f"  Noncharacter: {len(noncharacter_set)}")

    # ---- Counters ----
    total_records = 0
    total_by_type = defaultdict(int)

    # ---- Process each block ----
    manifest_blocks = []

    for blk in blocks:
        start = blk['start']
        end = blk['end']
        block_name = blk['name']

        records = []

        for cp in range(start, end + 1):
            # Determine properties
            if cp in ucd:
                info = ucd[cp]
                gc = info['category']
                name = resolve_name(info, cp)
                explicit = True
            elif is_surrogate(cp):
                gc = 'Cs'
                name = None
                explicit = False
            elif cp in noncharacter_set:
                gc = 'Cn'
                name = None
                explicit = False
            else:
                gc = 'Cn'
                name = None
                explicit = False

            # Determine type
            if gc == 'Cc':
                rtype = 'control'
            elif gc == 'Co':
                rtype = 'private-use'
            elif gc == 'Cs':
                rtype = 'assigned'
            elif cp in noncharacter_set:
                rtype = 'noncharacter'
            elif cp in deprecated_set:
                rtype = 'deprecated'
            elif explicit:
                rtype = 'assigned'
            else:
                rtype = 'unassigned'

            added_on = age_map.get(cp)
            if added_on is None and explicit:
                added_on = None

            cps = code_point_str(cp)
            record = {
                'character': char_for_json(cp) if (explicit or rtype in ('private-use', 'assigned', 'control', 'noncharacter')) else None,
                'code': cps,
                'name': name,
                'aliases': aliases_map.get(cp, []) if explicit else [],
                'added_on': added_on,
                'category': {
                    'general': gc,
                    'browsing': block_to_browsing(block_name, gc)
                },
                'scripts': _build_scripts(cp, scripts_map, script_ext_map) if explicit else None,
                'block': block_name,
                'detail': generate_detail(cp, name, gc),
                'image': build_image_ref(),
                'deprecated': cp in deprecated_set,
                'type': rtype,
                'sources': [
                    {
                        'name': 'UCD UnicodeData.txt',
                        'version': VERSION,
                        'url': 'https://www.unicode.org/Public/%s/ucd/UnicodeData.txt' % VERSION
                    }
                ]
            }

            records.append(record)
            total_records += 1
            total_by_type[rtype] += 1

        # Only write block file if it has at least one non-unassigned record
        has_meaningful = any(r['type'] != 'unassigned' for r in records)
        if has_meaningful:
            block_filename = '%04X-%04X.json' % (start, end)
            block_path = os.path.join(BLOCKS_DIR, block_filename)

            block_data = {
                'block': block_name,
                'start': code_point_str(start),
                'end': code_point_str(end),
                'version': VERSION,
                'record_count': len(records),
                'assigned_count': sum(1 for r in records if r['type'] == 'assigned'),
                'private_use_count': sum(1 for r in records if r['type'] == 'private-use'),
                'unassigned_count': sum(1 for r in records if r['type'] == 'unassigned'),
                'noncharacter_count': sum(1 for r in records if r['type'] == 'noncharacter'),
                'deprecated_count': sum(1 for r in records if r['type'] == 'deprecated'),
                'control_count': sum(1 for r in records if r['type'] == 'control'),
                'characters': records
            }

            with open(block_path, 'w', encoding='utf-8') as f:
                json.dump(block_data, f, ensure_ascii=False, indent=2)

            manifest_blocks.append({
                'name': block_name,
                'start': code_point_str(start),
                'end': code_point_str(end),
                'file': 'blocks/' + block_filename,
                'record_count': len(records),
                'assigned_count': block_data['assigned_count'],
                'first_version': _min_age(records)
            })

    # ---- Write manifest ----
    manifest = {
        'catalogue': 'Character Map',
        'version': VERSION,
        'unicode_version': VERSION,
        'total_records': total_records,
        'total_by_type': dict(total_by_type),
        'blocks': manifest_blocks,
        'sources': [
            {'name': 'Unicode Character Database (UCD)', 'version': VERSION,
             'url': 'https://www.unicode.org/Public/%s/ucd/' % VERSION,
             'fields': ['code', 'name', 'general_category', 'added_on']},
            {'name': 'UCD Blocks.txt', 'version': VERSION,
             'url': 'https://www.unicode.org/Public/%s/ucd/Blocks.txt' % VERSION,
             'fields': ['block']},
            {'name': 'UCD DerivedAge.txt', 'version': VERSION,
             'url': 'https://www.unicode.org/Public/%s/ucd/DerivedAge.txt' % VERSION,
             'fields': ['added_on']},
            {'name': 'UCD Scripts.txt / ScriptExtensions.txt', 'version': VERSION,
             'url': 'https://www.unicode.org/Public/%s/ucd/' % VERSION,
             'fields': ['scripts']},
            {'name': 'UCD NameAliases.txt', 'version': VERSION,
             'url': 'https://www.unicode.org/Public/%s/ucd/NameAliases.txt' % VERSION,
             'fields': ['aliases']}
        ],
        'notes': [
            'Unassigned code points within populated blocks are included with type "unassigned" and null name/detail/image.',
            'Blocks with no assigned characters are skipped entirely.',
            'Image references are not yet populated (Phase 3). All image fields are null.',
            'Deprecated characters are flagged with deprecated=true and type="deprecated".',
            'Noncharacters are computed per the Unicode specification.',
            'Private Use Area code points are all included as type "private-use".',
            'Surrogate code points have character=null (cannot be represented in JSON strings).',
            'Control character names come from UnicodeData.txt field 11 (comment).',
        ]
    }

    manifest_path = os.path.join(CATALOGUE_DIR, 'manifest.json')
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print()
    print("=" * 50)
    print("Catalogue generation complete.")
    print(f"  Total records: {total_records}")
    for t, c in sorted(total_by_type.items()):
        print(f"  {t}: {c}")
    print(f"  Block files: {len(manifest_blocks)}")
    print(f"  Manifest: {manifest_path}")
    print()


def _build_scripts(cp, scripts_map, script_ext_map):
    scripts = []
    primary = scripts_map.get(cp)
    if primary:
        scripts.append(primary)
    for s in script_ext_map.get(cp, []):
        if s not in scripts:
            scripts.append(s)
    return scripts if scripts else None


def _min_age(records):
    versions = []
    for r in records:
        if r['added_on']:
            m = re.search(r'(\d+\.\d+)', r['added_on'])
            if m:
                versions.append(float(m.group(1)))
    if not versions:
        return None
    return 'Unicode %s' % min(versions)


if __name__ == '__main__':
    main()
