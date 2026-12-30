import re
h = open('/workspace/daftar-alfariq/new/app-20261230-092119.html', encoding='utf-8').read()
for m in re.finditer(r"myLeaveBalance", h):
    i = m.start()
    print('---', i)
    print(h[max(0, i - 500):i + 500].replace('\n', '\n'))
    print()
