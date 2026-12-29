# ================= 29 Dec: الكود الشخصي 4 أرقام (قرار صاحب العمل: «لكل موظف 4») =================
rep("""      if (!/^[0-9]+$/.test(v)) { showToast('الكود أرقام بس'); return; }
      if (v.length < 6) { showToast('الكود لازم 6 أرقام على الأقل'); return; }""",
"""      if (!/^[0-9]+$/.test(v)) { showToast('الكود أرقام بس'); return; }
      if (v.length < 4) { showToast('الكود 4 أرقام على الأقل'); return; }""", 'emp code: 4 digits')

rep("""<input id="empCodeInput" type="text" inputmode="numeric" placeholder="كود من 6 أرقام على الأقل" class=""",
"""<input id="empCodeInput" type="text" inputmode="numeric" maxlength="12" placeholder="كود من 4 أرقام (مثال: 1234)" class=""", 'emp code: placeholder 4')

rep("""        if (!r || r.ok !== true) {
          const e = r && r.error;
          showToast(e === 'code_short' ? 'الكود لازم 6 أرقام على الأقل' : e === 'code_digits' ? 'الكود أرقام بس' : e === 'locked' ? LOCK_MSG : 'مش عارف أحفظ الكود');
          return false;
        }""",
"""        if (!r || r.ok !== true) {
          const e = r && r.error;
          showToast(e === 'code_short' ? 'الكود 4 أرقام على الأقل'
            : e === 'code_digits' ? 'الكود أرقام بس'
            : e === 'dup_emp' ? 'الكود ده مستخدم لموظف تاني — اختار كود غيره'
            : e === 'dup_team' ? 'الكود ده هو كود المدير أو كود الفريق — اختار كود غيره'
            : e === 'locked' ? LOCK_MSG : 'مش عارف أحفظ الكود');
          return false;
        }""", 'emp code: 4 digit server errors')

rep("""      if (c.len && c.len < 6) return 'كود شخصي شغال — قصير، يفضّل تغييره لـ 6 أرقام';""",
"""      if (c.len && c.len < 4) return 'كود شخصي شغال — قصير، يفضّل تغييره لـ 4 أرقام';""", 'emp code: short label 4')

rep("""(empCodeInfo(emp.id).len && empCodeInfo(emp.id).len < 6 ? 'text-amber-600' : 'text-emerald-700')""",
"""(empCodeInfo(emp.id).len && empCodeInfo(emp.id).len < 4 ? 'text-amber-600' : 'text-emerald-700')""", 'emp code: short colour 4')
