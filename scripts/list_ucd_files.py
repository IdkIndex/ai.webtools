import urllib.request
import re

html = urllib.request.urlopen('https://www.unicode.org/Public/18.0.0/ucd/').read().decode('utf-8', errors='replace')
files = re.findall(r'href="([^"]+)"', html)
for f in sorted(files):
    if f.endswith('.txt') or f.endswith('.zip'):
        print(f)
