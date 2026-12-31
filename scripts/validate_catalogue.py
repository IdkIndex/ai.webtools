#!/usr/bin/env python3
"""
Phase 3: Image validation and report generation.

Validates all image references in the catalogue and generates:
  - validation report
  - storage report
  - characters-without-images list
"""

import os
import json
import time
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOGUE_DIR = os.path.join(BASE_DIR, "characters_catalouge")
BLOCKS_DIR = os.path.join(CATALOGUE_DIR, "blocks")
IMAGES_DIR = os.path.join(CATALOGUE_DIR, "images")
METADATA_DIR = os.path.join(CATALOGUE_DIR, "metadata")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")


def parse_code_hex(code):
    """Extract hex digits from U+XXXX format."""
    if code.startswith('U+'):
        return code[2:].upper()
    return code.upper()


def validate_images():
    """Validate image references across all block files."""
    total_records = 0
    records_with_image = 0
    records_without_image = 0
    broken_refs = []
    missing_files = []
    invalid_paths = []
    codepoint_mismatches = []
    zero_size_files = []
    images_seen = set()
    duplicate_filenames = []
    size_total = 0
    size_by_dir = defaultdict(int)
    count_by_dir = Counter()

    for block_file in sorted(os.listdir(BLOCKS_DIR)):
        if not block_file.endswith('.json'):
            continue
        block_path = os.path.join(BLOCKS_DIR, block_file)
        with open(block_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        for rec in data['characters']:
            total_records += 1
            img = rec.get('image')

            if img is None:
                records_without_image += 1
                continue

            records_with_image += 1

            # Check for backslashes (should be forward slashes)
            if '\\' in img:
                invalid_paths.append((rec['code'], img, 'backslashes'))

            # Check path structure
            if not img.startswith('images/'):
                invalid_paths.append((rec['code'], img, 'does not start with images/'))
                continue

            # Normalize to forward slashes
            img_norm = img.replace('\\', '/')

            # Extract subdir and filename
            parts = img_norm.split('/')
            if len(parts) != 3:
                invalid_paths.append((rec['code'], img, 'wrong path depth'))
                continue

            subdir, filename = parts[1], parts[2]

            # Check codepoint mapping
            expected_hex = parse_code_hex(rec['code']) + '.png'
            if filename != expected_hex:
                codepoint_mismatches.append((rec['code'], filename, expected_hex))

            # Check for duplicates
            if img_norm in images_seen:
                duplicate_filenames.append((rec['code'], img_norm))
            images_seen.add(img_norm)

            # Check file exists
            img_path = os.path.join(CATALOGUE_DIR, img_norm)
            if not os.path.exists(img_path):
                missing_files.append((rec['code'], img_norm))
                continue

            # Check file size
            try:
                fsize = os.path.getsize(img_path)
                size_total += fsize
                size_by_dir[subdir] += fsize
                count_by_dir[subdir] += 1
                if fsize == 0:
                    zero_size_files.append((rec['code'], img_norm))
            except OSError:
                missing_files.append((rec['code'], img_norm))

    return {
        'total_records': total_records,
        'records_with_image': records_with_image,
        'records_without_image': records_without_image,
        'broken_refs': broken_refs,
        'missing_files': missing_files,
        'invalid_paths': invalid_paths,
        'codepoint_mismatches': codepoint_mismatches,
        'zero_size_files': zero_size_files,
        'duplicate_filenames': duplicate_filenames,
        'size_total_bytes': size_total,
        'size_by_dir': dict(size_by_dir),
        'count_by_dir': dict(count_by_dir),
    }


def generate_characters_without_images():
    """List all records that have no image."""
    no_image = []
    for block_file in sorted(os.listdir(BLOCKS_DIR)):
        if not block_file.endswith('.json'):
            continue
        block_path = os.path.join(BLOCKS_DIR, block_file)
        with open(block_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        for rec in data['characters']:
            if rec.get('image') is None:
                no_image.append({
                    'code': rec['code'],
                    'name': rec.get('name'),
                    'type': rec.get('type'),
                    'block': rec.get('block'),
                    'general_category': rec.get('category', {}).get('general'),
                    'browsing': rec.get('category', {}).get('browsing'),
                })
    return no_image


def main():
    print("Phase 3: Image validation", flush=True)
    print("=" * 50, flush=True)

    os.makedirs(REPORTS_DIR, exist_ok=True)

    # Validate
    result = validate_images()
    no_image_list = generate_characters_without_images()

    # ---- Validation Report ----
    validation_report = {
        'generated': time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        'summary': {
            'total_records': result['total_records'],
            'records_with_image': result['records_with_image'],
            'records_without_image': result['records_without_image'],
            'image_coverage_percent': round(
                100 * result['records_with_image'] / result['total_records'], 2
            ) if result['total_records'] else 0,
        },
        'checks': {
            'broken_refs': len(result['broken_refs']),
            'missing_files': len(result['missing_files']),
            'invalid_paths': len(result['invalid_paths']),
            'codepoint_mismatches': len(result['codepoint_mismatches']),
            'zero_size_files': len(result['zero_size_files']),
            'duplicate_filenames': len(result['duplicate_filenames']),
        },
        'details': {
            'missing_files': result['missing_files'][:100],
            'invalid_paths': result['invalid_paths'][:100],
            'codepoint_mismatches': result['codepoint_mismatches'][:100],
            'zero_size_files': result['zero_size_files'][:100],
            'duplicate_filenames': result['duplicate_filenames'][:100],
        },
        'images_by_directory': result['count_by_dir'],
        'size_by_directory_bytes': result['size_by_dir'],
        'total_size_bytes': result['size_total_bytes'],
    }

    val_path = os.path.join(REPORTS_DIR, "image_validation_report.json")
    with open(val_path, 'w', encoding='utf-8') as f:
        json.dump(validation_report, f, ensure_ascii=False, indent=2)
    print(f"Validation report: {val_path}", flush=True)

    # ---- Storage Report ----
    storage_report = {
        'generated': time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        'total_images': sum(result['count_by_dir'].values()),
        'total_size_bytes': result['size_total_bytes'],
        'total_size_mb': round(result['size_total_bytes'] / (1024 * 1024), 2),
        'by_directory': [],
    }

    for subdir in sorted(result['count_by_dir'].keys()):
        storage_report['by_directory'].append({
            'directory': subdir,
            'image_count': result['count_by_dir'][subdir],
            'size_bytes': result['size_by_dir'].get(subdir, 0),
            'size_mb': round(result['size_by_dir'].get(subdir, 0) / (1024 * 1024), 3),
        })

    storage_path = os.path.join(REPORTS_DIR, "image_storage_report.json")
    with open(storage_path, 'w', encoding='utf-8') as f:
        json.dump(storage_report, f, ensure_ascii=False, indent=2)
    print(f"Storage report: {storage_path}", flush=True)

    # ---- Characters without images ----
    no_image_path = os.path.join(REPORTS_DIR, "characters_without_images.json")
    with open(no_image_path, 'w', encoding='utf-8') as f:
        json.dump({
            'generated': time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            'count': len(no_image_list),
            'characters': no_image_list,
        }, f, ensure_ascii=False, indent=2)
    print(f"Characters without images: {no_image_path} ({len(no_image_list)} entries)", flush=True)

    # ---- Summary ----
    print()
    print("=" * 50, flush=True)
    print("Validation summary:", flush=True)
    print(f"  Total records: {result['total_records']}", flush=True)
    print(f"  Records with image: {result['records_with_image']}", flush=True)
    print(f"  Records without image: {result['records_without_image']}", flush=True)
    print(f"  Coverage: {validation_report['summary']['image_coverage_percent']}%", flush=True)
    print(f"  Missing files: {len(result['missing_files'])}", flush=True)
    print(f"  Invalid paths: {len(result['invalid_paths'])}", flush=True)
    print(f"  Codepoint mismatches: {len(result['codepoint_mismatches'])}", flush=True)
    print(f"  Zero-size files: {len(result['zero_size_files'])}", flush=True)
    print(f"  Duplicates: {len(result['duplicate_filenames'])}", flush=True)
    print(f"  Total image size: {result['size_total_bytes'] / (1024*1024):.2f} MB", flush=True)


if __name__ == '__main__':
    main()
