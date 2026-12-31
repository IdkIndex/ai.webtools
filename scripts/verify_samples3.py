import json
import sys

output = []

# Check CJK ideograph naming
output.append("=== CJK Ideographs (4E00-9FFF) - First 5 ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\4E00-9FFF.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
for r in data['characters'][:5]:
    output.append(json.dumps(r, ensure_ascii=False, indent=2))

output.append("")
output.append("=== Combining Diacritical Marks - browsing category ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\0300-036F.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
for r in data['characters'][:3]:
    output.append(f"  {r['code']}: {r['name']} browsing={r['category']['browsing']} general={r['category']['general']}")

output.append("")
output.append("=== Control characters - names ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\0000-007F.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
for r in data['characters'][:5]:
    output.append(f"  {r['code']}: name={r['name']!r} added={r['added_on']}")

output.append("")
output.append("=== Surrogates (D800-DB7F) ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\D800-DB7F.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
output.append('Block: ' + data['block'] + ' count=' + str(data['record_count']))
for r in data['characters'][:3]:
    output.append(json.dumps(r, ensure_ascii=False, indent=2))

output.append("")
output.append("=== Noncharacters sample ===")
nc_count = 0
for blk_file in ['0000-007F', '4E00-9FFF', 'E000-EFFF']:
    try:
        with open(f'D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\{blk_file}.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        for r in data['characters']:
            if r['type'] == 'noncharacter':
                output.append(f"  {r['code']}: {r['name']} block={r['block']}")
                nc_count += 1
                if nc_count >= 10:
                    break
    except FileNotFoundError:
        pass
    if nc_count >= 10:
        break

output.append("")
output.append("=== Total noncharacter count across all blocks ===")
total_nc = 0
import os
for fn in os.listdir('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks'):
    if fn.endswith('.json'):
        with open(os.path.join('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks', fn), 'r', encoding='utf-8') as f:
            data = json.load(f)
        total_nc += data.get('noncharacter_count', 0)
output.append('  Total noncharacters: ' + str(total_nc))

output.append("")
output.append("=== Total assigned count ===")
total_assigned = 0
for fn in os.listdir('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks'):
    if fn.endswith('.json'):
        with open(os.path.join('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks', fn), 'r', encoding='utf-8') as f:
            data = json.load(f)
        total_assigned += data.get('assigned_count', 0)
output.append('  Total assigned (graphic+format): ' + str(total_assigned))

with open('D:\\ai.webtools\\ai.webtools\\scripts\\verify_output2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print("Verification output written to verify_output2.txt")
