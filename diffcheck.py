import re, sys, difflib

old = open('/workspace/daftar-alfariq/new/app-20261229-135719.html', encoding='utf-8').read()
new = open('/workspace/daftar-alfariq/new/app-20261229-141730.html', encoding='utf-8').read()

# strip the palette block from new, and normalise build ids
new2 = re.sub(r'<style id="palette-navy">.*?</style>', '', new, flags=re.S)
norm = lambda s: re.sub(r'20261229-\d{6}', 'BUILDID', s)
a, b = norm(old), norm(new2)
print('identical after removing palette + build id:', a == b)
if a != b:
    for line in list(difflib.unified_diff(a.split('\n'), b.split('\n'), lineterm=''))[:40]:
        print(line[:200])
print('palette block present in new:', 'palette-navy' in new)
