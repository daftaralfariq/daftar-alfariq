import re
h = open('/workspace/daftar-alfariq/new/app-20261230-092353.html', encoding='utf-8').read()
for m in re.finditer(r'رصيد الإجازة السنوية', h):
    i = m.start()
    print('---', i)
    print(h[max(0, i - 600):i + 600])
    print()
