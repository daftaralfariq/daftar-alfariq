import re, difflib
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
i = s.find('function myBalanceHTML(emp) {', 251000)
j = s.find('    }\n\n    function renderMyDayCard', i)
actual = s[i - 4:j + 6]   # include leading indent and closing brace
p = open('/workspace/daftar-alfariq/patch_carry.py', encoding='utf-8').read()
m = re.search(r'rep\("""(    function myBalanceHTML\(emp\) \{.*?\n    \}""")', p, re.S)
mine = m.group(1)
print('equal:', actual == mine)
for line in list(difflib.unified_diff(mine.split('\n'), actual.split('\n'), 'mine', 'actual', lineterm=''))[:20]:
    print(line)
