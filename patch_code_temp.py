# ================= 30 Dec: علامة «مؤقت» على كود الموظف =================
rep("""    function empCodePlainOf(id) {""",
"""    function empCodeIsTemp(id) {
      const e = getEmp(id);
      return !!(e && e.codeTemp);
    }
    function empCodePlainOf(id) {""", 'emp code: temp helper')

rep("""      const code = empCodePlainOf(id);
      if (c.disabled) return code ? ('الكود موقوف — ' + code) : 'الكود موقوف';
      return code ? ('كود شخصي: ' + code) : 'كود شخصي شغال';""",
"""      const code = empCodePlainOf(id);
      const tmp = empCodeIsTemp(id) ? ' · مؤقت' : '';
      if (c.disabled) return code ? ('الكود موقوف — ' + code + tmp) : 'الكود موقوف';
      return code ? ('كود شخصي: ' + code + tmp) : 'كود شخصي شغال';""", 'emp code: temp label')

rep("""        : 'مفيش كود شخصي لسه';""",
"""        : 'مفيش كود شخصي لسه';
      if (shown && empCodeIsTemp(id)) {
        document.getElementById('empCodeState').textContent += ' — كود مؤقت، يتغيّر لما رقم الورقة ييجي';
      }""", 'emp code: temp note in modal')
