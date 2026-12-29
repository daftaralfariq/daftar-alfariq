import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
for m in re.finditer(r"empForm|newEmp|addEmpBtn|saveEmpBtn|employees\.push", s):
    i = m.start()
    print('===', m.group(0), i)
    print(s[max(0, i - 200):i + 900])
    print()
    if i > 200000:
        break
