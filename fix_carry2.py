p = open('/workspace/daftar-alfariq/patch_carry.py', encoding='utf-8').read()
old = """    function carryNotLoaded(emp) { return carryOf(emp) === null; }"""
new = """    function carryNotLoaded(emp) {
      const c = emp ? emp.carry : null;
      return c === null || c === undefined || c === '';
    }"""
assert old in p
p = p.replace(old, new)
open('/workspace/daftar-alfariq/patch_carry.py', 'w', encoding='utf-8').write(p)

b = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
marker = '# ================= 30 Dec: \u0639\u0644\u0627\u0645\u0629 \u00ab\u0644\u0633\u0647 \u0645\u0634 \u0645\u062a\u062d\u0645\u0651\u0644\u00bb \u0639\u0644\u0649 \u0631\u0635\u064a\u062f \u0627\u0644\u0625\u062c\u0627\u0632\u0629 ================='
i = b.index(marker)
j = b.index('\nimport os, glob\n', i)
b = b[:i] + p + '\n' + b[j + 1:]
open('/workspace/daftar-alfariq/build.py', 'w', encoding='utf-8').write(b)
print('ok')
