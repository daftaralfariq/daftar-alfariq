p = open('/workspace/daftar-alfariq/patch_carry.py', encoding='utf-8').read()

old = """rep(\"\"\"          + '<span class="text-[10px] font-bold text-amber-600">الرصيد الافتتاحي مش متحدد</span></span>';\"\"\","""
new = """rep(\"\"\"      if (!b.started) {
        return '<span class="inline-flex flex-col leading-tight">'
          + '<span class="font-extrabold text-indigo-700">يبدأ 1 يناير</span>'
          + '<span class="text-[10px] font-bold text-slate-500">' + b.base + ' يوم · مفيش خصم قبل كده</span></span>';
      }\"\"\",
\"\"\"      if (!b.started) {
        return '<span class="inline-flex flex-col leading-tight">'
          + '<span class="font-extrabold text-indigo-700">يبدأ 1 يناير</span>'
          + '<span class="text-[10px] font-bold text-slate-500">' + b.base + ' يوم · مفيش خصم قبل كده</span>'
          + (carryNotLoaded(emp) ? '<span class="mt-0.5">' + carryPillHTML() + '</span>' : '')
          + '</span>';
      }\"\"\", 'carry: manager card pill (before 1 Jan)')

rep(\"\"\"          + '<span class="text-[10px] font-bold text-amber-600">الرصيد الافتتاحي مش متحدد</span></span>';\"\"\","""
assert old in p, 'anchor missing'
p = p.replace(old, new, 1)

old2 = """      return compact ? txt : '<span class="inline-flex flex-col leading-tight">' + txt + '</span>';"""
new2 = """      return compact ? txt : '<span class="inline-flex flex-col leading-tight">' + txt
        + (carryNotLoaded(emp) ? '<span class="mt-0.5">' + carryPillHTML() + '</span>' : '') + '</span>';"""
assert old2 in p, 'known-branch anchor missing'
p = p.replace(old2, new2, 1)
open('/workspace/daftar-alfariq/patch_carry.py', 'w', encoding='utf-8').write(p)

b = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
marker = '# ================= 30 Dec: \u0639\u0644\u0627\u0645\u0629 \u00ab\u0644\u0633\u0647 \u0645\u0634 \u0645\u062a\u062d\u0645\u0651\u0644\u00bb \u0639\u0644\u0649 \u0631\u0635\u064a\u062f \u0627\u0644\u0625\u062c\u0627\u0632\u0629 ================='
i = b.index(marker)
j = b.index('\nimport os, glob\n', i)
b = b[:i] + p + '\n' + b[j + 1:]
open('/workspace/daftar-alfariq/build.py', 'w', encoding='utf-8').write(b)
print('ok')
