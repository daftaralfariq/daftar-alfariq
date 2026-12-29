import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
i = s.find('function renderLeaves()')
print(s[i:i + 1500])
