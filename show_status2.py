import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
i = s.find('function displayStatus')
print(s[i:i + 600])
