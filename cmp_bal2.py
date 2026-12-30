import re
html = open('/workspace/daftar-alfariq/new/app-20261230-000307.html', encoding='utf-8').read()
p = open('/workspace/daftar-alfariq/patch_carry.py', encoding='utf-8').read()
m = re.search(r'rep\("""(    function myBalanceHTML\(emp\) \{.*?\n    \}""")', p, re.S)
mine = m.group(1)
print('in built html:', mine in html)
i = html.find('function myBalanceHTML')
print(repr(html[i - 4:i + 700]))
