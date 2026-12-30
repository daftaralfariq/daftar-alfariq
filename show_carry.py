import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
for m in re.finditer(r'carry', s):
    i = m.start()
    line_start = s.rfind('\n', 0, i) + 1
    line_end = s.find('\n', i)
    line = s[line_start:line_end]
    if any(k in line for k in ['carry =', 'carry:', 'carry ??', 'carry ||']):
        print(s.count('\n', 0, i) + 1, line.strip()[:160])
