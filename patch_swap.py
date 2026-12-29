# ================= 29 Dec: تبديل الشيفت (موظف يطلب → زميل يوافق → مدير يعتمد) =================

rep("""          <div id="myLeaveTitleEmp" class="hidden text-xs font-extrabold text-slate-800">طلباتك</div>
          <button type="button" id="myLeaveBtn" class="px-3 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold shrink-0">طلب إجازة</button>""",
"""          <div id="myLeaveTitleEmp" class="hidden text-xs font-extrabold text-slate-800">طلباتك</div>
          <div class="flex items-center gap-1.5 shrink-0">
            <button type="button" id="mySwapBtn" class="px-2.5 py-2 rounded-xl border border-slate-300 bg-white text-slate-700 text-[11px] font-bold">تبديل شيفت</button>
            <button type="button" id="myLeaveBtn" class="px-2.5 py-2 rounded-xl bg-indigo-600 text-white text-[11px] font-bold">طلب إجازة</button>
          </div>""", 'swap: requests header buttons')

rep("""        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>""",
"""        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>
        <div id="mySwapsList" class="mt-2 space-y-1.5 text-xs"></div>""", 'swap: employee list slot')

rep("""  <div id="noteModal" class="fixed inset-0 z-[56] hidden""",
"""  <div id="swapModal" class="fixed inset-0 z-[56] hidden items-center justify-center bg-slate-900/50 p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-4 shadow-xl max-h-[92vh] overflow-y-auto">
      <div class="flex items-center justify-between gap-2 mb-2">
        <h3 class="text-base font-extrabold text-slate-900">تبديل شيفت</h3>
        <button type="button" data-close-modal="swapModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <label class="block text-[11px] font-bold text-slate-500 mb-1">مع مين؟</label>
      <select id="swapWith" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm mb-2"></select>
      <label class="block text-[11px] font-bold text-slate-500 mb-1">أنهي يوم؟</label>
      <input type="date" id="swapDay" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm mb-2">
      <div id="swapPreview" class="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] font-bold text-slate-600 leading-relaxed">اختار الزميل واليوم.</div>
      <button type="button" id="swapSend" class="mt-2 w-full py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-extrabold">ابعت الطلب</button>
      <p class="text-[10px] text-slate-400 mt-2 leading-relaxed">الطلب بيمشي: الزميل يوافق، وبعدين المدير يعتمده — وبعدها بس بيتغيّر الشيفت في الجدول. الحضور بيتسجل من الموقع زي ما هو.</p>
    </div>
  </div>
  <div id="noteModal" class="fixed inset-0 z-[56] hidden""", 'swap modal')

