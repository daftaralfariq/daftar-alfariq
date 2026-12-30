p = open('/workspace/daftar-alfariq/patch_carry.py', encoding='utf-8').read()
old_line = """          + '<div class="text-[9px] font-bold text-indigo-600">الخصم يبدأ 1 يناير</div>';"""
new_line = """          + '<div class="text-[9px] font-bold text-indigo-600 whitespace-nowrap">من 1 يناير</div>';"""
assert old_line in p, 'line not in patch'
p = p.replace(old_line, new_line)
open('/workspace/daftar-alfariq/patch_carry.py', 'w', encoding='utf-8').write(p)

b = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
marker = '# ================= 30 Dec: \u0639\u0644\u0627\u0645\u0629 \u00ab\u0644\u0633\u0647 \u0645\u0634 \u0645\u062a\u062d\u0645\u0651\u0644\u00bb \u0639\u0644\u0649 \u0631\u0635\u064a\u062f \u0627\u0644\u0625\u062c\u0627\u0632\u0629 ================='
i = b.index(marker)
j = b.index('\nimport os, glob\n', i)
b = b[:i] + p + '\n' + b[j + 1:]
open('/workspace/daftar-alfariq/build.py', 'w', encoding='utf-8').write(b)
print('rewritten', i, j)
