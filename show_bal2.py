import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
idxs = [m.start() for m in re.finditer(r'function myBalanceHTML', s)]
print('found at', idxs)
i = idxs[0]
print(repr(s[i:i + 900]))