rep("""    function renderMyLeave() {""",
"""    // ====== تبديل الشيفت ======
    const SWAP_ERR = {
      bad_code: 'الكود مش مقبول — اعمل دخول تاني',
      no_emp: 'اختار اسمك الأول من «مين انت؟»',
      no_with: 'اختار زميل',
      bad_day: 'اختار اليوم',
      past_day: 'اليوم عدّى — اختار يوم جاي',
      far_day: 'أبعد من ٦٠ يوم',
      locked: 'اليوم متأكد ومقفول — المدير يفتحه الأول',
      no_roster: 'مفيش شيفت متسجل لواحد منكم في اليوم ده',
      same_shift: 'انتوا الاتنين على نفس الشيفت — مفيش حاجة تتبدل',
      has_leave: 'في إجازة على اليوم ده — مش بيتعمل عليه تبديل',
      already_open: 'في طلب تبديل مفتوح على اليوم ده',
      not_pending: 'الطلب اتغيّر خلاص',
      closed: 'الطلب مقفول',
      forbidden: 'مش من حقك تعمل ده'
    };
    function swapErrText(code) { return SWAP_ERR[code] || 'مااتنفذش — جرّب تاني'; }
    function swapStatusText(s) {
      if (s.status === 'approved') return 'اتعتمد ✓';
      if (s.status === 'rejected') return 'مرفوض';
      if (s.status === 'agreed') return 'الزميل وافق — مستني المدير';
      if (s.status === 'pending') return s.has_code ? 'منتظر رد الزميل' : 'مستني المدير (الزميل ملوش كود)';
      return s.status || '';
    }
    async function fetchSwaps() {
      if (!sessionCode) return;
      try {
        const res = await apiRpc('app_swaps_list', { p_team: TEAM_ID, p_code: sessionCode, p_emp: (geoWhoId() || null) });
        if (res && res.ok === true) {
          state.swaps = res.swaps || [];
          renderMySwaps();
          renderMgrAlerts();
        }
      } catch (e) {}
    }
    function renderMySwaps() {
      const box = document.getElementById('mySwapsList');
      if (!box) return;
      if (sessionRole === 'manager') { box.innerHTML = ''; return; }
      const me = sessionEmp || geoWhoId();
      const mine = (state.swaps || []).filter(function (s) { return me && (s.from_emp === me || s.to_emp === me); });
      if (!mine.length) { box.innerHTML = ''; return; }
      box.innerHTML = mine.slice(0, 8).map(function (s) {
        const cls = s.status === 'approved' ? 'text-emerald-700' : (s.status === 'rejected' ? 'text-rose-600' : 'text-amber-600');
        const iAmTo = me && s.to_emp === me;
        const head = '<div class="flex items-center justify-between gap-2"><span class="font-bold text-slate-700">' + s.day + ' · ' + (s.from_code || '—') + ' ↔ ' + (s.to_code || '—') + '</span><span class="text-[10px] font-extrabold ' + cls + '">' + swapStatusText(s) + '</span></div>';
        const who = '<div class="text-[10px] font-bold text-slate-400 mt-0.5">' + (iAmTo ? ('الطلب من ' + (s.from_name || s.from_emp)) : ('مع ' + (s.to_name || s.to_emp))) + '</div>';
        const btns = (iAmTo && s.status === 'pending')
          ? '<div class="flex gap-1.5 mt-1.5"><button type="button" data-swap-answer="' + s.id + '" data-swap-yes="1" class="px-2.5 py-1 rounded-lg bg-emerald-600 text-white text-[10px] font-extrabold">موافق</button><button type="button" data-swap-answer="' + s.id + '" data-swap-yes="0" class="px-2.5 py-1 rounded-lg border border-slate-300 text-slate-600 text-[10px] font-extrabold">لأ</button></div>'
          : '';
        return '<div class="rounded-lg border border-slate-200 px-2.5 py-1.5">' + head + who + btns + '</div>';
      }).join('');
    }
    function populateSwapWith() {
      const sel = document.getElementById('swapWith');
      if (!sel) return;
      const me = sessionEmp || geoWhoId();
      const people = ((state.teamSchedule && state.teamSchedule.length) ? state.teamSchedule : (state.employees || []))
        .filter(function (e) { return e.id !== me; });
      sel.innerHTML = '<option value="">اختار الزميل…</option>' + people.map(function (e) {
        return '<option value="' + e.id + '">' + (e.name || e.id) + '</option>';
      }).join('');
    }
    function swapModalDates() {
      const dayEl = document.getElementById('swapDay');
      if (!dayEl) return;
      const t = new Date(isoDate() + 'T00:00:00');
      const mx = new Date(t.getTime() + 60 * 86400000);
      dayEl.min = isoDate();
      dayEl.max = mx.toISOString().slice(0, 10);
      if (!dayEl.value) {
        const tm = new Date(t.getTime() + 86400000);
        dayEl.value = tm.toISOString().slice(0, 10);
      }
    }
    async function swapPreview() {
      const withEl = document.getElementById('swapWith');
      const dayEl = document.getElementById('swapDay');
      const box = document.getElementById('swapPreview');
      if (!withEl || !dayEl || !box) return;
      const withId = withEl.value, day = dayEl.value;
      if (!withId || !day) { box.textContent = 'اختار الزميل واليوم.'; return; }
      box.textContent = 'بنجهز…';
      try {
        const res = await apiRpc('app_swap_look', { p_team: TEAM_ID, p_code: sessionCode, p_emp: (geoWhoId() || null), p_with: withId, p_day: day });
        if (!res || res.ok !== true) { box.textContent = swapErrText(res && res.error); return; }
        box.innerHTML = 'شيفتك: <span class="font-extrabold text-slate-800">' + (res.from_code || '—') + '</span> · شيفت ' + (res.to_name || '') + ': <span class="font-extrabold text-slate-800">' + (res.to_code || '—') + '</span>'
          + (res.has_code ? '' : '<div class="text-[10px] font-bold text-amber-600 mt-1">الزميل ملوش كود شخصي — الطلب بيروح للمدير على طول.</div>')
          + (res.locked ? '<div class="text-[10px] font-bold text-rose-600 mt-1">اليوم متأكد ومقفول.</div>' : '');
      } catch (e) { box.textContent = 'مفيش نت'; }
    }
    function renderMyLeave() {""", 'swap logic')

