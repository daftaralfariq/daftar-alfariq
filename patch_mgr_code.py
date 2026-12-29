# ================= 29 Dec: تغيير كود المدير من جوه الجلسة =================
rep("""      <div id="sharedCodeBar" class="hidden bg-white rounded-2xl border border-slate-200 p-3 flex items-center justify-between gap-2">""",
"""      <div id="mgrCodeCard" class="hidden bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[11px] font-extrabold text-slate-700">كود المدير</div>
          <button type="button" id="mgrCodeToggleBtn" class="text-[10px] font-bold text-indigo-600 underline">تغيير الكود</button>
        </div>
        <div class="text-[10px] text-slate-400 mt-1 leading-relaxed">كودك مش بيتعرض في التطبيق ومحدش يقدر يقراه — لا انت ولا أي حد تاني. لو حسيت إنه اتنسي، غيّره من هنا وانت داخل بكود المدير.</div>
        <div id="mgrCodeForm" class="hidden mt-2 space-y-1.5">
          <input id="mgrCodeNew" type="text" inputmode="numeric" maxlength="12" placeholder="الكود الجديد (4 أرقام على الأقل)" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-center text-sm font-extrabold tracking-widest">
          <input id="mgrCodeNew2" type="text" inputmode="numeric" maxlength="12" placeholder="اكتبه تاني" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-center text-sm font-extrabold tracking-widest">
          <button type="button" id="mgrCodeSaveBtn" class="w-full py-2 rounded-xl bg-indigo-600 text-white text-xs font-extrabold">حفظ كود المدير</button>
        </div>
      </div>
      <div id="sharedCodeBar" class="hidden bg-white rounded-2xl border border-slate-200 p-3 flex items-center justify-between gap-2">""", 'manager code card')

rep("""    document.getElementById('notifyBtn').addEventListener('click', function () {""",
"""    // ====== كود المدير: يتغير من جوه جلسة مدير، ومش بيتعرض في أي مكان ======
    function syncMgrCodeCard() {
      const card = document.getElementById('mgrCodeCard');
      if (!card) return;
      card.classList.toggle('hidden', sessionRole !== 'manager');
    }
    document.getElementById('mgrCodeToggleBtn').addEventListener('click', function () {
      const f = document.getElementById('mgrCodeForm');
      if (f) f.classList.toggle('hidden');
    });
    document.getElementById('mgrCodeSaveBtn').addEventListener('click', async function () {
      const a = (document.getElementById('mgrCodeNew').value || '').trim();
      const b = (document.getElementById('mgrCodeNew2').value || '').trim();
      if (!/^[0-9]+$/.test(a)) { showToast('الكود أرقام بس'); return; }
      if (a.length < 4) { showToast('الكود 4 أرقام على الأقل'); return; }
      if (a !== b) { showToast('الكودين مش زي بعض'); return; }
      try {
        const r = await apiRpc('app_manager_code_set', { p_team: TEAM_ID, p_code: sessionCode, p_new_code: a });
        if (!r || r.ok !== true) {
          const e = r && r.error;
          showToast(e === 'dup_emp' ? 'الكود ده مستخدم لموظف — اختار غيره'
            : e === 'dup_team' ? 'الكود ده هو كود الفريق — اختار غيره'
            : e === 'code_short' ? 'الكود 4 أرقام على الأقل'
            : e === 'code_digits' ? 'الكود أرقام بس'
            : e === 'locked' ? LOCK_MSG : 'مش عارف أغيّر الكود');
          return;
        }
        localStorage.setItem(CODE_KEY, a);
        sessionCode = a;
        document.getElementById('mgrCodeNew').value = '';
        document.getElementById('mgrCodeNew2').value = '';
        document.getElementById('mgrCodeForm').classList.add('hidden');
        showToast('كود المدير اتغيّر — استخدم الجديد من دلوقتي');
      } catch (e) { showToast('مفيش نت — الكود مااتغيّرش'); }
    });
    document.getElementById('notifyBtn').addEventListener('click', function () {""", 'manager code wiring')

rep("""      renderMySwaps();
      renderMgrAlerts();""",
"""      renderMySwaps();
      syncMgrCodeCard();
      renderMgrAlerts();""", 'renderAll: manager code card')
