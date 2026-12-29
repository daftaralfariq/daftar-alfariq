import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
for m in re.finditer(r"data-delete-emp", s):
    start = max(0, m.start() - 400)
    print('---', m.start())
    print(s[start:m.start() + 1200])
    break
# also find the click handler
i = s.find("closest('[data-delete-emp]')")
while i != -1:
    print('=== handler at', i)
    print(s[i:i + 900])
    i = s.find("closest('[data-delete-emp]')", i + 1)
