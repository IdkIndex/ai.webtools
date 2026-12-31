import json

with open('D:\\ai.webtools\\ai.webtools\\catalogue\\blocks\\0000-007F.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print('Block:', data['block'])
print('Assigned:', data['assigned_count'])
print()
print('First 10 records:')
for r in data['characters'][:10]:
    print(f"  {r['code']}: name={r['name']!r} added={r['added_on']} type={r['type']} cat={r['category']['general']} browsing={r['category']['browsing']}")

print()
print('Sample letter A:')
for r in data['characters']:
    if r['code'] == 'U+0041':
        print(json.dumps(r, indent=2))
        break

print()
print('Sample unassigned:')
for r in data['characters']:
    if r['type'] == 'unassigned':
        print(json.dumps(r, indent=2))
        break
