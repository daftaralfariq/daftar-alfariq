import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
for name in ['function balanceCellHTML', 'function balanceOf', 'function carryOf', 'function balanceDetailText', 'function myBalanceHTML']:
    i = s.find(name)
    print('===', name, i)
    print(s[i:i + 700] if i >= 0 else 'NOT FOUND')
    print()