rep("""      renderMyLeave();
      renderNotes();
      renderMgrAlerts();""",
"""      renderMyLeave();
      renderNotes();
      renderMySwaps();
      renderMgrAlerts();""", 'renderAll: swaps')

rep("""      const leaveAlerts = pendingLeaveAlerts();
      const shiftAlerts = shiftAlertsToday();
      const all = leaveAlerts.concat(shiftAlerts);""",
"""      const leaveAlerts = pendingLeaveAlerts();
      const shiftAlerts = shiftAlertsToday();
      const swapAlerts = (state.swaps || []).filter(function (s) { return s.status === 'pending' || s.status === 'agreed'; }).map(function (s) {
        return {
          id: 'swap:' + s.id, kind: 'swap', swap: s,
          txt: 'تبديل شيفت: ' + (s.from_name || s.from_emp) + ' (' + (s.from_code || '—') + ') ↔ ' + (s.to_name || s.to_emp) + ' (' + (s.to_code || '—') + ') — ' + s.day
            + (s.status === 'agreed' ? ' · الزميل وافق' : (s.has_code ? ' · مستني رد الزميل' : ' · الزميل ملوش كود'))
        };
      });
      const all = swapAlerts.concat(leaveAlerts).concat(shiftAlerts);""", 'alerts: swaps in list')

rep("""        box.innerHTML = all.map(function (a) {
          const cls = a.kind === 'leave' ? 'bg-indigo-50 border-indigo-200 text-indigo-900' : 'bg-amber-50 border-amber-200 text-amber-900';
          return '<div class="flex items-center justify-between gap-2 rounded-lg border px-3 py-2 ' + cls + '"><span class="font-bold leading-relaxed">' + a.txt + '</span></div>';
        }).join('');""",
"""        box.innerHTML = all.map(function (a) {
          const cls = a.kind === 'leave' ? 'bg-indigo-50 border-indigo-200 text-indigo-900' : (a.kind === 'swap' ? 'bg-violet-50 border-violet-200 text-violet-900' : 'bg-amber-50 border-amber-200 text-amber-900');
          const btns = a.kind === 'swap'
            ? '<div class="flex gap-1.5 shrink-0"><button type="button" data-swap-decide="' + a.swap.id + '" data-swap-ok="1" class="px-2 py-1 rounded-lg bg-emerald-600 text-white text-[10px] font-extrabold">اعتمد</button><button type="button" data-swap-decide="' + a.swap.id + '" data-swap-ok="0" class="px-2 py-1 rounded-lg border border-slate-300 text-slate-600 text-[10px] font-extrabold">ارفض</button></div>'
            : '';
          return '<div class="flex items-center justify-between gap-2 rounded-lg border px-3 py-2 ' + cls + '"><span class="font-bold leading-relaxed">' + a.txt + '</span>' + btns + '</div>';
        }).join('');""", 'alerts: swap buttons')

