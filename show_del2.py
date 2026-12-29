import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
for m in re.finditer(r"delEmp", s):
    i = m.start()
    print('---', i)
    print(s[i:i + 700])
    print()
