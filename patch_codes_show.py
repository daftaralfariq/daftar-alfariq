# ================= 29 Dec: المدير يقرا كود الموظف في «الموظفين» =================
rep("""    function empCodeLabel(id) {
      const c = empCodeInfo(id);
      if (!c) return 'مفيش كود شخصي';
      if (c.disabled) return 'الكود موقوف';
      if (c.len && c.len < 4) return 'كود شخصي شغال — قصير، يفضّل تغييره لـ 4 أرقام';
      return 'كود شخصي شغال';
    }""",
"""    function empCodePlainOf(id) {
      const p = (state.empCodePlain || {})[id];
      return (p && p.code) ? String(p.code) : '';
    }
    function empCodeLabel(id) {
      const c = empCodeInfo(id);
      if (!c) return 'مفيش كود شخصي';
      const code = empCodePlainOf(id);
      if (c.disabled) return code ? ('الكود موقوف — ' + code) : 'الكود موقوف';
      return code ? ('كود شخصي: ' + code) : 'كود شخصي شغال';
    }
    async function fetchEmpCodes() {
      if (!sessionCode || sessionRole !== 'manager') return;
      try {
        const res = await apiRpc('app_emp_codes_read', { p_team: TEAM_ID, p_code: sessionCode });
        if (res && res.ok === true) {
          state.empCodePlain = res.codes || {};
          renderAll();
        }
      } catch (e) {}
    }""", 'emp code: read codes for manager')

rep("""      document.getElementById('empCodeState').textContent = c ? ((c.disabled ? 'الكود متسجل وموقوف دلوقتي' : 'الكود متسجل وشغال') + (c.len ? ' — ' + c.len + ' أرقام' : '')) : 'مفيش كود شخصي لسه';""",
"""      const shown = empCodePlainOf(id);
      document.getElementById('empCodeState').textContent = c
        ? ((c.disabled ? 'الكود متسجل وموقوف دلوقتي' : 'الكود متسجل وشغال') + (c.len ? ' — ' + c.len + ' أرقام' : '') + (shown ? ' — الكود: ' + shown : ''))
        : 'مفيش كود شخصي لسه';""", 'emp code: modal shows code')

rep("""        if (res && res.ok === true) { state.notes = res.notes || []; renderNotes(); }
        fetchSwaps();""",
"""        if (res && res.ok === true) { state.notes = res.notes || []; renderNotes(); }
        fetchSwaps();
        fetchEmpCodes();""", 'notes load: emp codes')

rep("""        await refreshCodes();
        return true;""",
"""        await refreshCodes();
        await fetchEmpCodes();
        return true;""", 'set code: refresh readable codes')