rep("""    document.getElementById('notifyBtn').addEventListener('click', function () {""",
"""    document.getElementById('mySwapBtn').addEventListener('click', function () {
      const me = sessionEmp || geoWhoId();
      if (!me) { showToast('اختار اسمك الأول من «مين انت؟»'); return; }
      populateSwapWith();
      swapModalDates();
      document.getElementById('swapPreview').textContent = 'اختار الزميل واليوم.';
      openModal('swapModal');
    });
    document.addEventListener('change', function (ev) {
      if (ev.target && (ev.target.id === 'swapWith' || ev.target.id === 'swapDay')) swapPreview();
    });
    document.getElementById('swapSend').addEventListener('click', async function () {
      const withId = document.getElementById('swapWith').value;
      const day = document.getElementById('swapDay').value;
      if (!withId) { showToast('اختار الزميل'); return; }
      if (!day) { showToast('اختار اليوم'); return; }
      try {
        const res = await apiRpc('app_swap_request', { p_team: TEAM_ID, p_code: sessionCode, p_emp: (geoWhoId() || null), p_with: withId, p_day: day });
        if (!res || res.ok !== true) { showToast(swapErrText(res && res.error)); return; }
        closeModal('swapModal');
        await fetchSwaps();
        showToast(res.has_code ? 'الطلب اتبعت — لازم الزميل يوافق' : 'الطلب اتحول للمدير — الزميل ملوش كود شخصي');
      } catch (e) { showToast('مفيش نت — الطلب مااتبعتش'); }
    });
    document.addEventListener('click', async function (ev) {
      const ansBtn = ev.target.closest('[data-swap-answer]');
      if (ansBtn) {
        const id = Number(ansBtn.getAttribute('data-swap-answer'));
        const yes = ansBtn.getAttribute('data-swap-yes') === '1';
        try {
          const res = await apiRpc('app_swap_answer', { p_team: TEAM_ID, p_code: sessionCode, p_emp: (geoWhoId() || null), p_id: id, p_accept: yes });
          if (!res || res.ok !== true) { showToast(swapErrText(res && res.error)); return; }
          await fetchSwaps();
          showToast(yes ? 'وافقت على التبديل — مستني المدير' : 'رفضت التبديل');
        } catch (e) { showToast('مفيش نت — مااتنفذش'); }
        return;
      }
      const decBtn = ev.target.closest('[data-swap-decide]');
      if (decBtn) {
        const id = Number(decBtn.getAttribute('data-swap-decide'));
        const ok = decBtn.getAttribute('data-swap-ok') === '1';
        try {
          const res = await apiRpc('app_swap_decide', { p_team: TEAM_ID, p_code: sessionCode, p_id: id, p_approve: ok });
          if (!res || res.ok !== true) { showToast(swapErrText(res && res.error)); return; }
          await fetchSwaps();
          await refreshFromServer(true, true);
          renderAll();
          showToast(ok ? 'التبديل اتعتمد — الجدول اتغيّر' : 'التبديل اترفض');
        } catch (e) { showToast('مفيش نت — مااتنفذش'); }
      }
    });
    document.getElementById('notifyBtn').addEventListener('click', function () {""", 'swap wiring')

rep("""        if (typing || modalOpen()) return;
        maybeDayRollover();
        refreshFromServer(true);""",
"""        if (typing || modalOpen()) return;
        maybeDayRollover();
        refreshFromServer(true);
        fetchSwaps();""", 'polling: swaps')

rep("""        if (res && res.ok === true) { state.notes = res.notes || []; renderNotes(); }""",
"""        if (res && res.ok === true) { state.notes = res.notes || []; renderNotes(); }
        fetchSwaps();""", 'fetch notes: also swaps')
