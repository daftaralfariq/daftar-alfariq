import re
s = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
i = s.find("function renderLeaves() {\n      const box")
if i < 0:
    # find the final definition in the template
    idxs = [m.start() for m in re.finditer(r"function renderLeaves\(\)", s)]
    print('defs at', idxs)
    i = idxs[-1]
print(s[i:i + 2200])
