import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
for pat in ['ent: ', 'ord: ', 'schedule: [']:
    for m in re.finditer(re.escape(pat), s):
        i = m.start()
        print('===', pat, i)
        print(s[max(0, i - 500):i + 400])
        print()
