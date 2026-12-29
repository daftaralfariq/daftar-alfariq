src = open('/workspace/daftar-alfariq/patch_codes_show.py', encoding='utf-8').read()
old = '''rep("""    function empCodeLabel(id) {
      const c = empCodeInfo(id);
      if (!c) return 'مفيش كود شخصي';
      return c.disabled ? 'الكود موقوف' : 'كود شخصي شغال';
    }""",'''
new = '''rep("""    function empCodeLabel(id) {
      const c = empCodeInfo(id);
      if (!c) return 'مفيش كود شخصي';
      if (c.disabled) return 'الكود موقوف';
      if (c.len && c.len < 4) return 'كود شخصي شغال — قصير، يفضّل تغييره لـ 4 أرقام';
      return 'كود شخصي شغال';
    }""",'''
assert old in src
open('/workspace/daftar-alfariq/patch_codes_show.py', 'w', encoding='utf-8').write(src.replace(old, new))

b = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
marker = '# ================= 29 Dec: \u0627\u0644\u0645\u062f\u064a\u0631 \u064a\u0642\u0631\u0627 \u0643\u0648\u062f \u0627\u0644\u0645\u0648\u0638\u0641 \u0641\u064a \u00ab\u0627\u0644\u0645\u0648\u0638\u0641\u064a\u0646\u00bb ================='
i = b.index(marker)
j = b.index('\nimport os, glob\n', i)
b = b[:i] + src.replace(old, new) + '\n' + b[j+1:]
open('/workspace/daftar-alfariq/build.py', 'w', encoding='utf-8').write(b)
print('rewritten', i, j)
