import json
import sys

# Redirect output to file to avoid console encoding issues
output = []

# Check supplementary plane character
output.append("=== Supplementary Plane ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\10000-1007F.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
output.append('Block: ' + data['block'])
for r in data['characters'][:3]:
    output.append(json.dumps(r, ensure_ascii=False, indent=2))

output.append("")
output.append("=== CJK Ideographs (4E00-9FFF) ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\4E00-9FFF.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
output.append('Block: ' + data['block'])
output.append('Record count: ' + str(data['record_count']))
output.append('Assigned: ' + str(data['assigned_count']))
for r in data['characters'][:3]:
    output.append(json.dumps(r, ensure_ascii=False, indent=2))

output.append("")
output.append("=== Combining Diacritical Marks (0300-036F) ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\0300-036F.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
output.append('Block: ' + data['block'])
for r in data['characters'][:5]:
    output.append(json.dumps(r, ensure_ascii=False, indent=2))

output.append("")
output.append("=== Emoticons (1F600-1F64F) ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\1F600-1F64F.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
output.append('Block: ' + data['block'])
output.append('Record count: ' + str(data['record_count']))
for r in data['characters'][:5]:
    output.append(json.dumps(r, ensure_ascii=False, indent=2))

output.append("")
output.append("=== Mathematical Operators (2200-22FF) - Infinity ===")
with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\2200-22FF.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
for r in data['characters']:
    if r['code'] == 'U+221E':
        output.append(json.dumps(r, ensure_ascii=False, indent=2))
        break

with open('D:\\ai.webtools\\ai.webtools\\scripts\\verify_output.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print("Verification output written to verify_output.txt")
