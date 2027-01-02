import re, sys, json, os

# كل المسارات نسبية للريبو: clone → build.py → app/index.html
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src', 'app-gemini.html')
OUT = os.path.join(ROOT, 'app', 'index.html')
# المفتاح العام (publishable) بتاع Supabase — بيظهر في الصفحة نفسها، محمي بالـ RLS
PUB = 'sb_publishable_1IS3Sa-mBwDu0pvYBv8Nwg_hwnS33TF'
URL = 'https://fwsyhjtuippyvfoyvxen.supabase.co'

src = open(SRC, encoding='utf-8').read()

# 1) cut the app's own document starting at <meta charset
i = src.index('  <meta charset="UTF-8">')
body = src[i:]
out = '<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head>\n' + '<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">\n  <meta http-equiv="Pragma" content="no-cache">\n  <meta http-equiv="Expires" content="0">\n' + body

def rep(old, new, label):
    global out
    assert old in out, 'MISSING: ' + label
    assert out.count(old) == 1, 'NOT UNIQUE: ' + label + ' count=' + str(out.count(old))
    out = out.replace(old, new)

# 2) auth overlay + demo reset button right after <body>
AUTH = '''
  <!-- شاشة الدخول -->
  <div id="authScreen" class="fixed inset-0 z-[100] bg-slate-100 flex items-center justify-center p-4">
    <div class="w-full max-w-sm bg-white rounded-2xl shadow-xl border border-slate-200 p-5">
      <div class="flex items-center gap-2.5 mb-1">
        <div class="w-9 h-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center shrink-0">
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
        </div>
        <div>
          <h2 class="text-base font-extrabold text-slate-900 leading-tight">دَفتر الفريق</h2>
          <p class="text-[11px] text-slate-500 leading-tight">الحضور والجدول وطلبات الإجازات</p>
        </div>
      </div>
      <p id="buildStamp" class="text-[10px] text-slate-400 font-bold mt-3">—</p>
      <p id="authHint" class="text-xs text-slate-500 mt-2 mb-3">ادخل كود الفريق. كود المدير بيفتح صلاحيات التعديل والموافقة.</p>

      <form id="loginForm" class="space-y-2.5">
        <input id="loginCode" type="text" inputmode="numeric" autocomplete="off" placeholder="كود الدخول"
               class="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-center text-base font-extrabold tracking-widest" />
        <button type="submit" class="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-extrabold transition">دخول</button>
      </form>

      <div id="setupBox" class="hidden space-y-2.5">
        <input id="setupStaff" type="text" inputmode="numeric" placeholder="كود الفريق — مثال 12345678"
               class="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-center text-sm font-bold" />
        <input id="setupManager" type="text" inputmode="numeric" placeholder="كود المدير — مختلف عن كود الفريق"
               class="w-full px-3 py-2.5 rounded-xl border border-slate-200 text-center text-sm font-bold" />
        <button id="setupBtn" type="button" class="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-extrabold transition">حفظ الأكواد وابدأ</button>
      </div>

      <p id="authMsg" class="text-[11px] text-rose-600 mt-2 text-center min-h-[14px]"></p>
    </div>
  </div>

  <button id="clearDemoBtn" type="button" class="hidden fixed bottom-4 left-4 z-40 px-3 py-2 rounded-xl bg-rose-600 text-white text-[11px] font-extrabold shadow-lg">امسح البيانات التجريبية</button>
'''
rep('<body class="min-h-screen flex flex-col">',
    '<body class="min-h-screen flex flex-col">\n' + AUTH, 'body open')

# 3) id on role toggle
rep('<div class="flex items-center bg-slate-100 p-1 rounded-xl border border-slate-200" role="group" aria-label="تبديل الصلاحية">',
    '<div id="roleToggle" class="flex items-center bg-slate-100 p-1 rounded-xl border border-slate-200" role="group" aria-label="تبديل الصلاحية">',
    'role toggle id')

# 4) chart titles
rep('<h2 class="text-sm sm:text-base font-extrabold text-slate-900">توزيع حضور الأسبوع</h2>',
    '<h2 class="text-sm sm:text-base font-extrabold text-slate-900">توزيع الشيفتات على الأسبوع</h2>', 'chart title')
rep('<p class="text-xs text-slate-500">نظرة سريعة على التزام الفريق يوم بيوم</p>',
    '<p class="text-xs text-slate-500">عدد الموظفين في كل شيفت، يوم بيوم</p>', 'chart subtitle')

# 5) replace loadState + saveState + let state
start = out.index('    function loadState() {')
end_marker = '    let state = loadState();'
end = out.index(end_marker) + len(end_marker)

CORE = r'''    // ====== الاتصال بالسيرفر (Supabase) ======
    const SUPABASE_URL = '__URL__';
    const SUPABASE_KEY = '__KEY__';
    const TEAM_ID = 'room-service';
    const CODE_KEY = 'team_code_v1';

    let sessionCode = '';
    let sessionRole = 'staff';
    let lastUpdatedAt = null;
    let serverSnapshot = { employees: [], leaves: [] };
    let syncTimer = null;
    let saveTimer = null;
    // «جدول جديد» بيتبعت بس لما المدير يعدّل خانة في الجدول، مش لما الحفظ يمرّر أسابيع جديدة من السيرفر
    let rosterEdited = false;
    let lastSchedulePushAt = 0;

    async function apiRpc(fn, body) {
      const res = await fetch(SUPABASE_URL + '/rest/v1/rpc/' + fn, {
        method: 'POST',
        headers: {
          'apikey': SUPABASE_KEY,
          'Authorization': 'Bearer ' + SUPABASE_KEY,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(body)
      });
      if (!res.ok) throw new Error('http_' + res.status);
      return await res.json();
    }

    function clone(o) { return JSON.parse(JSON.stringify(o)); }

    function buildState(data) {
      const def = getDefaultState();
      const s = Object.assign({}, def, data || {});
      if (!Array.isArray(s.employees)) s.employees = [];
      if (!Array.isArray(s.leaves)) s.leaves = [];
      return s;
    }

    function takeSnapshot() {
      serverSnapshot = { employees: clone(state.employees), leaves: clone(state.leaves) };
    }

    function computePatch() {
      const patch = {};
      const prevEmps = new Map(serverSnapshot.employees.map(function (e) { return [e.id, e]; }));
      const nowEmps = new Map(state.employees.map(function (e) { return [e.id, e]; }));
      const changed = [];
      state.employees.forEach(function (e) {
        const old = prevEmps.get(e.id);
        if (!old) { changed.push(e); return; }
        if (JSON.stringify(old) === JSON.stringify(e)) return;
        // بنبعت المفاتيح اللي اتغيّرت بس: حفظ الحضور مايبعتش الأسابيع، فمايمسحش جدول اتكتب من برّه التطبيق
        const delta = { id: e.id };
        Object.keys(e).forEach(function (k) {
          if (k === 'id') return;
          if (JSON.stringify(e[k]) !== JSON.stringify(old[k])) delta[k] = e[k];
        });
        Object.keys(old).forEach(function (k) {
          if (k !== 'id' && !(k in e)) delta[k] = null;
        });
        changed.push(delta);
      });
      const deleted = Array.from(prevEmps.keys()).filter(function (id) { return !nowEmps.has(id); });
      if (changed.length) patch.employees = changed;
      if (deleted.length) patch.employees_deleted = deleted;

      const prevLeaves = new Map(serverSnapshot.leaves.map(function (l) { return [l.id, l]; }));
      const nowLeaves = new Map(state.leaves.map(function (l) { return [l.id, l]; }));
      const changedL = [];
      state.leaves.forEach(function (l) {
        const old = prevLeaves.get(l.id);
        if (!old || JSON.stringify(old) !== JSON.stringify(l)) changedL.push(l);
      });
      const deletedL = Array.from(prevLeaves.keys()).filter(function (id) { return !nowLeaves.has(id); });
      if (changedL.length) patch.leaves = changedL;
      if (deletedL.length) patch.leaves_deleted = deletedL;
      return patch;
    }

    async function pushChanges() {
      if (!sessionCode) return;
      const patch = computePatch();
      if (!Object.keys(patch).length) return;
      try {
        const res = await apiRpc('app_patch', { p_team: TEAM_ID, p_code: sessionCode, p_patch: patch });
        if (!res || res.ok !== true) {
          if (res && res.error === 'forbidden') showToast('التعديل ده للمدير بس');
          else if (res && res.error === 'bad_code') showToast('الكود اتغير — سجّل الدخول تاني');
          else showToast('التعديل ما اتحفظش على السيرفر');
          return;
        }
        if (res.updated_at) lastUpdatedAt = res.updated_at;
        takeSnapshot();
      } catch (err) {
        showToast('مفيش نت — التعديل لسه ما اتحفظش على السيرفر');
      }
    }

    function saveState() {
      if (saveTimer) clearTimeout(saveTimer);
      saveTimer = setTimeout(pushChanges, 200);
    }

    function modalOpen() {
      return ['shiftModal', 'leaveModal', 'empModal'].some(function (id) {
        const el = document.getElementById(id);
        return el && !el.classList.contains('hidden');
      });
    }

    async function refreshFromServer(silent, force) {
      if (!sessionCode) return;
      try {
        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: sessionCode });
        if (!res || res.ok !== true) return;
        if (force || (res.updated_at && res.updated_at !== lastUpdatedAt)) {
          lastUpdatedAt = res.updated_at;
          const fresh = buildState(res.data);
          state.employees = fresh.employees;
          state.leaves = fresh.leaves;
          takeSnapshot();
          renderAll();
          if (!silent) showToast('تم تحديث البيانات من السيرفر');
        }
      } catch (e) {}
    }

    function startPolling() {
      if (syncTimer) clearInterval(syncTimer);
      syncTimer = setInterval(function () {
        if (document.hidden) return;
        const el = document.activeElement;
        const typing = el && ['INPUT', 'TEXTAREA', 'SELECT'].indexOf(el.tagName) >= 0;
        if (typing || modalOpen()) return;
        refreshFromServer(true);
      }, 10000);
      window.addEventListener('focus', function () { if (!modalOpen()) refreshFromServer(true); });
      window.addEventListener('online', function () { refreshFromServer(true); });
    }

    function showAuth(msg) {
      document.body.classList.remove('authed');
      document.getElementById('authScreen').classList.remove('hidden');
      document.getElementById('authMsg').textContent = msg || '';
    }

    function hideAuth() {
      document.getElementById('authScreen').classList.add('hidden');
      document.body.classList.add('authed');
    }

    function applySession() {
      state.role = sessionRole === 'manager' ? 'manager' : 'employee';
      const toggle = document.getElementById('roleToggle');
      if (toggle) toggle.classList.toggle('hidden', sessionRole !== 'manager');
      const demoBtn = document.getElementById('clearDemoBtn');
      if (demoBtn) {
        const stillDemo = state.employees.length > 0 && state.employees.every(function (e) { return /^e\d+$/.test(e.id); });
        demoBtn.classList.toggle('hidden', sessionRole !== 'manager' || !stillDemo);
      }
      updateRoleUI();
    }

    async function enterApp(code, res) {
      sessionCode = code;
      sessionRole = res.role;
      lastUpdatedAt = res.updated_at || null;
      localStorage.setItem(CODE_KEY, code);
      const data = res.data || {};
      state = buildState(data);
      if (Array.isArray(data.employees)) {
        takeSnapshot();
      } else {
        // أول تشغيل: مفيش بيانات على السيرفر — ارفع القائمة الافتراضية
        serverSnapshot = { employees: [], leaves: [] };
        saveState();
      }
      applySession();
      hideAuth();
      setTab(state.activeTab || 'overview');
      renderAll();
      startPolling();
    }

    async function boot() {
      let setup = true;
      let reachable = false;
      try {
        const st = await apiRpc('app_status', { p_team: TEAM_ID });
        if (st && st.ok) { setup = st.setup !== false; reachable = true; }
      } catch (e) {}
      if (!reachable) {
        showAuth('مفيش اتصال بالسيرفر — اتأكد من النت وافتح الصفحة تاني.');
        return;
      }

      if (!setup) {
        document.getElementById('loginForm').classList.add('hidden');
        document.getElementById('setupBox').classList.remove('hidden');
        document.getElementById('authHint').textContent = 'أول تشغيل: اختار كودين — كود الفريق هتبعته للزملاء، وكود المدير ليك انت.';
        showAuth('');
        return;
      }

      const saved = localStorage.getItem(CODE_KEY);
      if (!saved) { showAuth(''); return; }

      try {
        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: saved });
        if (res && res.ok === true) { await enterApp(saved, res); return; }
        localStorage.removeItem(CODE_KEY);
        showAuth('الكود مش صح — جرّب تاني');
      } catch (e) {
        showAuth('مفيش اتصال بالنت. جرّب تاني بعد شوية.');
      }
    }

    let state = getDefaultState();'''

CORE = CORE.replace('__URL__', URL).replace('__KEY__', PUB)
out = out[:start] + CORE + out[end:]

# 6) setRole guard
rep("""    function setRole(role) {
      state.role = role;""",
    """    function setRole(role) {
      if (role === 'manager' && sessionRole !== 'manager') {
        showToast('وضع المدير محتاج كود المدير');
        return;
      }
      state.role = role;""", 'setRole guard')

# 7) replace renderChart body
cs = out.index('    function renderChart() {')
ce = out.index('    function renderOverviewLists() {')
NEWCHART = r'''    function renderChart() {
      const canvas = document.getElementById('attendanceChart');
      if (!canvas || typeof Chart === 'undefined') return;
      const ctx = canvas.getContext('2d');
      if (attendanceChart) attendanceChart.destroy();

      const keys = Object.keys(SHIFT_TYPES);
      const counts = {};
      keys.forEach(function (k) { counts[k] = []; });
      const wkStart = weekStartForRender();
      for (let d = 0; d < 7; d++) {
        const dayCounts = {};
        keys.forEach(function (k) { dayCounts[k] = 0; });
        state.employees.forEach(function (emp) {
          const key = rosterFamily(codeAt(emp, wkStart, d));
          dayCounts[key] = (dayCounts[key] || 0) + 1;
        });
        keys.forEach(function (k) { counts[k].push(dayCounts[k]); });
      }
      const SHIFT_COLORS = { morning: '#4f46e5', minibar: '#14b8a6', evening: '#a855f7', night: '#0f172a', off: '#f59e0b', vacation: '#e11d48', butler: '#0ea5e9', none: '#e2e8f0' };

      attendanceChart = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: DAYS,
          datasets: keys.map(function (k) {
            return { label: SHIFT_TYPES[k].label, data: counts[k], backgroundColor: SHIFT_COLORS[k] || '#cbd5e1', borderRadius: 6, barPercentage: 0.7 };
          })
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: 'bottom',
              rtl: true,
              labels: { font: { family: 'Cairo', weight: '700', size: 11 }, usePointStyle: true }
            }
          },
          scales: {
            x: { stacked: true, grid: { display: false }, ticks: { font: { family: 'Cairo', weight: '700', size: 11 } } },
            y: { stacked: true, beginAtZero: true, ticks: { stepSize: 1, font: { family: 'Cairo', size: 11 } }, grid: { color: '#f1f5f9' } }
          }
        }
      });
    }

'''
out = out[:cs] + NEWCHART + out[ce:]

# 8) init call
rep("""    setTab(state.activeTab || 'overview');
    renderAll();""", """    boot();""", 'init call')

# 9) login + setup handlers, appended before init
HANDLERS = r'''    // ====== شاشة الدخول ======
    document.getElementById('loginForm').addEventListener('submit', async function (e) {
      e.preventDefault();
      const code = document.getElementById('loginCode').value.trim();
      if (!code) { showAuth('اكتب الكود الأول'); return; }
      try {
        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: code });
        if (!res || res.ok !== true) { showAuth('الكود مش صح — جرّب تاني'); return; }
        document.getElementById('loginCode').value = '';
        await enterApp(code, res);
        showToast('أهلاً بيك 👋');
      } catch (err) {
        showAuth('مفيش اتصال بالنت. جرّب تاني بعد شوية.');
      }
    });

    document.getElementById('setupBtn').addEventListener('click', async function () {
      const s = document.getElementById('setupStaff').value.trim();
      const m = document.getElementById('setupManager').value.trim();
      if (s.length < 4 || m.length < 4) { showAuth('كل كود لازم 4 أرقام على الأقل'); return; }
      if (s === m) { showAuth('كود المدير لازم يكون مختلف عن كود الفريق'); return; }
      try {
        const res = await apiRpc('app_setup', { p_team: TEAM_ID, p_staff_code: s, p_manager_code: m });
        if (!res || res.ok !== true) {
          showAuth(res && res.error === 'already_setup' ? 'الأكواد متظبطة قبل كده' : 'مش عارف أحفظ الأكواد، جرّب تاني');
          return;
        }
        const login = await apiRpc('app_get', { p_team: TEAM_ID, p_code: m });
        if (login && login.ok === true) {
          await enterApp(m, login);
          showToast('تمام — الأكواد اتحفظت. ابعت كود الفريق للزملاء.');
        }
      } catch (err) {
        showAuth('مفيش اتصال بالنت. جرّب تاني بعد شوية.');
      }
    });

    function logout() {
      sessionCode = '';
      sessionRole = 'staff';
      localStorage.removeItem(CODE_KEY);
      if (syncTimer) { clearInterval(syncTimer); syncTimer = null; }
      if (saveTimer) { clearTimeout(saveTimer); saveTimer = null; }
      state = getDefaultState();
      serverSnapshot = { employees: [], leaves: [] };
      lastUpdatedAt = null;
      const codeInput = document.getElementById('loginCode');
      if (codeInput) codeInput.value = '';
      showAuth('اتقفلت الجلسة على الجهاز ده — ادخل الكود تاني.');
    }

    document.getElementById('logoutBtn').addEventListener('click', logout);

    document.getElementById('editSaveBtn').addEventListener('click', function () {
      if (state.role !== 'manager' || !currentEditEmp) return;
      const emp = getEmp(currentEditEmp);
      if (!emp) return;
      const name = document.getElementById('editName').value.trim();
      if (!name) { showToast('الاسم مطلوب'); return; }
      emp.name = name;
      emp.role = document.getElementById('editRole').value.trim();
      emp.dept = document.getElementById('editDept').value.trim();
      emp.phone = document.getElementById('editPhone').value.trim();
      const ent = Number(document.getElementById('editEnt').value);
      emp.ent = Number.isFinite(ent) && ent >= 0 ? ent : DEFAULT_ENTITLEMENT;
      const carryRaw = document.getElementById('editCarry').value.trim();
      emp.carry = carryRaw === '' ? null : Math.max(0, Number(carryRaw) || 0);
      saveState();
      closeModal('empEditModal');
      renderAll();
      showToast('تم حفظ بيانات ' + emp.name);
      currentEditEmp = null;
    });

    document.getElementById('balSaveBtn').addEventListener('click', function () {
      if (state.role !== 'manager' || !currentBalanceEmp) return;
      const emp = getEmp(currentBalanceEmp);
      if (!emp) return;
      const entRaw = document.getElementById('balEnt').value.trim();
      const carryRaw = document.getElementById('balCarry').value.trim();
      const ent = Number(entRaw);
      emp.ent = Number.isFinite(ent) && ent >= 0 ? ent : DEFAULT_ENTITLEMENT;
      emp.carry = carryRaw === '' ? null : Math.max(0, Number(carryRaw) || 0);
      saveState();
      closeModal('balanceModal');
      currentEmpRenderSafe();
      showToast('تم حفظ رصيد ' + emp.name);
      currentBalanceEmp = null;
    });

    function currentEmpRenderSafe() { renderAll(); }

    document.getElementById('clearDemoBtn').addEventListener('click', function () {
      if (sessionRole !== 'manager') return;
      if (!confirm('هتمسح كل الموظفين وطلبات الإجازة الحالية من السيرفر. متأكد؟')) return;
      state.employees = [];
      state.leaves = [];
      saveState();
      renderAll();
      showToast('اتمسحت — ضيف فريقك من صفحة الموظفين');
    });

    boot();'''
out = out.replace('    boot();', HANDLERS, 1)


# --- تعديلات على تطبيق جيمي نفسه (مفردات الشيفتات والحالة المحايدة) ---
rep("""      morning: { label: 'صباحي 9-5', cls: 'bg-indigo-50 text-indigo-700 border-indigo-200' },
      evening: { label: 'مسائي 1-9', cls: 'bg-purple-50 text-purple-700 border-purple-200' },
      remote:  { label: 'أونلاين',   cls: 'bg-sky-50 text-sky-700 border-sky-200' },
      off:     { label: 'إجازة',     cls: 'bg-amber-50 text-amber-700 border-amber-200' },""",
"""      morning: { label: 'صباحي M',      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200' },
      minibar: { label: 'ميني بار M-B', cls: 'bg-indigo-100 text-indigo-800 border-indigo-200' },
      evening: { label: 'أفترنون A',    cls: 'bg-sky-50 text-sky-700 border-sky-200' },
      night:   { label: 'نايت N',       cls: 'bg-slate-800 text-white border-slate-700' },
      off:     { label: 'إجازة',        cls: 'bg-slate-100 text-slate-600 border-slate-200' },
      none:    { label: '—',            cls: 'bg-slate-50 text-slate-300 border-slate-100' },""",
 'shift types')

rep("""      leave:   { label: 'إجازة', badge: 'bg-sky-50 text-sky-700 border-sky-200',             dot: 'bg-sky-500' },""",
"""      leave:   { label: 'إجازة', badge: 'bg-sky-50 text-sky-700 border-sky-200',             dot: 'bg-sky-500' },
      none:    { label: 'لسه',   badge: 'bg-slate-100 text-slate-600 border-slate-200',       dot: 'bg-slate-400' },""",
 'status meta')

rep("""            <option value="leave">إجازة</option>
          </select>""",
"""            <option value="leave">إجازة</option>
            <option value="none">لسه ما سجّلش</option>
          </select>""", 'status filter')

rep("""          <span class="px-2 py-1 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-200">صباحي (9-5)</span>
          <span class="px-2 py-1 rounded-lg bg-purple-50 text-purple-700 border border-purple-200">مسائي (1-9)</span>
          <span class="px-2 py-1 rounded-lg bg-sky-50 text-sky-700 border border-sky-200">أونلاين</span>
          <span class="px-2 py-1 rounded-lg bg-amber-50 text-amber-700 border border-amber-200">إجازة</span>""",
"""          <span class="px-2 py-1 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-200">صباحي M</span>
          <span class="px-2 py-1 rounded-lg bg-teal-50 text-teal-700 border border-teal-200">ميني بار M-B</span>
          <span class="px-2 py-1 rounded-lg bg-purple-50 text-purple-700 border border-purple-200">أفترنون A</span>
          <span class="px-2 py-1 rounded-lg bg-slate-800 text-white border border-slate-700">نايت N</span>
          <span class="px-2 py-1 rounded-lg bg-amber-50 text-amber-700 border border-amber-200">إجازة</span>""",
 'schedule legend')

rep("          const shift = SHIFT_TYPES[shiftKey] || SHIFT_TYPES.off;",
    "          const shift = SHIFT_TYPES[shiftKey] || SHIFT_TYPES.none;", 'schedule fallback')


GATE_CSS = """  <style>
    /* شاشة الكود بتحجب التطبيق قبل الدخول — CSS محلي، مش معتمد على أي CDN */
    #authScreen { position: fixed; inset: 0; z-index: 100; display: flex; align-items: center; justify-content: center; background: #f1f5f9; padding: 16px; overflow: auto; }
    #authScreen.hidden { display: none; }
    body:not(.authed) > *:not(#authScreen) { display: none !important; }
    body {
"""
rep("  <style>\n    body {", GATE_CSS, 'gate css')


# ================= رصيد الإجازات =================
rep("""    function getEmp(id) {
      return state.employees.find(e => e.id === id);
    }""",
"""    function getEmp(id) {
      return state.employees.find(e => e.id === id);
    }

    // ====== رصيد الإجازات ======
    const LEAVE_ANNUAL = 'سنوية';
    const DEFAULT_ENTITLEMENT = 21;
    let currentBalanceEmp = null;
    let currentEditEmp = null;

    function entitlementOf(emp) {
      const v = Number(emp.ent);
      return Number.isFinite(v) && v >= 0 ? v : DEFAULT_ENTITLEMENT;
    }

    function carryOf(emp) {
      if (emp.carry === null || emp.carry === undefined || emp.carry === '') return null;
      const v = Number(emp.carry);
      return Number.isFinite(v) ? v : null;
    }

    function yearStartMs() { return Date.parse(new Date().getFullYear() + '-01-01T00:00:00Z'); }
    function yearEndMs() { return Date.parse(new Date().getFullYear() + '-12-31T00:00:00Z'); }

    function daysInYear(leave) {
      const from = Math.max(Date.parse(leave.from + 'T00:00:00Z'), yearStartMs());
      const to = Math.min(Date.parse(leave.to + 'T00:00:00Z'), yearEndMs());
      if (!Number.isFinite(from) || !Number.isFinite(to) || to < from) return 0;
      return Math.round((to - from) / 86400000) + 1;
    }

    function leaveSummary(empId) {
      const byType = {};
      let annualUsed = 0;
      state.leaves.forEach(function (l) {
        if (l.empId !== empId || l.status !== 'approved') return;
        const d = daysInYear(l);
        if (!d) return;
        byType[l.type] = (byType[l.type] || 0) + d;
        if (l.type === LEAVE_ANNUAL) annualUsed += d;
      });
      return { byType: byType, annualUsed: annualUsed };
    }

    // صاحب الحساب = الموظف اللي وظيفته مدير (سجل مينا)
    function isOwnerEmp(emp) {
      return !!emp && String(emp.role || '').indexOf('مدير') > -1;
    }

    // أيام العمل في السنة: كل يوم معلّم حاضر أو متأخر = يوم، والإجازة والراحة مش أيام عمل
    // العد بيبدأ 1 يناير 2027 زي رصيد الإجازات: أي يوم قبل كده بيتسجل بس مش بيتعد
    const WORK_COUNT_START = '2027-01-01';
    function workCountStarted() { return isoDate() >= WORK_COUNT_START; }
    function workDaysOf(emp) {
      if (!workCountStarted()) return 0; // قبل 1 يناير 2027 الرقم صفر، زي رصيد الإجازات
      const att = emp && emp.att ? emp.att : {};
      const y = String(Math.max(new Date().getFullYear(), Number(WORK_COUNT_START.slice(0, 4))));
      let n = 0;
      Object.keys(att).forEach(function (d) {
        if (d < WORK_COUNT_START) return;
        if (d.slice(0, 4) !== y) return;
        const st = att[d];
        if (st === 'present' || st === 'late') n += 1;
      });
      return n;
    }

    function balanceOf(emp) {
      const ent = entitlementOf(emp);
      const carry = carryOf(emp);
      const sum = leaveSummary(emp.id);
      const base = ent + (carry === null ? 0 : carry);
      return {
        ent: ent, carry: carry, base: base,
        annualUsed: sum.annualUsed, byType: sum.byType,
        remaining: base - sum.annualUsed,
        known: carry !== null
      };
    }

    function balanceCellHTML(emp, compact) {
      const b = balanceOf(emp);
      if (!b.known) {
        return '<span class="inline-flex flex-col leading-tight"><span class="font-extrabold text-slate-400">لسه</span>'
          + '<span class="text-[10px] font-bold text-amber-600">الرصيد الافتتاحي مش متحدد</span></span>';
      }
      const cls = b.remaining > 0 ? 'text-emerald-700' : (b.remaining === 0 ? 'text-amber-600' : 'text-rose-600');
      const txt = '<span class="font-extrabold ' + cls + '">' + b.remaining + '</span>'
        + '<span class="text-[10px] text-slate-400 font-bold"> من ' + b.base + '</span>';
      return compact ? txt : '<span class="inline-flex flex-col leading-tight">' + txt + '</span>';
    }

    function balanceDetailText(emp) {
      const b = balanceOf(emp);
      const parts = ['سنوية مستخدمة ' + b.annualUsed + ' من ' + b.base];
      ['عارضة', 'مرضية', 'بدون أجر'].forEach(function (t) {
        if (b.byType[t]) parts.push(t + ' ' + b.byType[t]);
      });
      if (b.carry !== null && b.carry !== 0) parts.push('مرحّل ' + b.carry);
      return parts.join(' · ');
    }""", 'balance helpers')

rep("""                <th class="px-4 py-3 hidden md:table-cell">وقت الحضور</th>
                <th class="px-4 py-3">تحديث الحالة</th>""",
"""                <th class="px-4 py-3 hidden md:table-cell">وقت الحضور</th>
                <th class="px-4 py-3 hidden sm:table-cell">رصيد الإجازة السنوية</th>
                <th class="px-4 py-3">تحديث الحالة</th>""", 'att thead')

rep("""  <!-- Modal: Edit Shift -->""",
"""  <!-- Modal: Leave Balance -->
  <div id="balanceModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-5 shadow-xl fade-in">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-base font-extrabold text-slate-900">رصيد الإجازات — <span id="balEmpName"></span></h3>
        <button type="button" data-close-modal="balanceModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4"><path d="M18 6 6 18"></path><path d="m6 6 12 12"></path></svg>
        </button>
      </div>
      <div class="space-y-3">
        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">استحقاق السنة (بالأيام)</label>
          <input id="balEnt" type="number" min="0" max="365" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">رصيد مرحّل من السنة اللي فاتت</label>
          <input id="balCarry" type="number" min="0" max="365" placeholder="سيبه فاضي لو لسه مش متحدد" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
          <p class="text-[11px] text-slate-500 mt-1">لو سبته فاضي هيظهر «لسه» بدل رقم، لحد ما تحدده.</p>
        </div>
        <div class="flex items-center justify-end gap-2 pt-1">
          <button type="button" data-close-modal="balanceModal" class="px-4 py-2 rounded-xl border border-slate-200 text-xs font-bold text-slate-600 hover:bg-slate-50">إلغاء</button>
          <button type="button" id="balSaveBtn" class="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold shadow-sm">حفظ</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Modal: Edit Shift -->""", 'balance modal')

rep("""        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">رقم الموبايل</label>
          <input id="empPhone" type="text" placeholder="010xxxxxxxx" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
        </div>""",
"""        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">رقم الموبايل</label>
          <input id="empPhone" type="text" placeholder="010xxxxxxxx" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">استحقاق الإجازة (يوم)</label>
            <input id="empEnt" type="number" min="0" max="365" value="21" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">رصيد مرحّل</label>
            <input id="empCarry" type="number" min="0" max="365" placeholder="مش متحدد" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
          </div>
        </div>""", 'emp form balance fields')


# ---- balance: helpers extra ----
rep("""      return parts.join(' · ');
    }""",
"""      return parts.join(' · ');
    }

    function leaveDaysLine(leave) {
      const d = daysInYear(leave);
      if (!d) return '';
      const emp = getEmp(leave.empId);
      let txt = d + ' يوم';
      if (leave.type === LEAVE_ANNUAL && emp) {
        const b = balanceOf(emp);
        if (!b.known) {
          txt += ' · الرصيد الافتتاحي مش متحدد';
        } else if (leave.status === 'approved') {
          txt += ' · المتبقي بعد الخصم: ' + b.remaining + ' من ' + b.base;
        } else if (leave.status === 'pending') {
          txt += ' · لو اتوافق: ' + (b.remaining - d) + ' متبقي من ' + b.base;
        } else {
          txt += ' · الرصيد الحالي: ' + b.remaining + ' من ' + b.base;
        }
      } else if (leave.type !== LEAVE_ANNUAL) {
        txt += ' (' + leave.type + '، مش من الرصيد السنوي)';
      }
      return '<div class="text-[11px] font-bold text-slate-600 bg-indigo-50/60 border border-indigo-100 rounded-xl px-3 py-1.5 mb-1.5">' + txt + '</div>';
    }""", 'leave days line')

# ---- attendance row cell + colspan ----
rep("""            <td class="px-4 py-3 hidden md:table-cell font-bold text-slate-600">${emp.checkIn || '—'}</td>""",
"""            <td class="px-4 py-3 hidden md:table-cell font-bold text-slate-600">${emp.checkIn || '—'}</td>
            <td class="px-4 py-3 hidden sm:table-cell">${balanceCellHTML(emp, true)}</td>""", 'att row cell')

rep("""tbody.innerHTML = '<tr><td colspan="5" class="text-center py-8 text-xs text-slate-400">لا توجد نتائج مطابقة للبحث</td></tr>';""",
"""tbody.innerHTML = '<tr><td colspan="6" class="text-center py-8 text-xs text-slate-400">لا توجد نتائج مطابقة للبحث</td></tr>';""", 'att colspan')

# ---- employee card: balance tile + detail + edit button ----
rep("""              <div class="bg-slate-50 rounded-xl p-2">
                <div class="text-[10px] text-slate-400 font-bold">نسبة الالتزام</div>
                <div class="font-extrabold text-indigo-700">${emp.rate}%</div>
              </div>
            </div>""",
"""              <div class="bg-slate-50 rounded-xl p-2">
                <div class="text-[10px] text-slate-400 font-bold">رصيد الإجازة السنوية</div>
                <div class="text-sm">${balanceCellHTML(emp)}</div>
              </div>
              ${(isManager && isOwnerEmp(emp)) ? `<div class="bg-emerald-50/70 border border-emerald-100 rounded-xl p-2 col-span-2 flex items-center justify-between">
                <div class="text-[10px] text-emerald-800 font-bold">أيام العمل في السنة<span class="block text-[9px] font-bold text-emerald-600">${workCountStarted() ? 'من 1 يناير 2027' : 'العد بيبدأ 1 يناير 2027'}</span></div>
                <div class="font-extrabold text-emerald-700 text-sm">${workDaysOf(emp)} يوم</div>
              </div>` : ''}
            </div>
            <div class="text-[11px] text-slate-500 mb-2">${balanceDetailText(emp)}</div>""", 'emp card tile')

rep("""              ${isManager ? `<button type="button" data-delete-emp="${emp.id}" class="text-rose-500 hover:text-rose-700 font-bold text-[11px]">حذف</button>` : ''}""",
"""              ${isManager ? `<span class="flex items-center gap-3"><button type="button" data-edit-balance="${emp.id}" class="text-indigo-600 hover:text-indigo-800 font-bold text-[11px]">تعديل الرصيد</button><button type="button" data-delete-emp="${emp.id}" class="text-rose-500 hover:text-rose-700 font-bold text-[11px]">حذف</button></span>` : ''}""", 'emp card buttons')

# ---- leave card: days line ----
rep("""              <span>${leave.to}</span>
            </div>""",
"""              <span>${leave.to}</span>
            </div>
            ${leaveDaysLine(leave)}""", 'leave card days')

# ---- approve warning ----
rep("""        const leave = state.leaves.find(l => l.id === leaveAction.dataset.leaveId);
        if (leave) {
          leave.status = leaveAction.dataset.leaveAction;""",
"""        const leave = state.leaves.find(l => l.id === leaveAction.dataset.leaveId);
        if (leave) {
          if (leaveAction.dataset.leaveAction === 'approved' && leave.type === LEAVE_ANNUAL) {
            const empBal = getEmp(leave.empId);
            if (empBal) {
              const b = balanceOf(empBal);
              const d = daysInYear(leave);
              if (b.known && d > b.remaining) {
                const go = confirm('الطلب ' + d + ' يوم، والمتبقي لـ' + empBal.name + ' ' + b.remaining + ' يوم بس.\\nتحب توافق برضه؟');
                if (!go) return;
              }
            }
          }
          leave.status = leaveAction.dataset.leaveAction;""", 'approve warning')

# ---- new employee: entitlement, carry, id prefix ----
rep("""      state.employees.push({
        id: 'e' + Date.now(),
        name, role, dept, phone,
        status: 'present',
        checkIn: getNowTime(),
        rate: 100,
        schedule: ['off', 'morning', 'morning', 'morning', 'morning', 'morning', 'off']
      });""",
"""      const entRaw = Number(document.getElementById('empEnt').value);
      const carryRaw = document.getElementById('empCarry').value.trim();
      state.employees.push({
        id: 'm' + Date.now(),
        name, role, dept, phone,
        status: 'present',
        checkIn: getNowTime(),
        rate: 100,
        ent: Number.isFinite(entRaw) && entRaw >= 0 ? entRaw : DEFAULT_ENTITLEMENT,
        carry: carryRaw === '' ? null : Math.max(0, Number(carryRaw) || 0),
        schedule: ['none', 'none', 'none', 'none', 'none', 'none', 'none']
      });""", 'new employee fields')

# ---- CSV ----
rep("""      const headers = ['الاسم', 'الوظيفة', 'القسم', 'الحالة اليوم', 'وقت الحضور', 'نسبة الالتزام', 'الموبايل'];""",
"""      const headers = ['الاسم', 'الوظيفة', 'القسم', 'الحالة اليوم', 'وقت الحضور', 'رصيد الإجازة السنوية', 'سنوية مستخدمة', 'الموبايل'];""", 'csv headers')

rep("""        lines.push([e.name, e.role, e.dept, label, e.checkIn || '', `${e.rate}%`, e.phone || ''].map(v => `"${String(v).replace(/"/g, '""')}"`).join(','));""",
"""        const bal = balanceOf(e);
        lines.push([e.name, e.role, e.dept, label, e.checkIn || '', bal.known ? String(bal.remaining) : 'غير محدد', String(bal.annualUsed), e.phone || ''].map(v => `"${String(v).replace(/"/g, '""')}"`).join(','));""", 'csv rows')

# ---- click handler for edit balance ----
rep("""      const delEmp = e.target.closest('[data-delete-emp]');""",
"""      const codeBtn = e.target.closest('[data-emp-code]');
      if (codeBtn && state.role === 'manager') {
        openEmpCode(codeBtn.dataset.empCode);
        return;
      }

      const editBal = e.target.closest('[data-edit-balance]');
      if (editBal && state.role === 'manager') {
        openBalanceModal(editBal.dataset.editBalance);
        return;
      }

      const delEmp = e.target.closest('[data-delete-emp]');""", 'edit balance click')


# ---- openBalanceModal function ----
rep("""    function populateLeaveEmpSelect() {""",
"""    function openBalanceModal(empId) {
      const emp = getEmp(empId);
      if (!emp) return;
      currentBalanceEmp = empId;
      document.getElementById('balEmpName').textContent = emp.name;
      document.getElementById('balEnt').value = entitlementOf(emp);
      const c = carryOf(emp);
      document.getElementById('balCarry').value = c === null ? '' : c;
      openModal('balanceModal');
    }

    function populateLeaveEmpSelect() {""", 'openBalanceModal')


# ---- logout / change code ----
rep("""        <button id="exportCsvBtn" type="button" title="تصدير الحضور CSV\"""",
"""        <button id="logoutBtn" type="button" title="تغيير الكود / خروج" class="inline-flex items-center gap-1.5 px-2.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-bold text-slate-500 transition">
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" x2="9" y1="12" y2="12"></line></svg>
          <span class="hidden sm:inline">تغيير الكود</span>
        </button>
        <button id="exportCsvBtn" type="button" title="تصدير الحضور CSV\"""", 'logout button')


# ---- mobile layout: header wrap + tabs wrap ----
rep("""    <div class="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">""",
"""    <div class="max-w-7xl mx-auto px-3 sm:px-6 min-h-16 py-2 flex flex-wrap items-center justify-between gap-2">""",
 'header row wrap')

rep("""    <div class="max-w-7xl mx-auto px-4 sm:px-6 pb-2.5 overflow-x-auto">
      <nav class="flex items-center gap-1.5 min-w-max" aria-label="الأقسام">""",
"""    <div class="max-w-7xl mx-auto px-3 sm:px-6 pb-2.5">
      <nav class="flex flex-wrap items-center gap-1.5" aria-label="الأقسام">""",
 'tabs wrap')


rep('class="tab-btn active px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1.5"',
    'class="tab-btn active px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1"',
    'tab active padding')
out = out.replace('class="tab-btn px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1.5"',
                  'class="tab-btn px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1"')

# ---- employee edit: button, modal, handlers ----
rep("""              ${isManager ? `<span class="flex items-center gap-3"><button type="button" data-edit-balance="${emp.id}" class="text-indigo-600 hover:text-indigo-800 font-bold text-[11px]">تعديل الرصيد</button><button type="button" data-delete-emp="${emp.id}" class="text-rose-500 hover:text-rose-700 font-bold text-[11px]">حذف</button></span>` : ''}""",
"""              ${isManager ? `<span class="flex items-center gap-2.5 shrink-0"><button type="button" data-edit-emp="${emp.id}" class="text-slate-700 hover:text-slate-900 font-bold text-[11px]">تعديل</button><button type="button" data-edit-balance="${emp.id}" class="text-indigo-600 hover:text-indigo-800 font-bold text-[11px]">تعديل الرصيد</button><button type="button" data-delete-emp="${emp.id}" class="text-rose-500 hover:text-rose-700 font-bold text-[11px]">حذف</button></span>` : ''}""",
 'emp card edit button')

rep("""  <!-- Modal: Leave Balance -->""",
"""  <!-- Modal: Edit Employee -->
  <div id="empEditModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
    <div class="bg-white rounded-2xl max-w-md w-full p-5 shadow-xl fade-in">
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-base font-extrabold text-slate-900">تعديل بيانات الموظف</h3>
        <button type="button" data-close-modal="empEditModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4"><path d="M18 6 6 18"></path><path d="m6 6 12 12"></path></svg>
        </button>
      </div>
      <div class="space-y-3">
        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">الاسم بالكامل</label>
          <input id="editName" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">المسمى الوظيفي</label>
            <input id="editRole" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">القسم / الشيفت</label>
            <input id="editDept" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
          </div>
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">رقم الموبايل</label>
          <input id="editPhone" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">استحقاق الإجازة (يوم)</label>
            <input id="editEnt" type="number" min="0" max="365" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-700 mb-1">رصيد مرحّل</label>
            <input id="editCarry" type="number" min="0" max="365" placeholder="مش متحدد" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">
          </div>
        </div>
        <div class="flex items-center justify-end gap-2 pt-1">
          <button type="button" data-close-modal="empEditModal" class="px-4 py-2 rounded-xl border border-slate-200 text-xs font-bold text-slate-600 hover:bg-slate-50">إلغاء</button>
          <button type="button" id="editSaveBtn" class="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold shadow-sm">حفظ التعديل</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Modal: Leave Balance -->""", 'emp edit modal')

rep("""    function openBalanceModal(empId) {""",
"""    function openEmpEdit(empId) {
      const emp = getEmp(empId);
      if (!emp) return;
      currentEditEmp = empId;
      document.getElementById('editName').value = emp.name || '';
      document.getElementById('editRole').value = emp.role || '';
      document.getElementById('editDept').value = emp.dept || '';
      document.getElementById('editPhone').value = emp.phone || '';
      document.getElementById('editEnt').value = entitlementOf(emp);
      const c = carryOf(emp);
      document.getElementById('editCarry').value = c === null ? '' : c;
      openModal('empEditModal');
    }

    function openBalanceModal(empId) {""", 'openEmpEdit')

rep("""      const editBal = e.target.closest('[data-edit-balance]');""",
"""      const editEmp = e.target.closest('[data-edit-emp]');
      if (editEmp && state.role === 'manager') {
        openEmpEdit(editEmp.dataset.editEmp);
        return;
      }

      const editBal = e.target.closest('[data-edit-balance]');""", 'edit emp click')


# ================= راحة أسبوعية (D/O) =================
rep("""      none:    { label: 'لسه',   badge: 'bg-slate-100 text-slate-600 border-slate-200',       dot: 'bg-slate-400' },""",
"""      none:    { label: 'لسه',   badge: 'bg-slate-100 text-slate-600 border-slate-200',       dot: 'bg-slate-400' },
      off:     { label: 'راحة',  badge: 'bg-zinc-100 text-zinc-700 border-zinc-300',          dot: 'bg-zinc-500' },""",
 'status off meta')

rep("""    function getEmp(id) {""",
"""    function todayIdx() { return (new Date().getDay() + 1) % 7; }

    function scheduledToday(emp) {
      return (emp.schedule && emp.schedule[todayIdx()]) || 'none';
    }

    // الحالة المعروضة: لو محدش سجّل حاجة والنهارده راحته حسب الجدول تبقى راحة، مش غياب
    function displayStatus(emp) {
      if ((!emp.status || emp.status === 'none') && scheduledToday(emp) === 'off') return 'off';
      return emp.status || 'none';
    }

    function getEmp(id) {""", 'displayStatus helpers')

rep("""            <option value="none">لسه ما سجّلش</option>""",
"""            <option value="none">لسه ما سجّلش</option>
            <option value="off">راحة</option>""", 'status filter off')

# KPI counts by displayStatus
rep("""      const present = state.employees.filter(e => e.status === 'present').length;
      const late = state.employees.filter(e => e.status === 'late').length;
      const absent = state.employees.filter(e => e.status === 'absent').length;
      const leave = state.employees.filter(e => e.status === 'leave').length;""",
"""      const present = state.employees.filter(e => displayStatus(e) === 'present').length;
      const late = state.employees.filter(e => displayStatus(e) === 'late').length;
      const absent = state.employees.filter(e => displayStatus(e) === 'absent').length;
      const leave = state.employees.filter(e => displayStatus(e) === 'leave').length;""",
 'kpi displayStatus')

# overview list + employees cards + attendance meta
rep("""        const meta = STATUS_META[emp.status] || STATUS_META.absent;
        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        return `
          <div class="flex items-center justify-between gap-2 p-2 rounded-xl hover:bg-slate-50 transition">""",
"""        const meta = STATUS_META[displayStatus(emp)] || STATUS_META.absent;
        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        return `
          <div class="flex items-center justify-between gap-2 p-2 rounded-xl hover:bg-slate-50 transition">""",
 'overview meta')

rep("""        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        const meta = STATUS_META[emp.status] || STATUS_META.absent;
        return `
          <div class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm hover:shadow-md transition">""",
"""        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        const meta = STATUS_META[displayStatus(emp)] || STATUS_META.absent;
        return `
          <div class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm hover:shadow-md transition">""",
 'employees meta')

# attendance table: filter + meta + controls
rep("""        if (st !== 'all' && emp.status !== st) return false;""",
"""        if (st !== 'all' && displayStatus(emp) !== st) return false;""", 'att filter')

rep("""        const meta = STATUS_META[emp.status] || STATUS_META.absent;
        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        const controls = isManager""",
"""        const meta = STATUS_META[displayStatus(emp)] || STATUS_META.absent;
        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        const controls = isManager""", 'att meta')

rep("""              ${['present', 'late', 'absent', 'leave'].map(k => `
                <button type="button" data-emp-id="${emp.id}" data-set-status="${k}"
                  class="px-2 py-1 rounded-lg text-[11px] font-bold border transition ${emp.status === k ? STATUS_META[k].badge + ' ring-1 ring-current' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-50'}">""",
"""              ${['present', 'late', 'absent', 'leave', 'off'].map(k => `
                <button type="button" data-emp-id="${emp.id}" data-set-status="${k}"
                  class="px-2 py-1 rounded-lg text-[11px] font-bold border transition ${displayStatus(emp) === k ? STATUS_META[k].badge + ' ring-1 ring-current' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-50'}">""",
 'att controls')

# mark all present: skip leave and off
rep("""      state.employees.forEach(e => {
        if (e.status !== 'leave') {
          e.status = 'present';
          e.checkIn = now;
        }
      });""",
"""      state.employees.forEach(e => {
        const cur = displayStatus(e);
        if (cur !== 'leave' && cur !== 'off') {
          e.status = 'present';
          e.checkIn = now;
        }
      });""", 'mark all present')

# CSV label
rep("""        const label = (STATUS_META[e.status] || {}).label || e.status;""",
"""        const label = (STATUS_META[displayStatus(e)] || {}).label || displayStatus(e);""", 'csv label')


rep("""    function daysInYear(leave) {
      const from = Math.max(Date.parse(leave.from + 'T00:00:00Z'), yearStartMs());
      const to = Math.min(Date.parse(leave.to + 'T00:00:00Z'), yearEndMs());
      if (!Number.isFinite(from) || !Number.isFinite(to) || to < from) return 0;
      return Math.round((to - from) / 86400000) + 1;
    }""",
"""    function daysInYear(leave, emp) {
      const from = Math.max(Date.parse(leave.from + 'T00:00:00Z'), yearStartMs());
      const to = Math.min(Date.parse(leave.to + 'T00:00:00Z'), yearEndMs());
      if (!Number.isFinite(from) || !Number.isFinite(to) || to < from) return 0;
      let count = 0;
      for (let ms = from; ms <= to; ms += 86400000) {
        const idx = (new Date(ms).getUTCDay() + 1) % 7;
        const sched = emp && emp.schedule ? emp.schedule[idx] : null;
        if (sched === 'off') continue; // يوم الراحة الأسبوعية مش إجازة
        count++;
      }
      return count;
    }""", 'daysInYear excl off')

rep("""        if (l.empId !== empId || l.status !== 'approved') return;
        const d = daysInYear(l);""",
"""        if (l.empId !== empId || l.status !== 'approved') return;
        const d = daysInYear(l, getEmp(empId));""", 'leaveSummary emp')

rep("""    function leaveDaysLine(leave) {
      const d = daysInYear(leave);
      if (!d) return '';
      const emp = getEmp(leave.empId);""",
"""    function leaveDaysLine(leave) {
      const emp = getEmp(leave.empId);
      const d = daysInYear(leave, emp);
      if (!d) return '';""", 'leaveDaysLine emp')

rep("""              const d = daysInYear(leave);""",
"""              const d = daysInYear(leave, empBal);""", 'approve warning emp')


# ================= الحضور والانصراف هو مصدر الحقيقة لحالة اليوم =================
# الجدول الأسبوعي خطة بس: مابيغيّرش حالة اليوم ومابيخصمش من الرصيد.

rep("""      off:     { label: 'إجازة',        cls: 'bg-slate-100 text-slate-600 border-slate-200' },""",
"""      off:     { label: 'راحة OFF',     cls: 'bg-slate-100 text-slate-600 border-slate-200' },
      vacation:{ label: 'إجازة V',      cls: 'bg-rose-50 text-rose-700 border-rose-200' },
      butler:  { label: 'باتلر B',      cls: 'bg-indigo-100 text-indigo-800 border-indigo-200' },""",
 'shift vacation type')

rep("""          <span class="px-2 py-1 rounded-lg bg-amber-50 text-amber-700 border border-amber-200">إجازة</span>""",
"""          <span class="px-2 py-1 rounded-lg bg-amber-50 text-amber-700 border border-amber-200">راحة OFF</span>
          <span class="px-2 py-1 rounded-lg bg-blue-50 text-blue-700 border border-blue-200">إجازة سنوية V</span>""",
 'legend vacation')

# ---- الحالة اليوم: من الحضور بس ----
rep("""    function displayStatus(emp) {
      if ((!emp.status || emp.status === 'none') && scheduledToday(emp) === 'off') return 'off';
      return emp.status || 'none';
    }""",
"""    function isoDate(d) {
      d = d || new Date();
      return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    }

    // سجل الحضور: يوم -> حالة. ده المصدر الوحيد لحالة اليوم وللرصيد.
    function attOf(emp) {
      if (!emp.att || typeof emp.att !== 'object') emp.att = {};
      return emp.att;
    }

    function setAtt(emp, status) {
      const t = isoDate();
      attOf(emp)[t] = status;
      emp.status = status;
      emp.statusDate = t;
    }

    // الجدول الأسبوعي مش داخل في الحساب خالص
    function displayStatus(emp) {
      const att = emp.att || {};
      const t = isoDate();
      if (att[t]) return att[t];
      if (emp.status && emp.status !== 'none' && (!emp.statusDate || emp.statusDate === t)) return emp.status;
      return 'none';
    }

    // أيام الإجازة السنوية المستخدمة: طلبات مقبولة + أيام معلّمة «إجازة» في الحضور، من غير تكرار
    function annualDatesUsed(emp) {
      const set = new Set();
      const yearStr = String(new Date().getFullYear());
      state.leaves.forEach(function (l) {
        if (l.empId !== emp.id || l.status !== 'approved' || l.type !== LEAVE_ANNUAL) return;
        const from = Math.max(Date.parse(l.from + 'T00:00:00Z'), yearStartMs());
        const to = Math.min(Date.parse(l.to + 'T00:00:00Z'), yearEndMs());
        if (!Number.isFinite(from) || !Number.isFinite(to) || to < from) return;
        for (let ms = from; ms <= to; ms += 86400000) {
          const idx = (new Date(ms).getUTCDay() + 1) % 7;
          const sched = emp.schedule ? emp.schedule[idx] : null;
          if (sched === 'off') continue;
          set.add(new Date(ms).toISOString().slice(0, 10));
        }
      });
      const att = emp.att || {};
      Object.keys(att).forEach(function (date) {
        if (att[date] === 'leave' && date.slice(0, 4) === yearStr) set.add(date);
      });
      return set;
    }""", 'attendance status + annual dates')

# ---- حفظ الحالة على اليوم ----
rep("""        const emp = getEmp(statusBtn.dataset.empId);
        if (emp) {
          emp.status = statusBtn.dataset.setStatus;
          emp.checkIn = (emp.status === 'present' || emp.status === 'late') ? getNowTime() : '—';
          saveState();
          renderAll();
          showToast(`تم تحديث حالة ${emp.name} إلى ${STATUS_META[emp.status].label}`);
        }""",
"""        const emp = getEmp(statusBtn.dataset.empId);
        if (emp) {
          const st = statusBtn.dataset.setStatus;
          setAtt(emp, st);
          attSrcOf(emp)[isoDate()] = 'manual';
          emp.checkIn = (st === 'present' || st === 'late') ? getNowTime() : '—';
          saveState();
          renderAll();
          let msg = `تم تحديث حالة ${emp.name} إلى ${STATUS_META[st].label}`;
          if (st === 'leave') {
            const b = balanceOf(emp);
            if (b.known && b.remaining < 0) msg += ' — تحذير: الرصيد خلص';
          }
          showToast(msg);
        }""", 'set status on day')

rep("""              const todayISO = new Date().toISOString().slice(0, 10);
              if (leave.from <= todayISO && leave.to >= todayISO) {
                emp.status = 'leave';
                emp.checkIn = '—';
              }""",
"""              const todayISO = isoDate();
              if (leave.from <= todayISO && leave.to >= todayISO) {
                setAtt(emp, 'leave');
                emp.checkIn = '—';
              }""", 'approve marks today leave')

rep("""      state.employees.forEach(e => {
        const cur = displayStatus(e);
        if (cur !== 'leave' && cur !== 'off') {
          e.status = 'present';
          e.checkIn = now;
        }
      });""",
"""      state.employees.forEach(e => {
        const cur = displayStatus(e);
        if (cur !== 'leave' && cur !== 'off') {
          setAtt(e, 'present');
          e.checkIn = now;
        }
      });""", 'mark all present via att')

# ---- سطر توضيحي أعلى شاشة الحضور ----
rep("""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">""",
"""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">
      <div class="bg-indigo-50/70 border border-indigo-100 rounded-2xl px-4 py-3 text-[11px] sm:text-xs text-indigo-900 leading-relaxed">
        <span class="font-extrabold">حالة اليوم بتتحدد من هنا بس</span>
        <span class="text-indigo-500 font-bold">·</span>
        <span id="attTodayLabel" class="font-extrabold"></span>
        <div class="mt-1">
          دوس على حالة كل موظف في عمود «تحديث الحالة»:
          <span class="font-extrabold">إجازة</span> ·
          <span class="font-extrabold">راحة</span> يوم الراحة الأسبوعية، مش غياب ·
          <span class="font-extrabold">غايب</span> منفصل عن الاتنين.
          الجدول الأسبوعي خطة بس ومش بيأثر على الرصيد.
        </div>
      </div>""", 'attendance hint')

rep("""      document.getElementById('todayDateLabel').textContent = new Date().toLocaleDateString('ar-EG', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });""",
"""      document.getElementById('todayDateLabel').textContent = new Date().toLocaleDateString('ar-EG', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
      const attLbl = document.getElementById('attTodayLabel');
      if (attLbl) attLbl.textContent = new Date().toLocaleDateString('ar-EG', { weekday: 'long', day: 'numeric', month: 'long' });""", 'att today label')


rep("""      const sum = leaveSummary(emp.id);
      const base = ent + (carry === null ? 0 : carry);
      return {
        ent: ent, carry: carry, base: base,
        annualUsed: sum.annualUsed, byType: sum.byType,""",
"""      const sum = leaveSummary(emp.id);
      const annualUsed = annualDatesUsed(emp).size;
      const base = ent + (carry === null ? 0 : carry);
      return {
        ent: ent, carry: carry, base: base,
        annualUsed: annualUsed, byType: sum.byType,""", 'balanceOf annual from dates')

rep("""        remaining: base - sum.annualUsed,""",
"""        remaining: base - annualUsed,""", 'balanceOf remaining')


rep("""          emp.schedule[currentShiftEdit.dayIdx] = pickShift.dataset.pickShift;
          saveState();
          renderSchedule();""",
"""          emp.schedule[currentShiftEdit.dayIdx] = pickShift.dataset.pickShift;
          saveState();
          renderAll();""", 'shift edit rerender all')
# ================= العد والخصم بيبدأ 1 يناير 2027 =================
# لحد 31 ديسمبر 2026 ده حضور بس: أي علّامة إجازة بتتسجل ومش بتنقص حاجة.

rep("""    function yearStartMs() { return Date.parse(new Date().getFullYear() + '-01-01T00:00:00Z'); }""",
"""    const LEAVE_COUNT_START = '2027-01-01';
    function leavesCounted() { return isoDate() >= LEAVE_COUNT_START; }
    function yearStartMs() { return Math.max(Date.parse(new Date().getFullYear() + '-01-01T00:00:00Z'), Date.parse(LEAVE_COUNT_START + 'T00:00:00Z')); }""",
 'yearStart floored at 2027')

rep("""    function carryOf(emp) {
      if (emp.carry === null || emp.carry === undefined || emp.carry === '') return null;
      const v = Number(emp.carry);
      return Number.isFinite(v) ? v : null;
    }""",
"""    // المرحّل بيبدأ صفر ويتحدد بعدين من غير ما يلخبط أي يوم متسجل
    function carryOf(emp) {
      if (emp.carry === null || emp.carry === undefined || emp.carry === '') return 0;
      const v = Number(emp.carry);
      return Number.isFinite(v) ? v : 0;
    }""", 'carry defaults to zero')

rep("""      const base = ent + (carry === null ? 0 : carry);
      return {
        ent: ent, carry: carry, base: base,
        annualUsed: annualUsed, byType: sum.byType,
        remaining: base - annualUsed,
        known: carry !== null
      };""",
"""      const base = ent + carry;
      return {
        ent: ent, carry: carry, base: base,
        annualUsed: annualUsed, byType: sum.byType,
        remaining: base - annualUsed,
        known: true,
        started: leavesCounted()
      };""", 'balanceOf started flag')

rep("""    function balanceCellHTML(emp, compact) {
      const b = balanceOf(emp);
      if (!b.known) {""",
"""    function balanceCellHTML(emp, compact) {
      const b = balanceOf(emp);
      if (!b.started) {
        return '<span class="inline-flex flex-col leading-tight">'
          + '<span class="font-extrabold text-indigo-700">يبدأ 1 يناير</span>'
          + '<span class="text-[10px] font-bold text-slate-500">' + b.base + ' يوم · مفيش خصم قبل كده</span></span>';
      }
      if (!b.known) {""", 'balance cell before start')

rep("""    function balanceDetailText(emp) {
      const b = balanceOf(emp);
      const parts = ['سنوية مستخدمة ' + b.annualUsed + ' من ' + b.base];""",
"""    function balanceDetailText(emp) {
      const b = balanceOf(emp);
      if (!b.started) {
        return 'الخصم بيبدأ 1 يناير 2027 · ' + b.ent + ' يوم'
          + (b.carry ? ' + مرحّل ' + b.carry : ' + مرحّل 0');
      }
      const parts = ['سنوية مستخدمة ' + b.annualUsed + ' من ' + b.base];""", 'balance detail before start')

rep("""    function leaveDaysLine(leave) {
      const emp = getEmp(leave.empId);
      const d = daysInYear(leave, emp);
      if (!d) return '';""",
"""    function leaveDaysLine(leave) {
      const emp = getEmp(leave.empId);
      if (!leavesCounted()) return 'مفيش خصم قبل 1 يناير 2027';
      const d = daysInYear(leave, emp);
      if (!d) return '';""", 'leave days line before start')

rep("""              if (b.known && d > b.remaining) {""",
"""              if (b.started && b.known && d > b.remaining) {""", 'no over-balance warning before start')

rep("""          let msg = `تم تحديث حالة ${emp.name} إلى ${STATUS_META[st].label}`;
          if (st === 'leave') {
            const b = balanceOf(emp);
            if (b.known && b.remaining < 0) msg += ' — تحذير: الرصيد خلص';
          }""",
"""          let msg = `تم تحديث حالة ${emp.name} إلى ${STATUS_META[st].label}`;
          if (st === 'leave') {
            if (!leavesCounted()) {
              msg += ' — مفيش خصم قبل 1 يناير 2027';
            } else {
              const b = balanceOf(emp);
              if (b.known && b.remaining < 0) msg += ' — تحذير: الرصيد خلص';
            }
          }""", 'leave toast before start')

rep("""      const att = emp.att || {};
      Object.keys(att).forEach(function (date) {
        if (att[date] === 'leave' && date.slice(0, 4) === yearStr) set.add(date);
      });""",
"""      const att = emp.att || {};
      Object.keys(att).forEach(function (date) {
        if (att[date] === 'leave' && date >= LEAVE_COUNT_START && date.slice(0, 4) === yearStr) set.add(date);
      });""", 'att leave dates only from 2027')

rep("""          الجدول الأسبوعي خطة بس ومش بيأثر على الرصيد.
        </div>""",
"""          الجدول الأسبوعي خطة بس ومش بيأثر على الرصيد.
        </div>
        <div id="leaveStartNote" class="mt-1.5 font-extrabold"></div>""", 'leave start note slot')

rep("""      const attLbl = document.getElementById('attTodayLabel');
      if (attLbl) attLbl.textContent = new Date().toLocaleDateString('ar-EG', { weekday: 'long', day: 'numeric', month: 'long' });""",
"""      const attLbl = document.getElementById('attTodayLabel');
      if (attLbl) attLbl.textContent = new Date().toLocaleDateString('ar-EG', { weekday: 'long', day: 'numeric', month: 'long' });
      const startNote = document.getElementById('leaveStartNote');
      if (startNote) {
        if (leavesCounted()) {
          startNote.className = 'mt-1.5 font-extrabold text-emerald-700';
          startNote.textContent = 'من 1 يناير 2027: كل يوم إجازة بينقص يوم من الرصيد.';
        } else {
          startNote.className = 'mt-1.5 font-extrabold text-rose-700';
          startNote.textContent = 'قبل 1 يناير 2027 مفيش خصم إجازات خالص: علّامة «إجازة» بتتسجل بس ومش بتنقص من الرصيد. العد والخصم يبدأ 1 يناير 2027.';
        }
      }""", 'leave start note text')

# ================= ترتيب الموظفين يدويًا (أسهم فوق/تحت) =================
# الترتيب بيتحفظ في الحقل ord لكل موظف، فبيوصل لكل الأجهزة وبيفضل بعد الريلود.

rep("""    function renderEmployees() {""",
"""    // ترتيب الموظفين: ord لكل واحد، والأقدم/الافتراضي هو ترتيب القائمة الحالي
    function applyOrder() {
      let maxOrd = -1;
      state.employees.forEach(function (e) {
        if (typeof e.ord === 'number' && Number.isFinite(e.ord)) maxOrd = Math.max(maxOrd, e.ord);
      });
      state.employees.forEach(function (e) {
        if (typeof e.ord !== 'number' || !Number.isFinite(e.ord)) { maxOrd += 1; e.ord = maxOrd; }
      });
      state.employees.sort(function (a, b) { return a.ord - b.ord; });
    }

    function moveEmp(empId, dir) {
      const list = state.employees;
      const i = list.findIndex(function (e) { return e.id === empId; });
      const j = i + dir;
      if (i < 0 || j < 0 || j >= list.length) return;
      list.forEach(function (e, k) {
        if (typeof e.ord !== 'number' || !Number.isFinite(e.ord)) e.ord = k;
      });
      const t = list[i].ord;
      list[i].ord = list[j].ord;
      list[j].ord = t;
      const moved = list[i];
      applyOrder();
      // نبعت ترتيب الكل: اللي ملهوش ord على السيرفر كان هاياخد رقم جديد بعد الريلود ويلخبط الترتيب
      serverSnapshot.employees = [];
      saveState();
      renderAll();
      showToast('تم نقل ' + moved.name + (dir < 0 ? ' لأعلى' : ' لأسفل'));
    }

    function renderEmployees() {""", 'order helpers')

rep("""      const data = res.data || {};
      state = buildState(data);""",
"""      const data = res.data || {};
      state = buildState(data);
      applyOrder();""", 'order on login')

rep("""          state.employees = fresh.employees;
          state.leaves = fresh.leaves;
          takeSnapshot();""",
"""          state.employees = fresh.employees;
          state.leaves = fresh.leaves;
          applyOrder();
          takeSnapshot();""", 'order on refresh')

rep("""${isManager ? `<span class="flex items-center gap-2.5 shrink-0"><button type="button" data-edit-emp="${emp.id}" class="text-slate-700 hover:text-slate-900 font-bold text-[11px]">تعديل</button>""",
"""${isManager ? `<span class="flex items-center gap-2 shrink-0"><span class="inline-flex items-center rounded-lg border border-slate-200 bg-slate-50 overflow-hidden shrink-0"><button type="button" data-move-emp="${emp.id}" data-move-dir="-1" ${idx === 0 ? 'disabled' : ''} aria-label="نقل لأعلى" title="نقل لأعلى" class="px-1.5 py-1.5 text-slate-600 hover:bg-slate-200 disabled:opacity-25 disabled:cursor-default"><svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="m18 15-6-6-6 6"/></svg></button><button type="button" data-move-emp="${emp.id}" data-move-dir="1" ${idx === state.employees.length - 1 ? 'disabled' : ''} aria-label="نقل لأسفل" title="نقل لأسفل" class="px-1.5 py-1.5 text-slate-600 hover:bg-slate-200 disabled:opacity-25 disabled:cursor-default border-r border-slate-200"><svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg></button></span><button type="button" data-edit-emp="${emp.id}" class="text-slate-700 hover:text-slate-900 font-bold text-[11px]">تعديل</button>""",
 'emp card arrows')

rep("""      const editEmp = e.target.closest('[data-edit-emp]');""",
"""      const moveBtn = e.target.closest('[data-move-emp]');
      if (moveBtn && state.role === 'manager') {
        moveEmp(moveBtn.dataset.moveEmp, Number(moveBtn.dataset.moveDir));
        return;
      }

      const editEmp = e.target.closest('[data-edit-emp]');""", 'move handler')

rep("""      e.target.reset();
      closeModal('empModal');
      saveState();""",
"""      e.target.reset();
      closeModal('empModal');
      applyOrder();
      saveState();""", 'order after add')

# ================= صور الموظفين =================
# الصورة بتتصغّر على الموبايل (320px JPEG) وبتتخزن في جدول team_photos، والصور بتيجي من RPC منفصل.

rep("""    function getInitials(name) {""",
"""    // ====== صور الموظفين ======
    let photos = {};
    let currentEditPhoto;   // undefined = مفيش تغيير، '' = اتمسحت

    function avatarHTML(emp, idx, sizeCls, radiusCls, textCls) {
      const p = photos[emp.id];
      if (p) {
        return '<img src="' + p + '" alt="" class="' + sizeCls + ' ' + radiusCls + ' object-cover shrink-0 border border-slate-200">';
      }
      return '<div class="' + sizeCls + ' ' + radiusCls + ' ' + AVATAR_COLORS[idx % AVATAR_COLORS.length] + ' font-extrabold ' + textCls + ' flex items-center justify-center shrink-0">' + getInitials(emp.name) + '</div>';
    }

    async function loadPhotos() {
      if (!sessionCode) return;
      try {
        const res = await apiRpc('app_photos', { p_team: TEAM_ID, p_code: sessionCode });
        if (res && res.ok === true) { photos = res.photos || {}; renderAll(); }
      } catch (e) {}
    }

    async function savePhoto(empId, dataUrl) {
      try {
        const res = await apiRpc('app_photo_set', { p_team: TEAM_ID, p_code: sessionCode, p_emp: empId, p_data: dataUrl || '' });
        if (res && res.ok === true) {
          if (dataUrl) photos[empId] = dataUrl; else delete photos[empId];
          return true;
        }
        showToast(res && res.error === 'too_large' ? 'الصورة كبيرة أوي — جرّب صورة تانية' : 'الصورة ما اتحفظتش');
      } catch (e) {
        showToast('مفيش نت — الصورة ما اتحفظتش');
      }
      return false;
    }

    // تصغير الصورة على الموبايل قبل الرفع
    function shrinkImage(file, maxSide) {
      return new Promise(function (resolve, reject) {
        const reader = new FileReader();
        reader.onerror = reject;
        reader.onload = function () {
          const img = new Image();
          img.onerror = reject;
          img.onload = function () {
            const scale = Math.min(1, maxSide / Math.max(img.width || 1, img.height || 1));
            const w = Math.max(1, Math.round((img.width || 1) * scale));
            const h = Math.max(1, Math.round((img.height || 1) * scale));
            const canvas = document.createElement('canvas');
            canvas.width = w; canvas.height = h;
            canvas.getContext('2d').drawImage(img, 0, 0, w, h);
            let q = 0.75;
            let out = canvas.toDataURL('image/jpeg', q);
            while (out.length > 60000 && q > 0.35) { q -= 0.1; out = canvas.toDataURL('image/jpeg', q); }
            resolve(out);
          };
          img.src = reader.result;
        };
        reader.readAsDataURL(file);
      });
    }

    function renderEditPhoto() {
      const box = document.getElementById('editPhotoPreview');
      if (!box) return;
      const emp = currentEditEmp ? getEmp(currentEditEmp) : null;
      const src = currentEditPhoto === undefined ? (emp ? photos[emp.id] : null) : (currentEditPhoto || null);
      if (src) {
        box.innerHTML = '<img src="' + src + '" alt="" class="w-full h-full object-cover">';
      } else {
        box.innerHTML = '<span class="text-slate-400 font-extrabold text-base">' + (emp ? getInitials(emp.name) : '؟') + '</span>';
      }
    }

    function getInitials(name) {""", 'photo helpers')

# ---- الأفاتار في كارت الموظف ----
rep("""                <div class="w-11 h-11 rounded-2xl ${avatarCls} font-extrabold text-sm flex items-center justify-center shrink-0">${getInitials(emp.name)}</div>""",
"""                ${avatarHTML(emp, idx, 'w-11 h-11', 'rounded-2xl', 'text-sm')}""", 'card avatar')

# ---- الأفاتار في جدول الحضور ----
rep("""                <div class="w-8 h-8 rounded-full ${avatarCls} font-extrabold text-xs flex items-center justify-center shrink-0">${getInitials(emp.name)}</div>""",
"""                ${avatarHTML(emp, idx, 'w-8 h-8', 'rounded-full', 'text-xs')}""", 'attendance avatar')

# ---- بلوك الصورة في نافذة التعديل ----
rep("""        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">الاسم بالكامل</label>
          <input id="editName" type="text\"""",
"""        <div class="flex items-center gap-3 bg-slate-50 rounded-xl p-2.5">
          <div id="editPhotoPreview" class="w-14 h-14 rounded-2xl bg-white border border-slate-200 flex items-center justify-center overflow-hidden shrink-0"></div>
          <div class="min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <label for="editPhotoInput" class="px-3 py-1.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-100 text-slate-700 text-[11px] font-bold cursor-pointer">اختيار صورة</label>
              <button type="button" id="editPhotoRemove" class="text-rose-500 hover:text-rose-700 text-[11px] font-bold">مسح الصورة</button>
            </div>
            <input id="editPhotoInput" type="file" accept="image/*" class="hidden" />
            <div class="text-[10px] text-slate-400 mt-1">الصورة بتتصغّر على الموبايل قبل الرفع</div>
          </div>
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-700 mb-1">الاسم بالكامل</label>
          <input id="editName" type="text\"""", 'edit photo block')

rep("""      document.getElementById('editCarry').value = c === null ? '' : c;
      openModal('empEditModal');""",
"""      document.getElementById('editCarry').value = c === null ? '' : c;
      currentEditPhoto = undefined;
      renderEditPhoto();
      openModal('empEditModal');""", 'reset photo on open')

rep("""      saveState();
      closeModal('empEditModal');
      renderAll();
      showToast('تم حفظ بيانات ' + emp.name);
      currentEditEmp = null;""",
"""      saveState();
      const photoTarget = emp.id;
      const photoValue = currentEditPhoto;
      closeModal('empEditModal');
      renderAll();
      showToast('تم حفظ بيانات ' + emp.name);
      currentEditEmp = null;
      if (photoValue !== undefined) {
        savePhoto(photoTarget, photoValue).then(function (ok) {
          if (ok) { renderAll(); showToast(photoValue ? 'تم حفظ صورة ' + emp.name : 'تم مسح صورة ' + emp.name); }
        });
      }""", 'save photo on edit save')

rep("""    document.getElementById('editSaveBtn').addEventListener('click', function () {""",
"""    const photoInputEl = document.getElementById('editPhotoInput');
    if (photoInputEl) {
      photoInputEl.addEventListener('change', function () {
        const f = photoInputEl.files && photoInputEl.files[0];
        if (!f) return;
        shrinkImage(f, 320).then(function (dataUrl) {
          currentEditPhoto = dataUrl;
          renderEditPhoto();
          photoInputEl.value = '';
        }).catch(function () {
          showToast('الصورة ما اتعرفتش تتقرا');
          photoInputEl.value = '';
        });
      });
    }
    const photoRemoveEl = document.getElementById('editPhotoRemove');
    if (photoRemoveEl) {
      photoRemoveEl.addEventListener('click', function () {
        currentEditPhoto = '';
        renderEditPhoto();
      });
    }

    document.getElementById('editSaveBtn').addEventListener('click', function () {""", 'photo input handlers')

rep("""          state.employees = state.employees.filter(x => x.id !== emp.id);
          saveState();""",
"""          state.employees = state.employees.filter(x => x.id !== emp.id);
          savePhoto(emp.id, '');
          saveState();""", 'remove photo on delete')

rep("""      applySession();
      hideAuth();""",
"""      applySession();
      hideAuth();
      loadPhotos();""", 'load photos after login')

# ================= الجدول الأسبوعي: أسابيع بأيامها وأكواد الروستر زي ما هي =================
# الأسبوع بيبدأ الأحد (زي روستر الشركة)، والأكواد بتتخزن زي ما هي في emp.weeks['YYYY-MM-DD' للاحد].

rep("""    const DAYS = ['السبت', 'الأحد', 'الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة'];""",
"""    const BUILD_ID = '__BUILD__';

    // نسخة السيرفر في version.txt — لو مختلفة عن اللي شغالة، ريلود مرة واحدة على رابط جديد
    function checkFreshBuild() {
      try {
        // ما نعملش ريلود وفيه نافذة مفتوحة عشان ما نضيّعش كتابة
        const open = ['shiftModal', 'leaveModal', 'empModal', 'empEditModal', 'balanceModal'].some(function (id) {
          const el = document.getElementById(id);
          return el && !el.classList.contains('hidden');
        });
        if (open) return;
        fetch('version.txt?_=' + Date.now(), { cache: 'no-store' })
          .then(function (r) { return r.ok ? r.text() : ''; })
          .then(function (t) {
            const latest = (t || '').trim();
            if (!latest || latest === BUILD_ID) return;
            if (sessionStorage.getItem('build_tried') === latest) return;
            sessionStorage.setItem('build_tried', latest);
            location.replace(location.pathname + '?v=' + encodeURIComponent(latest));
          })
          .catch(function () {});
      } catch (e) {}
    }
    checkFreshBuild();
    document.addEventListener('visibilitychange', function () { if (!document.hidden) checkFreshBuild(); });
    setInterval(checkFreshBuild, 30 * 60 * 1000);

    document.addEventListener('DOMContentLoaded', function () {
      const el = document.getElementById('buildStamp');
      if (el) el.textContent = 'نسخة ' + BUILD_ID;
      const top = document.getElementById('buildStampTop');
      if (top) top.textContent = BUILD_ID;
    });

    const DAYS = ['الأحد', 'الإثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];
    const ROSTER_CODES = ['M', 'M-B', 'A', 'N', 'B-A', 'B-M', 'M7-7', 'M-B7', 'N7-7', 'B-M5', '12-08 PM', 'THE', 'END', 'V', 'OFF'];""",
 'days sunday-first + roster codes')

# ---- شريط الأسبوع فوق الجدول ----
rep("""      <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-center border-co""",
"""      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex items-center justify-between gap-2">
        <button type="button" data-week-nav="-1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">‹</button>
        <div class="text-center min-w-0">
          <div id="scheduleWeekLabel" class="font-extrabold text-slate-900 text-xs sm:text-sm truncate">—</div>
          <button type="button" data-week-nav="0" class="text-[11px] font-bold text-indigo-600 hover:text-indigo-800 mt-0.5">الأسبوع الحالي</button>
        </div>
        <button type="button" data-week-nav="1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">›</button>
      </div>

      <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-center border-co""", 'week nav bar')

# ---- أدوات الأسبوع ----
rep("""    function renderSchedule() {""",
"""    // ====== أسابيع الجدول ======
    let rosterWeekStart = null;

    function isoOfDate(d) {
      return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    }

    function sundayOf(dateISO) {
      const d = new Date(dateISO + 'T00:00:00');
      d.setDate(d.getDate() - d.getDay());
      return isoOfDate(d);
    }

    function currentWeekStart() { return sundayOf(isoDate()); }

    function weekStartForRender() {
      if (!rosterWeekStart) rosterWeekStart = currentWeekStart();
      return rosterWeekStart;
    }

    function shiftWeek(delta) {
      if (delta === 0) { rosterWeekStart = currentWeekStart(); }
      else {
        const d = new Date(weekStartForRender() + 'T00:00:00');
        d.setDate(d.getDate() + 7 * delta);
        rosterWeekStart = isoOfDate(d);
      }
      renderSchedule();
    }

    function weekDates(startISO) {
      const out = [];
      const base = new Date(startISO + 'T00:00:00');
      for (let i = 0; i < 7; i++) {
        const d = new Date(base.getFullYear(), base.getMonth(), base.getDate() + i);
        out.push(isoOfDate(d));
      }
      return out;
    }

    function rosterOf(emp, startISO) {
      return (emp.weeks && emp.weeks[startISO]) || null;
    }

    function codeAt(emp, startISO, i) {
      const arr = rosterOf(emp, startISO);
      return arr && arr[i] ? arr[i] : '';
    }

    function setCodeAt(emp, startISO, i, code) {
      if (!emp.weeks || typeof emp.weeks !== 'object') emp.weeks = {};
      if (!emp.weeks[startISO]) emp.weeks[startISO] = ['', '', '', '', '', '', ''];
      emp.weeks[startISO][i] = code;
    }

    function rosterFamily(code) {
      const c = String(code || '').toUpperCase();
      if (!c) return 'none';
      if (c === 'OFF') return 'off';
      if (c === 'V') return 'vacation';
      if (c.indexOf('M-B') === 0) return 'minibar';
      if (c.indexOf('M') === 0) return 'morning';
      if (c.indexOf('A') === 0) return 'evening';
      if (c.indexOf('N') === 0) return 'night';
      if (c.indexOf('B') === 0) return 'butler';
      return 'none';
    }

    function rosterCodeCls(code) {
      if (!code) return 'bg-slate-50 text-slate-300 border-slate-100';
      const c = String(code).toUpperCase();
      if (c === 'OFF') return 'bg-slate-100 text-slate-600 border-slate-200';
      if (c === 'V') return 'bg-rose-50 text-rose-700 border-rose-200';
      if (c === 'THE' || c === 'END') return 'bg-stone-100 text-stone-600 border-stone-200';
      if (c.indexOf('M') === 0) return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      if (c.indexOf('A') === 0) return 'bg-sky-50 text-sky-700 border-sky-200';
      if (c.indexOf('N') === 0) return 'bg-slate-800 text-white border-slate-700';
      if (c.indexOf('B') === 0) return 'bg-indigo-100 text-indigo-800 border-indigo-200';
      return 'bg-slate-50 text-slate-600 border-slate-200';
    }

    function shortDate(dateISO) {
      const p = dateISO.split('-');
      return Number(p[2]) + '/' + Number(p[1]);
    }

    function renderSchedule() {""", 'week helpers')

# ---- رسم الجدول ----
rep("""    function renderSchedule() {
      const header = document.getElementById('scheduleHeaderRow');
      header.innerHTML = `<th class="px-4 py-3 text-right">الموظف</th>` + DAYS.map(d => `<th class="px-2 py-3">${d}</th>`).join('');

      const isManager = state.role === 'manager';
      const tbody = document.getElementById('scheduleTableBody');
      tbody.innerHTML = state.employees.map((emp, idx) => {
        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        const cells = DAYS.map((_, dIdx) => {
          const shiftKey = (emp.schedule && emp.schedule[dIdx]) || 'off';
          const shift = SHIFT_TYPES[shiftKey] || SHIFT_TYPES.none;
          return `
            <td class="p-1.5">
              <button type="button" data-shift-emp="${emp.id}" data-shift-day="${dIdx}" ${isManager ? '' : 'disabled'}
                class="w-full px-2 py-2 rounded-xl border text-[11px] font-bold transition ${shift.cls} ${isManager ? 'hover:brightness-95 cursor-pointer' : 'cursor-default'}">
                ${shift.label}
              </button>
            </td>
          `;
        }).join('');""",
"""    function renderSchedule() {
      const start = weekStartForRender();
      const dates = weekDates(start);
      const todayIso = isoDate();
      const label = document.getElementById('scheduleWeekLabel');
      if (label) {
        const a = new Date(start + 'T00:00:00');
        const b = new Date(dates[6] + 'T00:00:00');
        const fmt = function (d) { return d.toLocaleDateString('ar-EG', { day: 'numeric', month: 'long' }); };
        label.textContent = fmt(a) + ' — ' + fmt(b) + ' ' + b.getFullYear();
      }
      const header = document.getElementById('scheduleHeaderRow');
      const tbl = document.getElementById('scheduleTableBody').closest('table');
      if (tbl) { tbl.classList.add('table-fixed'); tbl.classList.remove('min-w-[700px]'); }
      header.innerHTML = `<th style="width:26%" class="px-1.5 py-2 text-right text-[10px]">الموظف</th>` + dates.map(function (d, i) {
        const isToday = d === todayIso;
        return `<th style="width:10.5%" class="px-0.5 py-2 ${isToday ? 'bg-indigo-50' : ''}"><div class="text-[9px] font-extrabold leading-tight ${isToday ? 'text-indigo-700' : 'text-slate-500'}">${DAYS[i]}</div><div class="text-[9px] font-bold leading-tight ${isToday ? 'text-indigo-600' : 'text-slate-400'}">${shortDate(d)}</div></th>`;
      }).join('');

      const isManager = state.role === 'manager';
      const tbody = document.getElementById('scheduleTableBody');
      tbody.innerHTML = state.employees.map((emp, idx) => {
        const avatarCls = AVATAR_COLORS[idx % AVATAR_COLORS.length];
        const cells = dates.map((d, dIdx) => {
          const code = codeAt(emp, start, dIdx);
          const cls = rosterCodeCls(code);
          return `
            <td class="p-0.5 ${d === todayIso ? 'bg-indigo-50/40' : ''}">
              <button type="button" data-shift-emp="${emp.id}" data-shift-day="${dIdx}" ${isManager ? '' : 'disabled'}
                class="w-full px-0.5 py-2 rounded-lg border text-[10px] leading-tight font-extrabold break-words transition ${cls} ${isManager ? 'hover:brightness-95 cursor-pointer' : 'cursor-default'}">
                ${code || '—'}
              </button>
            </td>
          `;
        }).join('');""", 'schedule render with dates')

# ---- المودال: أكواد الروستر + كود حر ----
rep("""        currentShiftEdit = { empId, dayIdx };
        document.getElementById('shiftModalTitle').textContent = `${emp.name} — يوم ${DAYS[dayIdx]}`;
        document.getElementById('shiftOptions').innerHTML = Object.entries(SHIFT_TYPES).map(([k, v]) => `
          <button type="button" data-pick-shift="${k}" class="w-full px-3 py-2.5 rounded-xl border text-xs font-extrabold transition text-right ${v.cls} hover:brightness-95">
            ${v.label}
          </button>
        `).join('');""",
"""        const wkStart = weekStartForRender();
        currentShiftEdit = { empId: empId, dayIdx: dayIdx, weekStart: wkStart };
        const dISO = weekDates(wkStart)[dayIdx];
        document.getElementById('shiftModalTitle').textContent = `${emp.name} — ${DAYS[dayIdx]} ${shortDate(dISO)}`;
        const cur = codeAt(emp, wkStart, dayIdx);
        document.getElementById('shiftOptions').innerHTML = ROSTER_CODES.map(function (code) {
          const active = code === cur;
          return `<button type="button" data-pick-code="${code}" class="w-full px-3 py-2 rounded-xl border text-xs font-extrabold transition text-right ${rosterCodeCls(code)} ${active ? 'ring-2 ring-current' : ''} hover:brightness-95">${code}</button>`;
        }).join('') + `<button type="button" data-pick-code="" class="w-full px-3 py-2 rounded-xl border border-slate-200 bg-white text-slate-500 text-xs font-extrabold transition text-right hover:bg-slate-50">مسح الخانة</button>`;
        const custom = document.getElementById('shiftCustom');
        if (custom) custom.value = '';""", 'shift modal codes')

rep("""      const pickShift = e.target.closest('[data-pick-shift]');
      if (pickShift && currentShiftEdit) {
        const emp = getEmp(currentShiftEdit.empId);
        if (emp) {
          emp.schedule[currentShiftEdit.dayIdx] = pickShift.dataset.pickShift;
          saveState();
          renderAll();
          showToast(`تم تحديث شيفت ${emp.name}`);
        }
        closeModal('shiftModal');
        currentShiftEdit = null;
        return;
      }""",
"""      const pickCode = e.target.closest('[data-pick-code]');
      if (pickCode && currentShiftEdit) {
        applyShiftCode(pickCode.dataset.pickCode);
        return;
      }

      if (e.target.closest('#shiftCustomSave') && currentShiftEdit) {
        const input = document.getElementById('shiftCustom');
        applyShiftCode((input && input.value || '').trim());
        return;
      }

      const weekNav = e.target.closest('[data-week-nav]');
      if (weekNav) {
        shiftWeek(Number(weekNav.dataset.weekNav));
        return;
      }""", 'pick code handler')

rep("""    function renderSchedule() {
      const start = weekStartForRender();""",
"""    function applyShiftCode(code) {
      if (!currentShiftEdit) return;
      const emp = getEmp(currentShiftEdit.empId);
      if (!emp) { currentShiftEdit = null; return; }
      const beforeCode = codeAt(emp, currentShiftEdit.weekStart, currentShiftEdit.dayIdx);
      setCodeAt(emp, currentShiftEdit.weekStart, currentShiftEdit.dayIdx, code);
      // العلم بيتحرّك بس لو الخانة اتغيّرت فعلاً — التمرير العادي مش تغيير جدول
      if (String(beforeCode || '') !== String(code || '')) rosterEdited = true;
      saveState();
      renderSchedule();
      closeModal('shiftModal');
      showToast(code ? `تم تحديث ${emp.name}: ${code}` : `تم مسح خانة ${emp.name}`);
      currentShiftEdit = null;
    }

    function renderSchedule() {
      const start = weekStartForRender();""", 'apply shift code')

# ---- كود حر في المودال ----
rep("""      <div id="shiftOptions" class="space-y-2"></div>""",
"""      <div id="shiftOptions" class="space-y-2 max-h-64 overflow-y-auto"></div>
      <div class="mt-3 pt-3 border-t border-slate-100 flex items-center gap-2">
        <input id="shiftCustom" type="text" placeholder="كود تاني (مثال: Party)" class="flex-1 min-w-0 px-3 py-2 rounded-xl border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500/30" />
        <button type="button" id="shiftCustomSave" class="px-3 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold shrink-0">حفظ</button>
      </div>""", 'custom code input')

# ---- مفتاح الأكواد أعلى التاب ----
rep("""          <span class="px-2 py-1 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-200">صباحي M</span>
          <span class="px-2 py-1 rounded-lg bg-teal-50 text-teal-700 border border-teal-200">ميني بار M-B</span>
          <span class="px-2 py-1 rounded-lg bg-purple-50 text-purple-700 border border-purple-200">أفترنون A</span>
          <span class="px-2 py-1 rounded-lg bg-slate-800 text-white border border-slate-700">نايت N</span>
          <span class="px-2 py-1 rounded-lg bg-amber-50 text-amber-700 border border-amber-200">راحة OFF</span>
          <span class="px-2 py-1 rounded-lg bg-blue-50 text-blue-700 border border-blue-200">إجازة سنوية V</span>""",
"""          <span class="px-2 py-1 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200">M صباحي</span>
          <span class="px-2 py-1 rounded-lg bg-teal-50 text-teal-700 border border-teal-200">M-B ميني بار</span>
          <span class="px-2 py-1 rounded-lg bg-sky-50 text-sky-700 border border-sky-200">A أفترنون</span>
          <span class="px-2 py-1 rounded-lg bg-slate-800 text-white border border-slate-700">N نايت</span>
          <span class="px-2 py-1 rounded-lg bg-sky-50 text-sky-700 border border-sky-200">B-A باتلر</span>
          <span class="px-2 py-1 rounded-lg bg-rose-50 text-rose-700 border border-rose-200">OFF راحة</span>
          <span class="px-2 py-1 rounded-lg bg-rose-600 text-white border border-rose-700">V إجازة</span>""", 'roster legend')

# ---- الإجازة: مفيش اعتماد على الجدول ----
rep("""        const idx = (new Date(ms).getUTCDay() + 1) % 7;
        const sched = emp && emp.schedule ? emp.schedule[idx] : null;
        if (sched === 'off') continue; // يوم الراحة الأسبوعية مش إجازة
        count++;""",
"""        const dayIso = new Date(ms).toISOString().slice(0, 10);
        const att = emp && emp.att ? emp.att[dayIso] : null;
        if (att === 'off') continue; // اليوم اللي معلّم عليه «راحة» في الحضور مش إجازة
        count++;""", 'daysInYear uses attendance off')

rep("""          const idx = (new Date(ms).getUTCDay() + 1) % 7;
          const sched = emp.schedule ? emp.schedule[idx] : null;
          if (sched === 'off') continue;
          set.add(new Date(ms).toISOString().slice(0, 10));""",
"""          const dayIso = new Date(ms).toISOString().slice(0, 10);
          const attDay = emp.att ? emp.att[dayIso] : null;
          if (attDay === 'off') continue;
          set.add(dayIso);""", 'annualDates uses attendance off')

# ================= كارت طلب الإجازة: مين اللي طالب + التفاصيل كاملة =================

rep("""    function leaveDaysLine(leave) {
      const emp = getEmp(leave.empId);
      if (!leavesCounted()) return 'مفيش خصم قبل 1 يناير 2027';
      const d = daysInYear(leave, emp);
      if (!d) return '';
      let txt = d + ' يوم';
      if (leave.type === LEAVE_ANNUAL && emp) {
        const b = balanceOf(emp);
        if (!b.known) {
          txt += ' · الرصيد الافتتاحي مش متحدد';
        } else if (leave.status === 'approved') {
          txt += ' · المتبقي بعد الخصم: ' + b.remaining + ' من ' + b.base;
        } else if (leave.status === 'pending') {
          txt += ' · لو اتوافق: ' + (b.remaining - d) + ' متبقي من ' + b.base;
        } else {
          txt += ' · الرصيد الحالي: ' + b.remaining + ' من ' + b.base;
        }
      } else if (leave.type !== LEAVE_ANNUAL) {
        txt += ' (' + leave.type + '، مش من الرصيد السنوي)';
      }
      return '<div class="text-[11px] font-bold text-slate-600 bg-indigo-50/60 border border-indigo-100 rounded-xl px-3 py-1.5 mb-1.5">' + txt + '</div>';
    }""",
"""    // عدد الأيام بالتقويم (شامل أول وآخر يوم)
    function leaveCalendarDays(leave) {
      const from = Date.parse(leave.from + 'T00:00:00Z');
      const to = Date.parse(leave.to + 'T00:00:00Z');
      if (!Number.isFinite(from) || !Number.isFinite(to) || to < from) return 0;
      return Math.round((to - from) / 86400000) + 1;
    }

    function leaveDaysLine(leave) {
      const emp = getEmp(leave.empId);
      const n = leaveCalendarDays(leave);
      let txt;
      if (leave.type !== LEAVE_ANNUAL) {
        txt = leave.type + ' — مش من الرصيد السنوي';
      } else if (!emp) {
        txt = 'الموظف مش موجود في القائمة — راجع الطلب';
      } else if (!leavesCounted()) {
        txt = 'مفيش خصم قبل 1 يناير 2027';
      } else {
        const b = balanceOf(emp);
        const d = daysInYear(leave, emp);
        if (leave.status === 'approved') {
          txt = 'بعد الخصم: يفضل له ' + b.remaining + ' من ' + b.base + ' (' + d + ' يوم من الرصيد)';
        } else if (leave.status === 'pending') {
          txt = 'لو Vacation: يفضل له ' + (b.remaining - d) + ' من ' + b.base + ' · لو راحة: الرصيد زي ما هو ' + b.remaining;
        } else {
          txt = 'مرفوض — الرصيد زي ما هو: ' + b.remaining + ' من ' + b.base;
        }
      }
      const tone = (leave.type === LEAVE_ANNUAL && !leavesCounted())
        ? 'bg-rose-50/70 border-rose-100 text-rose-700'
        : 'bg-indigo-50/60 border-indigo-100 text-slate-700';
      return '<div class="text-[11px] font-bold ' + tone + ' border rounded-xl px-3 py-1.5 mb-1.5">' + txt + '</div>';
    }""", 'leave days line v2')

rep("""    function renderLeaveCardHTML(leave) {
      const emp = getEmp(leave.empId);
      const empName = emp ? emp.name : 'موظف محذوف';
      const empRole = emp ? emp.role : '';""",
"""    function fmtLeaveDate(iso) {
      const d = new Date(iso + 'T00:00:00');
      if (isNaN(d.getTime())) return iso;
      return d.toLocaleDateString('ar-EG', { day: 'numeric', month: 'short', year: 'numeric' });
    }

    function renderLeaveCardHTML(leave) {
      const emp = getEmp(leave.empId);
      const empName = emp ? emp.name : 'موظف مش موجود في القائمة';
      const empRole = emp ? emp.role : '';
      const empDept = emp ? (emp.dept || '') : '';
      const empIdx = emp ? state.employees.findIndex(function (e) { return e.id === emp.id; }) : 0;
      const nDays = leaveCalendarDays(leave);""", 'leave card header vars')

rep("""      return `
        <div class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col justify-between">
          <div>
            <div class="flex items-start justify-between gap-2 mb-2">
              <div>
                <div class="text-sm font-extrabold text-slate-900">${empName}</div>
                <div class="text-[11px] text-slate-500">${empRole} · إجازة ${leave.type}</div>
              </div>
              <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${st.cls} shrink-0">${st.label}</span>
            </div>
            <div class="text-xs font-bold text-slate-700 flex items-center gap-1.5 mb-1.5">
              <i data-lucide="calendar" class="w-3.5 h-3.5 text-slate-400"></i>
              <span>${leave.from}</span>
              <span class="text-slate-400">إلى</span>
              <span>${leave.to}</span>
            </div>
            ${leaveDaysLine(leave)}
            ${leave.reason ? `<p class="text-xs text-slate-500 bg-slate-50 rounded-xl px-3 py-2">${leave.reason}</p>` : ''}
          </div>
          ${actions}
        </div>
      `;""",
"""      const who = emp
        ? avatarHTML(emp, empIdx, 'w-10 h-10', 'rounded-2xl', 'text-xs')
        : '<div class="w-10 h-10 rounded-2xl bg-rose-50 text-rose-600 border border-rose-200 flex items-center justify-center shrink-0"><i data-lucide="user-x" class="w-4 h-4"></i></div>';

      return `
        <div class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col justify-between">
          <div>
            <div class="flex items-start justify-between gap-2 mb-2.5">
              <div class="flex items-center gap-2.5 min-w-0">
                ${who}
                <div class="min-w-0">
                  <div class="text-sm font-extrabold text-slate-900 truncate">${empName}</div>
                  <div class="text-[11px] text-slate-500 truncate">${empDept ? empDept + ' · ' : ''}${empRole || '—'}</div>
                </div>
              </div>
              <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${st.cls} shrink-0">${st.label}</span>
            </div>
            <div class="flex flex-wrap items-center gap-x-1.5 gap-y-1 text-[11px] font-bold text-slate-700 mb-1.5">
              <span class="px-2 py-0.5 rounded-lg bg-slate-100">${fmtLeaveDate(leave.from)}</span>
              <span class="text-slate-400">→</span>
              <span class="px-2 py-0.5 rounded-lg bg-slate-100">${fmtLeaveDate(leave.to)}</span>
              <span class="px-2 py-0.5 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-100">${nDays} يوم · ${leave.type}</span>
            </div>
            ${leaveDaysLine(leave)}
            ${leave.reason ? `<p class="text-xs text-slate-500 bg-slate-50 rounded-xl px-3 py-2">${leave.reason}</p>` : ''}
          </div>
          ${actions}
        </div>
      `;""", 'leave card body')

# ---- الأحدث الأول ----
rep("""      const filtered = [...state.leaves].reverse().filter(l => state.leaveFilter === 'all' || l.status === state.leaveFilter);""",
"""      const filtered = [...state.leaves].sort(function (a, b) {
        const ka = (a.createdAt || '') + '|' + a.id;
        const kb = (b.createdAt || '') + '|' + b.id;
        return kb < ka ? -1 : (kb > ka ? 1 : 0);
      }).filter(l => state.leaveFilter === 'all' || l.status === state.leaveFilter);""", 'leaves newest first')

rep("""      const recent = [...state.leaves].reverse().slice(0, 4);""",
"""      const recent = [...state.leaves].sort(function (a, b) {
        const ka = (a.createdAt || '') + '|' + a.id;
        const kb = (b.createdAt || '') + '|' + b.id;
        return kb < ka ? -1 : (kb > ka ? 1 : 0);
      }).slice(0, 4);""", 'overview leaves newest first')

# ---- مين اللي بيطلب: لازم يختار اسمه ----
rep("""    function populateLeaveEmpSelect() {
      const sel = document.getElementById('leaveEmpSelect');
      sel.innerHTML = state.employees.map(e => `<option value="${e.id}">${e.name} (${e.dept})</option>`).join('');
    }""",
"""    function populateLeaveEmpSelect() {
      const sel = document.getElementById('leaveEmpSelect');
      const cur = sel.value;
      sel.innerHTML = '<option value="">— اختار الموظف —</option>' + state.employees.map(e => `<option value="${e.id}">${e.name} (${e.dept})</option>`).join('');
      sel.value = state.employees.some(function (e) { return e.id === cur; }) ? cur : '';
    }

    // فتح فورم الطلب: لازم يختار مين هو، مفيش اختيار افتراضي
    function openLeaveForm() {
      populateLeaveEmpSelect();
      document.getElementById('leaveEmpSelect').value = '';
      openModal('leaveModal');
    }""", 'leave select placeholder')

rep("""    document.getElementById('openLeaveModalBtn').addEventListener('click', () => openModal('leaveModal'));
    document.getElementById('quickAddLeaveBtn').addEventListener('click', () => openModal('leaveModal'));""",
"""    document.getElementById('openLeaveModalBtn').addEventListener('click', openLeaveForm);
    document.getElementById('quickAddLeaveBtn').addEventListener('click', openLeaveForm);""", 'open leave form')

rep("""      const from = document.getElementById('leaveStartDate').value;
      const to = document.getElementById('leaveEndDate').value;
      if (to < from) {""",
"""      const empPick = document.getElementById('leaveEmpSelect').value;
      if (!empPick) {
        showToast('اختار الموظف الأول من القائمة');
        return;
      }
      const from = document.getElementById('leaveStartDate').value;
      const to = document.getElementById('leaveEndDate').value;
      if (to < from) {""", 'require employee pick')

rep("""        empId: document.getElementById('leaveEmpSelect').value,""",
"""        empId: empPick,""", 'use picked employee')

rep("""          <tr class="hover:bg-slate-50/60">
            <td class="px-4 py-2.5 text-right whitespace-nowrap">
              <div class="flex items-center gap-2">
                <div class="w-7 h-7 rounded-full ${avatarCls} font-extrabold text-[10px] flex items-center justify-center shrink-0">${getInitials(emp.name)}</div>
                <div>
                  <div class="font-extrabold text-slate-900 text-xs">${emp.name}</div>
                  <div class="text-[10px] text-slate-500">${emp.dept}</div>
                </div>
              </div>
            </td>""",
"""          <tr class="hover:bg-slate-50/60">
            <td class="px-1.5 py-2 text-right">
              <div class="flex items-center gap-1.5">
                <div class="w-6 h-6 rounded-full ${avatarCls} font-extrabold text-[9px] hidden sm:flex items-center justify-center shrink-0">${getInitials(emp.name)}</div>
                <div class="min-w-0">
                  <div class="font-extrabold text-slate-900 text-[10px] leading-tight">${emp.name}</div>
                  <div class="text-[9px] text-slate-500 leading-tight">${emp.dept}</div>
                </div>
              </div>
            </td>""", 'compact roster employee cell')

# ================= شيل «غايب» من التطبيق =================
out = out.replace("""      absent:  { label: 'غايب',  badge: 'bg-rose-50 text-rose-700 border-rose-200',          dot: 'bg-rose-500' },\n""", '')
assert 'label: \'غايب\'' not in out, 'STATUS_META absent still present'
n_fb = out.count('STATUS_META.absent')
out = out.replace('STATUS_META.absent', 'STATUS_META.none')
print('status meta fallbacks changed:', n_fb)

rep("""            <option value="absent">غايب</option>
""", """ """, 'filter: drop absent')

rep("""${['present', 'late', 'absent', 'leave', 'off'].map(k => `""",
    """${['present', 'late', 'leave', 'off'].map(k => `""", 'four status buttons')

rep("""      const absent = state.employees.filter(e => displayStatus(e) === 'absent').length;\n""",
    """""", 'drop absent count')

rep("""      document.getElementById('kpiAbsentLate').textContent = absent + late;""",
    """      document.getElementById('kpiAbsentLate').textContent = late;""", 'kpi late only')

rep("""            <span class="text-xs font-bold text-rose-700">غايب / متأخر</span>""",
    """            <span class="text-xs font-bold text-rose-700">متأخر</span>""", 'kpi tile label')

rep("""    function displayStatus(emp) {
      const att = emp.att || {};
      const t = isoDate();
      if (att[t]) return att[t];
      if (emp.status && emp.status !== 'none' && (!emp.statusDate || emp.statusDate === t)) return emp.status;
      return 'none';
    }""",
"""    // مفيش «غايب» في التطبيق: أي سجل قديم متحوّل لـ«لسه»
    function displayStatus(emp) {
      const att = emp.att || {};
      const t = isoDate();
      let raw = 'none';
      if (att[t]) raw = att[t];
      else if (emp.status && emp.status !== 'none' && (!emp.statusDate || emp.statusDate === t)) raw = emp.status;
      return raw === 'absent' ? 'none' : raw;
    }""", 'displayStatus no absent')

# شيل «غايب» من الصفوف التجريبية الثابتة ومن النصوص
import re as _re
out = _re.sub(r'<button type="button" data-emp-id="e\d+" data-set-status="absent"[^>]*>\s*غايب\s*</button>', '', out)
out = out.replace('bg-rose-50 text-rose-700 border-rose-200 shrink-0">غايب</span>', 'bg-slate-100 text-slate-600 border-slate-200 shrink-0">لسه</span>')
out = out.replace("""          <span class="font-extrabold">غايب</span> منفصل عن الاتنين.""", """          <span class="font-extrabold">راحة</span> يوم الراحة الأسبوعية، مش غياب.""")
out = out.replace("""          <span class="font-extrabold">راحة</span> يوم الراحة الأسبوعية، مش غياب ·
""", "")
out = out.replace("status: 'absent', checkIn: '—', rate: 89,", "status: 'none', checkIn: '—', rate: 89,")
print('غايب left in output:', out.count('غايب'), '| absent left:', out.count('absent'))

out = out.replace("""              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold border bg-rose-50 text-rose-700 border-rose-200">
                <span class="w-1.5 h-1.5 rounded-full bg-rose-500"></span>
                غايب
              </span>""", """              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold border bg-slate-100 text-slate-600 border-slate-200">
                <span class="w-1.5 h-1.5 rounded-full bg-slate-400"></span>
                لسه
              </span>""")
out = out.replace("          absent:  [1, 0, 0, 0, 1, 1]\n", "")
print('final غايب:', out.count('غايب'), 'absent:', out.count('absent'))

import datetime
# لمسة أخيرة: كلمة «غياب» نفسها متبقية في اسم التاب وفي سطر الشرح
rep("""          الحضور والغياب\n""", """          الحضور\n""", 'nav label: drop غياب')
rep("""          <span class="font-extrabold">راحة</span> يوم الراحة الأسبوعية، مش غياب.\n""",
    """          <span class="font-extrabold">راحة</span> يوم الراحة الأسبوعية.\n""", 'help line: drop مش غياب')


# ================= الحالات النهائية: شغل / إجازة / راحة =================
# ثلاثة حالات بس: «شغل» (يوم عمل)، «إجازة» (بتنقص يوم من 21)، «راحة» (مش يوم عمل ومش إجازة).
# مفيش «متأخر» ولا «غايب» في أي مكان.

rep("""      present: { label: 'حاضر',  badge: 'bg-emerald-50 text-emerald-700 border-emerald-200', dot: 'bg-emerald-500' },
      late:    { label: 'متأخر', badge: 'bg-amber-50 text-amber-700 border-amber-200',       dot: 'bg-amber-500' },
""",
"""      present: { label: 'شغل',   badge: 'bg-emerald-50 text-emerald-700 border-emerald-200', dot: 'bg-emerald-500' },
""", 'STATUS_META: شغل only')

# أزرار الحالة في صف الحضور: ثلاثة بس
rep("""${['present', 'late', 'leave', 'off'].map(k => `""",
    """${['present', 'leave', 'off'].map(k => `""", 'status buttons: three')

# فلتر الحالة
rep("""            <option value="late">متأخر</option>\n""", """""", 'filter: drop late')
rep("""            <option value="present">حاضر</option>""",
    """            <option value="present">شغل</option>""", 'filter label: شغل')

# أيام العمل: «شغل» بس
rep("""        if (st === 'present' || st === 'late') n += 1;""",
    """        if (st === 'present') n += 1;""", 'workdays: present only')
rep("""          emp.checkIn = (st === 'present' || st === 'late') ? getNowTime() : '—';""",
    """          emp.checkIn = (st === 'present') ? getNowTime() : '—';""", 'checkIn only for work')

# سجل قديم متأخر أو غايب = «لسه»
rep("""      return raw === 'absent' ? 'none' : raw;""",
    """      return (raw === 'absent' || raw === 'late') ? 'none' : raw;""", 'displayStatus legacy late')

# توزيع الحالة اليومية في البيانات التجريبية
rep("""            status: 'late', checkIn: '09:38 ص', rate: 84,""",
    """            status: 'none', checkIn: '—', rate: 84,""", 'demo emp late -> none')
rep("""          late:    [1, 1, 0, 1, 1, 0],\n""", """""", 'demo weeklyStats late')

# كروت النظرة العامة: شغل النهارده / إجازات اليوم / راحة النهارده
rep("""            <span class="text-xs font-bold text-emerald-700">حاضر اليوم</span>""",
    """            <span class="text-xs font-bold text-emerald-700">شغل النهارده</span>""", 'kpi present label')
rep("""        <div class="bg-white rounded-2xl border border-rose-100 p-4 shadow-sm">
          <div class="flex items-center justify-between mb-2">
            <span class="text-xs font-bold text-rose-700">متأخر</span>""",
    """        <div class="bg-white rounded-2xl border border-indigo-100 p-4 shadow-sm">
          <div class="flex items-center justify-between mb-2">
            <span class="text-xs font-bold text-indigo-700">إجازات اليوم</span>""", 'kpi late tile -> leave tile')
rep("""          <div id="kpiAbsentLate" class="text-2xl sm:text-3xl font-extrabold text-rose-700">2</div>
          <div id="kpiLeaveCount" class="text-[11px] text-slate-500 mt-1">إجازات اليوم: 1</div>""",
    """          <div id="kpiLeaveToday" class="text-2xl sm:text-3xl font-extrabold text-indigo-700">0</div>
          <div id="kpiOffToday" class="text-[11px] text-slate-500 mt-1">راحة النهارده: 0</div>""", 'kpi leave tile body')
rep("""      const late = state.employees.filter(e => displayStatus(e) === 'late').length;
      const leave = state.employees.filter(e => displayStatus(e) === 'leave').length;""",
    """      const leave = state.employees.filter(e => displayStatus(e) === 'leave').length;
      const off = state.employees.filter(e => displayStatus(e) === 'off').length;""", 'kpi js: drop late')
rep("""      document.getElementById('kpiAbsentLate').textContent = late;
      document.getElementById('kpiLeaveCount').textContent = `إجازات اليوم: ${leave}`;""",
    """      document.getElementById('kpiLeaveToday').textContent = leave;
      document.getElementById('kpiOffToday').textContent = `راحة النهارده: ${off}`;""", 'kpi js: leave/off')

# الصفوف التجريبية الثابتة في الماركب: شيل زرار متأخر وحوّل النص لشغل
n_late_btns = len(_re.findall(r'data-set-status="late"', out))
out = _re.sub(r'[ \t]*<button type="button" data-emp-id="[^"]+" data-set-status="late"[^>]*>\s*متأخر\s*</button>\n', '', out)
out = _re.sub(r'(data-set-status="present"[^>]*>)\s*حاضر\s*(</button>)', r'\1\n                  شغل\n                \2', out)
out = _re.sub(r'(<span class="px-2 py-0\.5 rounded-full text-\[10px\] font-bold border )bg-amber-50 text-amber-700 border-amber-200( shrink-0">)متأخر(</span>)',
              r'\1bg-slate-100 text-slate-600 border-slate-200\2لسه\3', out)
out = out.replace('shrink-0">حاضر</span>', 'shrink-0">شغل</span>')
out = out.replace("""bg-emerald-500"></span>
                حاضر""", """bg-emerald-500"></span>
                شغل""")
print('late buttons removed:', n_late_btns)
out = out.replace("""              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold border bg-amber-50 text-amber-700 border-amber-200">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                متأخر""", """              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold border bg-slate-100 text-slate-600 border-slate-200">
                <span class="w-1.5 h-1.5 rounded-full bg-slate-400"></span>
                لسه""")
out = out.replace('// أيام العمل في السنة: كل يوم معلّم حاضر أو متأخر = يوم، والإجازة والراحة مش أيام عمل',
                  '// أيام العمل في السنة: كل يوم معلّم «شغل» = يوم، والإجازة والراحة مش أيام عمل')
print('حاضر left:', out.count('حاضر'), '| متأخر left:', out.count('متأخر'), '| غايب left:', out.count('غايب'), '| غياب left:', out.count('غياب'))



# ================= الحضور من الموقع =================
# إحداثيات فندق Le Passage (Cairo Airport Road): 30.1217, 31.4005 ونص قطر 300 متر.
rep("""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">
      <div class="bg-indigo-50/70 border border-indigo-100 rounded-2xl px-4 py-3""",
"""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">
      <div id="geoBox" class="hidden bg-white rounded-2xl border border-emerald-200 p-3 shadow-sm">
        <div class="flex items-center gap-2 flex-wrap">
          <span class="text-[11px] font-extrabold text-slate-700">حضورك من الموقع</span>
          <select id="geoWho" class="flex-1 min-w-[8rem] px-2 py-1.5 rounded-lg border border-slate-200 text-[11px] font-bold">
            <option value="">اختار اسمك…</option>
          </select>
        </div>
        <div id="geoLine" class="text-[11px] font-bold text-slate-500 mt-1.5">—</div>
      </div>
      <div class="bg-indigo-50/70 border border-indigo-100 rounded-2xl px-4 py-3""", 'geo box html')

rep("""    function setAtt(emp, status) {
      const t = isoDate();
      attOf(emp)[t] = status;
      emp.status = status;
      emp.statusDate = t;
    }""",
"""    function setAtt(emp, status) {
      const t = isoDate();
      attOf(emp)[t] = status;
      emp.status = status;
      emp.statusDate = t;
    }

    // ====== الحضور من الموقع ======
    // قراءة واحدة بس للمكان لما التطبيق يفتح، ومفيش تخزين لأي مسار مواقع.
    const GEO_LAT = 30.1217, GEO_LNG = 31.4005, GEO_RADIUS = 100;
    const GEO_PERM_KEY = 'geo_att_perm_v1', GEO_WHO_KEY = 'geo_att_who_v1';
    let geoRan = false;
    let geoMsg = '';

    function geoMeters(lat1, lon1, lat2, lon2) {
      const R = 6371000, toR = Math.PI / 180;
      const dLat = (lat2 - lat1) * toR, dLon = (lon2 - lon1) * toR;
      const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
        Math.cos(lat1 * toR) * Math.cos(lat2 * toR) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
      return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    }

    function attSrcOf(emp) {
      if (!emp.attSrc || typeof emp.attSrc !== 'object') emp.attSrc = {};
      return emp.attSrc;
    }

    function geoStore(key, val) { try { if (val === null) localStorage.removeItem(key); else localStorage.setItem(key, val); } catch (e) {} }
    function geoLoad(key) { try { return localStorage.getItem(key) || ''; } catch (e) { return ''; } }
    function geoWhoId() { return geoLoad(GEO_WHO_KEY); }

    function geoSetLine(txt) {
      geoMsg = txt;
      const l = document.getElementById('geoLine');
      if (l) l.textContent = txt;
    }

    function geoRender() {
      const box = document.getElementById('geoBox');
      if (!box) return;
      const isEmp = state.role !== 'manager';
      box.classList.toggle('hidden', !isEmp);
      if (!isEmp) return;
      const sel = document.getElementById('geoWho');
      const cur = geoWhoId();
      const whoPeople = (state.employees && state.employees.length) ? state.employees : (state.teamSchedule || []);
      const sig = whoPeople.map(function (e) { return e.id; }).join(',') + '|' + cur;
      if (sel.getAttribute('data-sig') !== sig) {
        sel.innerHTML = '<option value="">اختار اسمك…</option>' + whoPeople.map(function (e) {
          return '<option value="' + e.id + '"' + (e.id === cur ? ' selected' : '') + '>' + e.name + '</option>';
        }).join('');
        sel.setAttribute('data-sig', sig);
      }
      if (geoMsg) geoSetLine(geoMsg);
      if (!geoRan) { geoRan = true; geoMaybe(); }
    }

    function geoMaybe() {
      if (state.role === 'manager') return;
      const empId = geoWhoId();
      if (!empId) { geoSetLine('اختار اسمك فوق عشان الحضور يتسجل لوحده من مكان الشغل.'); return; }
      const emp = getEmp(empId);
      if (!emp) return;
      if (geoLoad(GEO_PERM_KEY) === 'denied') {
        geoSetLine('من غير إذن الموقع مش هنقدر نسجل الحضور لوحده. سجّله مع المدير من شاشة الحضور.');
        return;
      }
      if (!navigator.geolocation) {
        geoSetLine('الموبايل ده مش بيدعم تحديد المكان — سجّل الحضور مع المدير.');
        return;
      }
      geoSetLine('بنتأكد من مكانك…');
      navigator.geolocation.getCurrentPosition(async function (pos) {
        geoStore(GEO_PERM_KEY, 'granted');
        const d = geoMeters(pos.coords.latitude, pos.coords.longitude, GEO_LAT, GEO_LNG);
        const t = isoDate();
        const cur = (emp.att || {})[t] || 'none';
        if (d > GEO_RADIUS) {
          geoSetLine('انت مش في مكان الشغل دلوقتي — مش هيتسجل حضور تلقائي.');
          return;
        }
        if (cur === 'leave' || cur === 'off') {
          geoSetLine('النهارده متسجل «' + STATUS_META[cur].label + '» ومش هيتغير من الموقع.');
          return;
        }
        if (cur === 'present') {
          geoSetLine('انت في مكان الشغل — «شغل» النهارده متسجل ✓');
          return;
        }
        geoSetLine('بنسجل حضورك…');
        try {
          const r = await apiRpc('app_att_geo', { p_team: TEAM_ID, p_code: sessionCode, p_emp: emp.id, p_date: t });
          if (r && r.ok && r.recorded) {
            setAtt(emp, 'present');
            attSrcOf(emp)[t] = 'geo';
            renderAll();
            geoSetLine('انت في مكان الشغل — تم تسجيل «شغل» النهارده ✓');
          } else if (r && r.ok) {
            if (r.status) attOf(emp)[t] = r.status;
            renderAll();
            const lbl = (STATUS_META[r.status] || {}).label || 'حالة';
            geoSetLine('النهارده متسجل «' + lbl + '» ومش هيتغير من الموقع.');
          } else {
            geoSetLine('مش قادرين نسجل الحضور دلوقتي — قول للمدير يسجله.');
          }
        } catch (e) {
          geoSetLine('مفيش نت كفاية لتسجيل الحضور — قول للمدير يسجله.');
        }
      }, function (err) {
        if (err && err.code === 1) geoStore(GEO_PERM_KEY, 'denied');
        geoSetLine('من غير إذن الموقع مش هنقدر نسجل الحضور لوحده. سجّله مع المدير من شاشة الحضور.');
      }, { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
    }""", 'geo js')

rep("""      if (state.activeTab === 'overview') renderChart();
      if (window.lucide) lucide.createIcons();""",
"""      if (state.activeTab === 'overview') renderChart();
      geoRender();
      if (window.lucide) lucide.createIcons();""", 'geo render hook')

rep("""    document.getElementById('roleEmployeeBtn').addEventListener('click', () => setRole('employee'));""",
"""    document.getElementById('geoWho').addEventListener('change', function () {
      geoStore(GEO_WHO_KEY, this.value || null);
      geoMsg = '';
      geoMaybe();
    });
    document.getElementById('roleEmployeeBtn').addEventListener('click', () => setRole('employee'));""", 'geo who change')

# المدير يشوف مين متسجل من الموقع ومين بالإيد
rep("""            <td class="px-4 py-3">
              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold border ${meta.badge}">
                <span class="w-1.5 h-1.5 rounded-full ${meta.dot}"></span>
                ${meta.label}
              </span>
            </td>""",
"""            <td class="px-4 py-3">
              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold border ${meta.badge}">
                <span class="w-1.5 h-1.5 rounded-full ${meta.dot}"></span>
                ${meta.label}
              </span>
              ${displayStatus(emp) !== 'none' ? `<span class="block text-[9px] font-bold ${((emp.attSrc || {})[isoDate()] === 'geo') ? 'text-sky-600' : 'text-slate-400'} mt-1">${((emp.attSrc || {})[isoDate()] === 'geo') ? 'من الموقع' : 'بالإيد'}</span>` : ''}
            </td>""", 'row: source tag')



# ================= أكواد شخصية لكل موظف =================
rep("""    let sessionRole = 'staff';""", """    let sessionRole = 'staff';
    let sessionEmp = '';""", 'sessionEmp global')

rep("""      sessionCode = code;
      sessionRole = res.role;""", """      sessionCode = code;
      sessionRole = res.role;
      sessionEmp = res.emp_id || '';""", 'enterApp sessionEmp')

rep("""      const data = res.data || {};
      state = buildState(data);""", """      const data = res.data || {};
      state = buildState(data);
      state.teamSchedule = Array.isArray(data.team_schedule) ? data.team_schedule : null;
      state.empCodes = data.emp_codes || null;
      state.staffCodeOn = !(data.meta && data.meta.staffCodeOn === false);""", 'enterApp team data')

rep("""      sessionCode = '';
      sessionRole = 'staff';""", """      sessionCode = '';
      sessionRole = 'staff';
      sessionEmp = '';""", 'logout clears sessionEmp')

rep("""          const fresh = buildState(res.data);
          state.employees = fresh.employees;
          state.leaves = fresh.leaves;""", """          const fresh = buildState(res.data);
          state.employees = fresh.employees;
          state.leaves = fresh.leaves;
          state.teamSchedule = Array.isArray(res.data && res.data.team_schedule) ? res.data.team_schedule : null;
          state.empCodes = (res.data && res.data.emp_codes) || null;
          state.staffCodeOn = !(res.data && res.data.meta && res.data.meta.staffCodeOn === false);""", 'polling team data')

rep("""      const demoBtn = document.getElementById('clearDemoBtn');""", """      const empTabBtn = document.querySelector('[data-tab="employees"]');
      if (empTabBtn) empTabBtn.classList.toggle('hidden', sessionRole !== 'manager');
      if (sessionRole === 'emp' && state.activeTab === 'employees') state.activeTab = 'overview';
      const demoBtn = document.getElementById('clearDemoBtn');""", 'hide employees tab for personal')

rep("""      const isManager = state.role === 'manager';
      const tbody = document.getElementById('scheduleTableBody');
      tbody.innerHTML = state.employees.map((emp, idx) => {""", """      const isManager = state.role === 'manager';
      const schedPeople = (state.teamSchedule && state.teamSchedule.length) ? state.teamSchedule : state.employees;
      const tbody = document.getElementById('scheduleTableBody');
      tbody.innerHTML = schedPeople.map((emp, idx) => {""", 'schedule people source')

rep("""    function populateLeaveEmpSelect() {
      const sel = document.getElementById('leaveEmpSelect');
      const cur = sel.value;""", """    function populateLeaveEmpSelect() {
      const sel = document.getElementById('leaveEmpSelect');
      if (sessionEmp) {
        const me = state.employees.find(function (e) { return e.id === sessionEmp; });
        sel.innerHTML = '<option value="' + sessionEmp + '">' + (me ? me.name : 'أنا') + '</option>';
        sel.value = sessionEmp;
        sel.disabled = true;
        return;
      }
      sel.disabled = false;
      const cur = sel.value;""", 'leave select: personal')

rep("""      populateLeaveEmpSelect();
      document.getElementById('leaveEmpSelect').value = '';
      openModal('leaveModal');""", """      populateLeaveEmpSelect();
      if (!sessionEmp) document.getElementById('leaveEmpSelect').value = '';
      openModal('leaveModal');""", 'leave form: no reset for personal')

rep("""      const empPick = document.getElementById('leaveEmpSelect').value;""", """      const empPick = sessionEmp || document.getElementById('leaveEmpSelect').value;""", 'leave submit: personal attribution')

rep("""    function geoWhoId() { return geoLoad(GEO_WHO_KEY); }""", """    function geoWhoId() { return sessionEmp || geoLoad(GEO_WHO_KEY); }""", 'geo who: personal')

rep("""      const sel = document.getElementById('geoWho');
      const cur = geoWhoId();""", """      const sel = document.getElementById('geoWho');
      sel.classList.toggle('hidden', !!sessionEmp);
      const cur = geoWhoId();""", 'geo picker hidden for personal')

# ---- واجهة المدير: كود الموظف + سويتش الكود المشترك ----
rep("""<button type="button" data-edit-emp="${emp.id}" class="text-slate-700 hover:text-slate-900 font-bold text-[11px]">تعديل</button>""",
    """<button type="button" data-edit-emp="${emp.id}" class="text-slate-700 hover:text-slate-900 font-bold text-[11px]">تعديل</button><button type="button" data-emp-code="${emp.id}" class="text-emerald-700 hover:text-emerald-900 font-bold text-[11px]">كود الموظف</button>""", 'card: code button')

rep("""            <div class="text-[11px] text-slate-500 mb-2">${balanceDetailText(emp)}</div>""",
    """            <div class="text-[11px] text-slate-500 mb-2">${balanceDetailText(emp)}</div>
            ${isManager ? `<div class="text-[10px] font-bold mb-1 ${empCodeInfo(emp.id) ? (empCodeInfo(emp.id).disabled ? 'text-rose-600' : 'text-emerald-700') : 'text-slate-400'}">${empCodeLabel(emp.id)}</div>` : ''}""", 'card: code state')

rep("""    <section id="tab-employees" class="tab-panel hidden fade-in space-y-4">""",
    """    <section id="tab-employees" class="tab-panel hidden fade-in space-y-4">
      <div id="sharedCodeBar" class="hidden bg-white rounded-2xl border border-slate-200 p-3 flex items-center justify-between gap-2">
        <div>
          <div class="text-[11px] font-extrabold text-slate-700">الكود المشترك للفريق</div>
          <div class="text-[10px] text-slate-400">لو قفلته، اللي معاه الكود القديم مش هيدخل — كل واحد يدخل بكوده الشخصي.</div>
        </div>
        <button type="button" id="sharedCodeBtn" class="px-3 py-1.5 rounded-xl text-[11px] font-extrabold border border-slate-200 bg-slate-50 text-slate-700 shrink-0">—</button>
      </div>""", 'shared code bar')

rep("""  <div id="leaveModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">""",
    """  <div id="empCodeModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-5 shadow-xl fade-in">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-base font-extrabold text-slate-900">كود الموظف</h3>
        <button type="button" data-close-modal="empCodeModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <div id="empCodeWho" class="text-xs font-bold text-slate-700 mb-2">—</div>
      <input id="empCodeInput" type="text" inputmode="numeric" placeholder="كود من 4 أرقام على الأقل" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-center text-base font-extrabold tracking-widest mb-2">
      <div id="empCodeState" class="text-[11px] font-bold text-slate-500 mb-3">—</div>
      <div class="flex flex-wrap gap-2">
        <button type="button" id="empCodeSave" class="flex-1 px-3 py-2 rounded-xl bg-indigo-600 text-white text-xs font-extrabold">حفظ الكود</button>
        <button type="button" id="empCodeToggle" class="px-3 py-2 rounded-xl border border-slate-200 text-xs font-extrabold text-slate-700">إيقاف الكود</button>
        <button type="button" id="empCodeClear" class="px-3 py-2 rounded-xl border border-rose-200 text-xs font-extrabold text-rose-600">مسح الكود</button>
      </div>
      <p class="text-[10px] text-slate-400 mt-2 leading-relaxed">الكود الشخصي بيدخل صاحبه على بياناته هو بس: حضوره ورصيده وطلباته. لو الكود موقوف أو متمسوح، صاحبه مش هيدخل بيه.</p>
    </div>
  </div>
  <div id="leaveModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">""", 'emp code modal')

rep("""    function setRole(role) {""", """    let codeEmpId = null;
    function empCodeInfo(id) { return (state.empCodes || {})[id] || null; }
    function empCodeLabel(id) {
      const c = empCodeInfo(id);
      if (!c) return 'مفيش كود شخصي';
      return c.disabled ? 'الكود موقوف' : 'كود شخصي شغال';
    }
    function openEmpCode(id) {
      codeEmpId = id;
      const emp = getEmp(id);
      document.getElementById('empCodeWho').textContent = emp ? emp.name : id;
      document.getElementById('empCodeInput').value = '';
      const c = empCodeInfo(id);
      document.getElementById('empCodeState').textContent = c ? (c.disabled ? 'الكود متسجل وموقوف دلوقتي' : 'الكود متسجل وشغال') : 'مفيش كود شخصي لسه';
      document.getElementById('empCodeToggle').textContent = (c && !c.disabled) ? 'إيقاف الكود' : 'تشغيل الكود';
      openModal('empCodeModal');
    }
    async function refreshCodes() {
      try {
        const fresh = await apiRpc('app_get', { p_team: TEAM_ID, p_code: sessionCode });
        if (fresh && fresh.ok === true) {
          state.empCodes = (fresh.data && fresh.data.emp_codes) || {};
          state.staffCodeOn = !(fresh.data && fresh.data.meta && fresh.data.meta.staffCodeOn === false);
        }
      } catch (e) {}
      renderAll();
    }
    async function setEmpCode(newCode, disabled) {
      if (!codeEmpId) return false;
      try {
        const r = await apiRpc('app_emp_code', { p_team: TEAM_ID, p_code: sessionCode, p_emp: codeEmpId, p_new_code: newCode, p_disabled: disabled });
        if (!r || r.ok !== true) { showToast('مش عارف أحفظ الكود'); return false; }
        await refreshCodes();
        return true;
      } catch (e) { showToast('مفيش نت — جرّب تاني'); return false; }
    }

    function setRole(role) {""", 'emp code helpers')

rep("""    document.getElementById('roleEmployeeBtn').addEventListener('click', () => setRole('employee'));""",
    """    document.getElementById('empCodeSave').addEventListener('click', async function () {
      const v = document.getElementById('empCodeInput').value.trim();
      if (v.length < 4) { showToast('الكود لازم 4 أرقام على الأقل'); return; }
      if (await setEmpCode(v, false)) { showToast('تم حفظ الكود'); closeModal('empCodeModal'); }
    });
    document.getElementById('empCodeToggle').addEventListener('click', async function () {
      if (!codeEmpId) return;
      const c = empCodeInfo(codeEmpId);
      if (!c) { showToast('مفيش كود أصلاً'); return; }
      if (await setEmpCode(null, !c.disabled)) { showToast(c.disabled ? 'تم تشغيل الكود' : 'تم إيقاف الكود'); openEmpCode(codeEmpId); }
    });
    document.getElementById('empCodeClear').addEventListener('click', async function () {
      if (!codeEmpId) return;
      if (await setEmpCode(null, null)) { showToast('تم مسح الكود'); openEmpCode(codeEmpId); }
    });
    document.getElementById('sharedCodeBtn').addEventListener('click', async function () {
      try {
        const on = state.staffCodeOn === false;
        const r = await apiRpc('app_shared_code', { p_team: TEAM_ID, p_code: sessionCode, p_on: on });
        if (r && r.ok === true) { state.staffCodeOn = r.staffCodeOn !== false; renderAll(); showToast(state.staffCodeOn ? 'الكود المشترك شغال' : 'الكود المشترك مقفول'); }
      } catch (e) { showToast('مفيش نت — جرّب تاني'); }
    });
    document.getElementById('roleEmployeeBtn').addEventListener('click', () => setRole('employee'));""", 'emp code handlers')

rep("""      if (state.activeTab === 'overview') renderChart();
      geoRender();""", """      if (state.activeTab === 'overview') renderChart();
      const scb = document.getElementById('sharedCodeBtn');
      if (scb) {
        scb.textContent = state.staffCodeOn === false ? 'مقفول — اضغط للتشغيل' : 'شغال — اضغط للإيقاف';
        scb.className = 'px-3 py-1.5 rounded-xl text-[11px] font-extrabold border shrink-0 ' + (state.staffCodeOn === false ? 'border-rose-200 bg-rose-50 text-rose-700' : 'border-emerald-200 bg-emerald-50 text-emerald-700');
      }
      const scBar = document.getElementById('sharedCodeBar');
      if (scBar) scBar.classList.toggle('hidden', sessionRole !== 'manager');
      geoRender();""", 'shared code bar render')


BUILD_ID = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
out = out.replace('__BUILD__', BUILD_ID)
rep("""        <span id="roleNoticeText"><strong>وضع المدير مفعّل:</strong> يمكنك تعديل الحضور، تغيير الجدول الأسبوعي، إضافة موظفين، والموافقة على طلبات الإجازات.</span>""",
"""        <span id="roleNoticeText"><strong>وضع المدير مفعّل:</strong> يمكنك تعديل الحضور، تغيير الجدول الأسبوعي، إضافة موظفين، والموافقة على طلبات الإجازات.</span>
        <span id="buildStampTop" class="shrink-0 px-2 py-0.5 rounded-md bg-white/70 border border-indigo-200 text-[10px] font-bold text-indigo-700 dir-ltr">—</span>""", 'header build badge')

# ---- 28 Dec: هوية الجهاز (قفل لكل جهاز لوحده) ----
rep("""    async function apiRpc(fn, body) {
      const res = await fetch(""",
"""    function deviceId() {
      try {
        let d = localStorage.getItem('dev_id_v1');
        if (!d || d.length < 8) {
          d = 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
          localStorage.setItem('dev_id_v1', d);
        }
        return d;
      } catch (e) { return 'd-nostore'; }
    }

    async function apiRpc(fn, body) {
      // كل نداء بكود بياخد هوية الجهاز: القفل بقى للجهاز اللي بيغلط مش للفريق كله
      if (body && body.p_code && !body.p_device) body.p_device = deviceId();
      const res = await fetch(""", 'apiRpc: device id')

# ---- 28 Dec: حماية الأكواد (قفل بعد محاولات غلط + 6 أرقام للأكواد الشخصية) ----
rep("""        localStorage.removeItem(CODE_KEY);
        showAuth('الكود مش صح — جرّب تاني');""",
"""        localStorage.removeItem(CODE_KEY);
        showAuth(res && res.error === 'locked' ? LOCK_MSG : 'الكود مش صح — جرّب تاني');""", 'boot: locked message')

rep("""        if (!res || res.ok !== true) { showAuth('الكود مش صح — جرّب تاني'); return; }""",
"""        if (!res || res.ok !== true) { showAuth(res && res.error === 'locked' ? LOCK_MSG : 'الكود مش صح — جرّب تاني'); return; }""", 'login: locked message')

rep("""        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: sessionCode });
        if (!res || res.ok !== true) return;""",
"""        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: sessionCode });
        if (!res || res.ok !== true) {
          // الكود بقى غلط (اتغير أو الكود الشخصي اتوقف): نوقف السؤال ونرجّع شاشة الدخول
          if (res && res.error === 'bad_code') logout('الكود مش صح — ادخل الكود تاني.');
          return;
        }""", 'poll: stop on bad_code')

rep("""          else if (res && res.error === 'bad_code') showToast('الكود اتغير — سجّل الدخول تاني');""",
"""          else if (res && res.error === 'bad_code') showToast('الكود اتغير — سجّل الدخول تاني');
          else if (res && res.error === 'locked') showToast(LOCK_MSG);""", 'patch: locked toast')

rep("""    function logout() {""", """    function logout(msg) {""", 'logout: message arg')

rep("""      showAuth('اتقفلت الجلسة على الجهاز ده — ادخل الكود تاني.');""",
"""      showAuth(msg || 'اتقفلت الجلسة على الجهاز ده — ادخل الكود تاني.');""", 'logout: custom message')

rep("""    document.getElementById('logoutBtn').addEventListener('click', logout);""",
"""    document.getElementById('logoutBtn').addEventListener('click', function () { logout(); });""", 'logout: no event arg')

rep("""    let codeEmpId = null;""",
"""    let codeEmpId = null;
    const LOCK_MSG = 'محاولات غلط كتير على الكود — استنى دقيقة وجرّب تاني';""", 'lock message const')

rep("""      if (v.length < 4) { showToast('الكود لازم 4 أرقام على الأقل'); return; }""",
"""      if (!/^[0-9]+$/.test(v)) { showToast('الكود أرقام بس'); return; }
      if (v.length < 6) { showToast('الكود لازم 6 أرقام على الأقل'); return; }""", 'emp code: 6 digits')

rep("""<input id="empCodeInput" type="text" inputmode="numeric" placeholder="كود من 4 أرقام على الأقل" class=""", """<input id="empCodeInput" type="text" inputmode="numeric" placeholder="كود من 6 أرقام على الأقل" class=""", 'emp code: placeholder')

rep("""        if (!r || r.ok !== true) { showToast('مش عارف أحفظ الكود'); return false; }""",
"""        if (!r || r.ok !== true) {
          const e = r && r.error;
          showToast(e === 'code_short' ? 'الكود لازم 6 أرقام على الأقل' : e === 'code_digits' ? 'الكود أرقام بس' : e === 'locked' ? LOCK_MSG : 'مش عارف أحفظ الكود');
          return false;
        }""", 'emp code: server errors')

rep("""      if (!c) return 'مفيش كود شخصي';
      return c.disabled ? 'الكود موقوف' : 'كود شخصي شغال';""",
"""      if (!c) return 'مفيش كود شخصي';
      if (c.disabled) return 'الكود موقوف';
      if (c.len && c.len < 6) return 'كود شخصي شغال — قصير، يفضّل تغييره لـ 6 أرقام';
      return 'كود شخصي شغال';""", 'emp code: short label')

rep("""${empCodeInfo(emp.id) ? (empCodeInfo(emp.id).disabled ? 'text-rose-600' : 'text-emerald-700') : 'text-slate-400'}""",
"""${empCodeInfo(emp.id) ? (empCodeInfo(emp.id).disabled ? 'text-rose-600' : (empCodeInfo(emp.id).len && empCodeInfo(emp.id).len < 6 ? 'text-amber-600' : 'text-emerald-700')) : 'text-slate-400'}""", 'emp code: short colour')

rep("""      document.getElementById('empCodeState').textContent = c ? (c.disabled ? 'الكود متسجل وموقوف دلوقتي' : 'الكود متسجل وشغال') : 'مفيش كود شخصي لسه';""",
"""      document.getElementById('empCodeState').textContent = c ? ((c.disabled ? 'الكود متسجل وموقوف دلوقتي' : 'الكود متسجل وشغال') + (c.len ? ' — ' + c.len + ' أرقام' : '')) : 'مفيش كود شخصي لسه';""", 'emp code: show length')

rep("""          } else {
            geoSetLine('مش قادرين نسجل الحضور دلوقتي — قول للمدير يسجله.');""",
"""          } else if (r && r.error === 'locked') {
            geoSetLine('محاولات غلط كتير على الكود — استنى دقيقة وجرّب تاني.');
          } else {
            geoSetLine('مش قادرين نسجل الحضور دلوقتي — قول للمدير يسجله.');""", 'geo: locked message')

# ---- 28 Dec: حضور النهارده + جوه النطاق دلوقتي (نبضة من التطبيق المفتوح) ----
rep("""      </div>

      <!-- Chart + Quick Status -->""",
"""      </div>

      <!-- سجّلوا حضور النهارده + جوه النطاق دلوقتي -->
      <div id="presenceCard" class="hidden bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs font-bold text-slate-500">سجّلوا حضور النهارده</span>
          <span id="presTodayLine" class="text-xs font-extrabold text-slate-900">— من —</span>
        </div>
        <button type="button" id="presenceBtn" class="mt-2 w-full flex items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2">
          <span class="text-xs font-extrabold text-emerald-800">جوه الفندق دلوقتي: <span id="presInsideLine">— من —</span></span>
          <span class="text-[10px] font-bold text-emerald-700 underline">اعرف مين</span>
        </button>
        <div class="text-[10px] text-slate-400 mt-1.5 leading-relaxed">الرقم ده بيعد الموبايلات اللي التطبيق فاتح عليها دلوقتي وبعتت نبضة من أقل من 5 دقايق. مفيش أي إحداثيات بتتخزن.</div>
      </div>

      <!-- Chart + Quick Status -->""", 'overview: presence card')

rep("""  <div id="empCodeModal" class=""",
"""  <div id="presenceModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-5 shadow-xl fade-in">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-base font-extrabold text-slate-900">جوه الفندق دلوقتي</h3>
        <button type="button" data-close-modal="presenceModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <div id="presenceList" class="space-y-2 text-xs"></div>
      <p class="text-[10px] text-slate-400 mt-3 leading-relaxed">اللي مش في القايمة يا إما بره النطاق، يا إما التطبيق مقفول على موبايله، يا إما آخر نبضة بقالها أكتر من 5 دقايق.</p>
    </div>
  </div>
  <div id="empCodeModal" class=""", 'presence modal')

rep("""    const LOCK_MSG = 'محاولات غلط كتير على الكود — استنى دقيقة وجرّب تاني';""",
"""    const LOCK_MSG = 'محاولات غلط كتير على الكود — استنى دقيقة وجرّب تاني';

    // ====== جوه النطاق دلوقتي: نبضة كل 3 دقايق والتطبيق مفتوح ======
    const PRESENCE_FRESH_SEC = 300;
    const PRESENCE_BEAT_MS = 3 * 60 * 1000;
    let presenceTimer = null;

    function presenceFresh() {
      return (state.presence || []).filter(function (p) { return typeof p.age === 'number' && p.age <= PRESENCE_FRESH_SEC; });
    }
    function presenceInside() {
      return presenceFresh().filter(function (p) { return p.inside; });
    }
    function renderPresence() {
      const card = document.getElementById('presenceCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      if (!isMgr) return;
      const total = state.employees.length;
      const t = isoDate();
      const present = state.employees.filter(function (e) { return (e.att || {})[t] === 'present'; }).length;
      document.getElementById('presTodayLine').textContent = present + ' من ' + total;
      document.getElementById('presInsideLine').textContent = presenceInside().length + ' من ' + total;
    }
    function renderPresenceList() {
      const box = document.getElementById('presenceList');
      if (!box) return;
      const rows = presenceInside();
      if (!rows.length) { box.innerHTML = '<div class="text-slate-500 font-bold">مفيش حد جوه النطاق دلوقتي.</div>'; return; }
      box.innerHTML = rows.map(function (p) {
        const emp = getEmp(p.id);
        const mins = Math.max(0, Math.round((p.age || 0) / 60));
        const when = mins < 1 ? 'آخر نبضة دلوقتي' : ('آخر نبضة من ' + mins + ' دقيقة');
        return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2"><span class="font-extrabold text-slate-800">' + (emp ? emp.name : p.id) + '</span><span class="text-[10px] text-slate-400 font-bold">' + when + '</span></div>';
      }).join('');
    }
    function presenceSend(inside) {
      if (!sessionCode || sessionRole === 'manager') return;
      const emp = sessionEmp || geoWhoId();
      if (!emp) return;
      apiRpc('app_presence', { p_team: TEAM_ID, p_code: sessionCode, p_emp: emp, p_inside: !!inside }).catch(function () {});
    }
    function presenceRead() {
      if (!sessionCode || sessionRole === 'manager') return;
      if (document.hidden) return;
      if (!navigator.geolocation) return;
      if (geoLoad(GEO_PERM_KEY) === 'denied') return;
      navigator.geolocation.getCurrentPosition(function (pos) {
        presenceSend(geoMeters(pos.coords.latitude, pos.coords.longitude, GEO_LAT, GEO_LNG) <= GEO_RADIUS);
      }, function () {}, { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
    }
    function presenceStart() {
      presenceStop();
      if (sessionRole === 'manager' || document.hidden) return;
      presenceRead();
      presenceTimer = setInterval(presenceRead, PRESENCE_BEAT_MS);
    }
    function presenceStop() {
      if (presenceTimer) { clearInterval(presenceTimer); presenceTimer = null; }
    }
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) presenceStop(); else presenceStart();
    });
    document.getElementById('presenceBtn').addEventListener('click', function () { renderPresenceList(); openModal('presenceModal'); });""", 'presence js')

rep("""      geoRender();""", """      geoRender();
      renderPresence();""", 'renderAll: presence')

rep("""          state.empCodes = (res.data && res.data.emp_codes) || null;""",
"""          state.empCodes = (res.data && res.data.emp_codes) || null;
          state.presence = (res.data && res.data.presence) || null;""", 'poll: presence')

rep("""      loadPhotos();
      setTab(state.activeTab || 'overview');""",
"""      loadPhotos();
      presenceStart();
      setTab(state.activeTab || 'overview');""", 'enterApp: presence start')

rep("""    function logout(msg) {
      sessionCode = '';""", """    function logout(msg) {
      presenceStop();
      sessionCode = '';""", 'logout: presence stop')

# ---- 28 Dec: سجل الدخول (للمدير بس) ----
rep("""      <!-- Chart + Quick Status -->""",
"""      <!-- الدخول: مين فتح التطبيق بالكود واختار اسمه -->
      <div id="loginCard" class="hidden bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs font-bold text-slate-500">دخلوا النهارده</span>
          <span id="loginTodayLine" class="text-xs font-extrabold text-slate-900">— من —</span>
        </div>
        <button type="button" id="loginBtn" class="mt-2 w-full flex items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2">
          <span class="text-xs font-extrabold text-indigo-800">دخلوا الأسبوع ده: <span id="loginWeekLine">— من —</span></span>
          <span class="text-[10px] font-bold text-indigo-700 underline">اعرف مين</span>
        </button>
        <div id="loginFlags" class="hidden mt-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] font-bold text-amber-800 leading-relaxed"></div>
        <div class="text-[10px] text-slate-400 mt-1.5 leading-relaxed">بيتسجل وقت الدخول بالكود واسم صاحبه — للمتابعة بس، مش بيمنع حد.</div>
      </div>

      <!-- Chart + Quick Status -->""", 'overview: login card')

rep("""  <div id="presenceModal" """,
"""  <div id="loginModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-5 shadow-xl fade-in">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-base font-extrabold text-slate-900">الدخول</h3>
        <button type="button" data-close-modal="loginModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <div id="loginList" class="space-y-2 text-xs max-h-[60vh] overflow-y-auto"></div>
      <p class="text-[10px] text-slate-400 mt-3 leading-relaxed">الدخول بيتسجل لما حد يفتح التطبيق بالكود ويختار اسمه. اللي مش في القايمة يا إما فتح من غير ما يختار اسم، يا إما لسه مدخلش.</p>
    </div>
  </div>
  <div id="presenceModal" """, 'login modal')

rep("""    document.getElementById('presenceBtn').addEventListener('click', function () { renderPresenceList(); openModal('presenceModal'); });""",
"""    document.getElementById('presenceBtn').addEventListener('click', function () { renderPresenceList(); openModal('presenceModal'); });

    // ====== سجل الدخول ======
    function loginRows(kind) {
      const L = state.logins || {};
      return (kind === 'week' ? L.week : L.today) || [];
    }
    function empNameOf(id) { const e = getEmp(id); return e ? e.name : id; }
    function fmtClock(ts) {
      if (!ts) return '';
      try { return new Date(ts).toLocaleTimeString('ar-EG', { hour: '2-digit', minute: '2-digit' }); } catch (e) { return ''; }
    }
    function loginFlags() {
      const rows = loginRows('today');
      const total = state.employees.length;
      const dev = {};
      rows.forEach(function (r) {
        (r.devices || []).forEach(function (d) {
          if (!dev[d]) dev[d] = [];
          if (dev[d].indexOf(r.id) < 0) dev[d].push(r.id);
        });
      });
      const out = [];
      const devs = Object.keys(dev);
      if (devs.length > total) out.push('أجهزة أكتر من عدد الفريق النهارده: ' + devs.length + ' جهاز على ' + total + ' موظف');
      devs.forEach(function (d) {
        if (dev[d].length > 1) out.push('جهاز واحد دخل باسم ' + dev[d].map(empNameOf).join(' و '));
      });
      rows.forEach(function (r) {
        const n = (r.devices || []).length;
        if (n > 1) out.push(empNameOf(r.id) + ' دخل من ' + n + ' أجهزة النهارده');
      });
      return out;
    }
    function renderLogins() {
      const card = document.getElementById('loginCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      if (!isMgr) return;
      const total = state.employees.length;
      document.getElementById('loginTodayLine').textContent = loginRows('today').length + ' من ' + total;
      document.getElementById('loginWeekLine').textContent = loginRows('week').length + ' من ' + total;
      const flags = loginFlags();
      const box = document.getElementById('loginFlags');
      box.classList.toggle('hidden', !flags.length);
      box.innerHTML = flags.map(function (f) { return '• ' + f; }).join('<br>');
    }
    function loginRowHTML(r, withTime) {
      const n = r.n || 1;
      const devs = (r.devices || []).length;
      const tail = withTime ? (n + ' مرة · آخر دخول ' + fmtClock(r.last) + ' · ' + devs + ' جهاز') : (n + ' مرة · ' + devs + ' جهاز');
      return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2"><span class="font-extrabold text-slate-800">' + empNameOf(r.id) + '</span><span class="text-[10px] text-slate-500 font-bold">' + tail + '</span></div>';
    }
    function renderLoginList() {
      const box = document.getElementById('loginList');
      if (!box) return;
      const rows = loginRows('today');
      const week = loginRows('week');
      const head = '<div class="text-[11px] font-extrabold text-slate-700">النهارده (' + rows.length + ')</div>';
      const body = rows.length ? rows.map(function (r) { return loginRowHTML(r, true); }).join('') : '<div class="text-slate-500 font-bold">محدش دخل النهارده لسه.</div>';
      const weekHead = '<div class="text-[11px] font-extrabold text-slate-700 pt-1">الأسبوع ده (' + week.length + ')</div>';
      const weekBody = week.length ? week.map(function (r) { return loginRowHTML(r, false); }).join('') : '<div class="text-slate-500 font-bold">مفيش دخول الأسبوع ده.</div>';
      const flags = loginFlags();
      const flagBox = flags.length ? '<div class="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] font-bold text-amber-800 leading-relaxed">' + flags.map(function (f) { return '• ' + f; }).join('<br>') + '</div>' : '';
      box.innerHTML = head + body + weekHead + weekBody + flagBox;
    }
    function loginLogFor(empId) {
      if (!sessionCode || !empId || sessionRole === 'manager') return;
      apiRpc('app_login_log', { p_team: TEAM_ID, p_code: sessionCode, p_emp: empId }).catch(function () {});
    }
    document.getElementById('loginBtn').addEventListener('click', function () { renderLoginList(); openModal('loginModal'); });""", 'login js')

rep("""      renderPresence();""", """      renderPresence();
      renderLogins();""", 'renderAll: logins')

rep("""          state.presence = (res.data && res.data.presence) || null;""",
"""          state.presence = (res.data && res.data.presence) || null;
          state.logins = (res.data && res.data.logins) || null;""", 'poll: logins')

rep("""      presenceStart();""",
"""      presenceStart();
      if (sessionRole === 'emp' && sessionEmp) loginLogFor(sessionEmp);
      else if (sessionRole === 'staff') { const picked = geoWhoId(); if (picked) loginLogFor(picked); }""", 'enterApp: login log')

rep("""    document.getElementById('geoWho').addEventListener('change', function () {
      geoStore(GEO_WHO_KEY, this.value || null);
      geoMsg = '';
      geoMaybe();
    });""",
"""    document.getElementById('geoWho').addEventListener('change', function () {
      geoStore(GEO_WHO_KEY, this.value || null);
      geoMsg = '';
      loginLogFor(this.value);
      geoMaybe();
    });""", 'geoWho: login log')

# ---- 28 Dec: «النهارده» بتوقيت القاهرة + اليوم بيتقلب لوحده ----
rep("""    function isoDate(d) {
      d = d || new Date();
      return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    }""",
"""    // التاريخ دايمًا بتوقيت القاهرة — مش بتوقيت الموبايل، ولو ساعة الجهاز أو توقيتها غلط
    function cairoToday(d) {
      d = d || new Date();
      try {
        return new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit' }).format(d);
      } catch (e) {
        return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
      }
    }
    function isoDate(d) { return cairoToday(d); }
    function cairoYear() { return Number(isoDate().slice(0, 4)); }
    function cairoLabel(opts) {
      try { return new Intl.DateTimeFormat('ar-EG', Object.assign({ timeZone: 'Africa/Cairo' }, opts)).format(new Date()); }
      catch (e) { return new Date().toLocaleDateString('ar-EG', opts); }
    }
    let daySeen = cairoToday();
    function refreshDateLabels() {
      try {
        const a = document.getElementById('todayDateLabel');
        if (a) a.textContent = cairoLabel({ weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
        const b = document.getElementById('attTodayLabel');
        if (b) b.textContent = cairoLabel({ weekday: 'long', day: 'numeric', month: 'long' });
      } catch (e) {}
    }
    // لو اليوم اتقلب واحنا فاتحين (أو التطبيق رجع من الخلفية)، نعيد الرسم على يوم القاهرة الجديد
    function maybeDayRollover() {
      refreshDateLabels();
      const t = cairoToday();
      if (t !== daySeen) {
        daySeen = t;
        if (typeof renderAll === 'function') renderAll();
        if (typeof refreshFromServer === 'function') refreshFromServer(true);
      }
    }""", 'isoDate: cairo + rollover')

rep("""    function todayIdx() { return (new Date().getDay() + 1) % 7; }""",
"""    function todayIdx() { return (new Date(isoDate() + 'T12:00:00Z').getUTCDay() + 1) % 7; }""", 'todayIdx: cairo weekday')

rep("""      document.getElementById('todayDateLabel').textContent = new Date().toLocaleDateString('ar-EG', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
      const attLbl = document.getElementById('attTodayLabel');
      if (attLbl) attLbl.textContent = new Date().toLocaleDateString('ar-EG', { weekday: 'long', day: 'numeric', month: 'long' });""",
"""      refreshDateLabels();""", 'date labels: cairo')

rep("""    const todayStr = new Date().toISOString().slice(0, 10);""",
"""    const todayStr = isoDate();""", 'leave defaults: cairo today')

rep("""        if (typing || modalOpen()) return;
        refreshFromServer(true);""",
"""        if (typing || modalOpen()) return;
        maybeDayRollover();
        refreshFromServer(true);""", 'poll: day rollover')

rep("""    document.addEventListener('visibilitychange', function () { if (!document.hidden) checkFreshBuild(); });""",
"""    document.addEventListener('visibilitychange', function () { if (!document.hidden) { checkFreshBuild(); maybeDayRollover(); } });""", 'visible: day rollover')

rep("""      window.addEventListener('focus', function () { if (!modalOpen()) refreshFromServer(true); });""",
"""      window.addEventListener('focus', function () { maybeDayRollover(); if (!modalOpen()) refreshFromServer(true); });""", 'focus: day rollover')

rep("""      renderLogins();""", """      renderLogins();
      refreshDateLabels();""", 'renderAll: date labels')

rep("""      const yearStr = String(new Date().getFullYear());""",
"""      const yearStr = String(cairoYear());""", 'annual dates: cairo year')

rep("""    function yearStartMs() { return Math.max(Date.parse(new Date().getFullYear() + '-01-01T00:00:00Z'), Date.parse(LEAVE_COUNT_START + 'T00:00:00Z')); }
    function yearEndMs() { return Date.parse(new Date().getFullYear() + '-12-31T00:00:00Z'); }""",
"""    function yearStartMs() { return Math.max(Date.parse(cairoYear() + '-01-01T00:00:00Z'), Date.parse(LEAVE_COUNT_START + 'T00:00:00Z')); }
    function yearEndMs() { return Date.parse(cairoYear() + '-12-31T00:00:00Z'); }""", 'year helpers: cairo year')

rep("""      const y = String(Math.max(new Date().getFullYear(), Number(WORK_COUNT_START.slice(0, 4))));""",
"""      const y = String(Math.max(cairoYear(), Number(WORK_COUNT_START.slice(0, 4))));""", 'work days: cairo year')

# ---- 28 Dec: كل أرقام «نظرة عامة» من نفس المصدر (displayStatus) ----
rep("""      else if (emp.status && emp.status !== 'none' && (!emp.statusDate || emp.statusDate === t)) raw = emp.status;""",
"""      // الحالة القديمة (من غير تاريخ) مش «النهارده»: بناخدها بس لو تاريخها هو تاريخ النهارده
      else if (emp.status && emp.status !== 'none' && emp.statusDate === t) raw = emp.status;""", 'displayStatus: no stale legacy')

rep("""    function renderKPIs() {
      const total = state.employees.length;
      const present = state.employees.filter(e => displayStatus(e) === 'present').length;""",
"""    // مصدر واحد لعدد «شغل النهارده» — الكروت والبلوكات كلها بتقرا من هنا
    function presentTodayCount() {
      return state.employees.filter(function (e) { return displayStatus(e) === 'present'; }).length;
    }

    function renderKPIs() {
      const total = state.employees.length;
      const present = presentTodayCount();""", 'renderKPIs: shared present count')

rep("""      const present = state.employees.filter(function (e) { return (e.att || {})[t] === 'present'; }).length;
      document.getElementById('presTodayLine').textContent = present + ' من ' + total;""",
"""      const present = presentTodayCount();
      document.getElementById('presTodayLine').textContent = present + ' من ' + total;""", 'presence card: shared present count')

# ---- 28 Dec: التنقل بين أيام الحضور ----
rep("""    function setAtt(emp, status) {
      const t = isoDate();
      attOf(emp)[t] = status;
      emp.status = status;
      emp.statusDate = t;
    }""",
"""    // اليوم اللي شاشة الحضور بتعرضه — بيتغير بالسهم أو بالتاريخ
    let attDate = isoDate();
    function statusOn(emp, dateStr) {
      if (!dateStr || dateStr === isoDate()) return displayStatus(emp);
      const raw = (emp.att || {})[dateStr] || 'none';
      return (raw === 'absent' || raw === 'late') ? 'none' : raw;
    }
    function setAttOn(emp, status, dateStr) {
      const t = dateStr || isoDate();
      attOf(emp)[t] = status;
      if (t === isoDate()) { emp.status = status; emp.statusDate = t; }
    }
    function setAtt(emp, status) { setAttOn(emp, status, isoDate()); }

    function attDateLabel(iso) {
      try {
        return new Intl.DateTimeFormat('ar-EG', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(iso + 'T12:00:00Z'));
      } catch (e) { return iso; }
    }
    function shiftAttDate(delta) {
      const d = new Date(attDate + 'T12:00:00Z');
      d.setUTCDate(d.getUTCDate() + delta);
      const iso = d.toISOString().slice(0, 10);
      if (iso > isoDate()) return;
      attDate = iso;
      renderAttDateBar();
      renderAttendanceTable();
    }
    function setAttDate(iso) {
      if (!iso) return;
      attDate = iso > isoDate() ? isoDate() : iso;
      renderAttDateBar();
      renderAttendanceTable();
    }
    function renderAttDateBar() {
      const today = isoDate();
      const isToday = attDate === today;
      const lbl = document.getElementById('attViewDate');
      if (lbl) lbl.textContent = attDateLabel(attDate);
      const hint = document.getElementById('attViewHint');
      if (hint) hint.textContent = isToday ? 'النهارده' : 'يوم سابق — مش النهارده';
      const pick = document.getElementById('attDatePick');
      if (pick) { pick.value = attDate; pick.max = today; }
      const next = document.getElementById('attNextDay');
      if (next) { next.disabled = attDate >= today; next.classList.toggle('opacity-40', attDate >= today); }
      const warn = document.getElementById('attNotToday');
      if (warn) {
        warn.classList.toggle('hidden', isToday);
        warn.textContent = isToday ? '' : ('بتعدّل يوم ' + attDateLabel(attDate) + ' — أي علامة بتتحفظ على اليوم ده، مش النهارده');
      }
      const attLbl = document.getElementById('attTodayLabel');
      if (attLbl) attLbl.textContent = attDateLabel(attDate);
    }""", 'attDate: helpers')

rep("""      <div class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">""",
"""      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <button id="attPrevDay" type="button" class="px-2.5 py-1.5 rounded-xl border border-slate-200 text-[11px] font-extrabold text-slate-700 hover:bg-slate-50">‹ اليوم اللي قبله</button>
          <div class="text-center flex-1 min-w-0">
            <div id="attViewDate" class="text-xs sm:text-sm font-extrabold text-slate-900 truncate">—</div>
            <div id="attViewHint" class="text-[10px] font-bold text-slate-400">—</div>
          </div>
          <button id="attNextDay" type="button" class="px-2.5 py-1.5 rounded-xl border border-slate-200 text-[11px] font-extrabold text-slate-700 hover:bg-slate-50">اليوم اللي بعده ›</button>
        </div>
        <div class="flex items-center gap-2 mt-2">
          <input id="attDatePick" type="date" class="flex-1 px-2 py-1.5 rounded-xl border border-slate-200 text-xs font-bold">
          <button id="attTodayBtn" type="button" class="px-3 py-1.5 rounded-xl bg-indigo-50 border border-indigo-200 text-indigo-700 text-[11px] font-extrabold shrink-0">النهارده</button>
        </div>
        <div id="attNotToday" class="hidden mt-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-[11px] font-extrabold text-amber-800 leading-relaxed">—</div>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">""", 'attendance: date bar')

rep("""        if (st !== 'all' && displayStatus(emp) !== st) return false;""",
"""        if (st !== 'all' && statusOn(emp, attDate) !== st) return false;""", 'att table: filter by view date')

rep("""        const idx = state.employees.findIndex(e => e.id === emp.id);
        const meta = STATUS_META[displayStatus(emp)] || STATUS_META.none;""",
"""        const idx = state.employees.findIndex(e => e.id === emp.id);
        const vStat = statusOn(emp, attDate);
        const meta = STATUS_META[vStat] || STATUS_META.none;""", 'att table: view status')

rep("""                  class="px-2 py-1 rounded-lg text-[11px] font-bold border transition ${displayStatus(emp) === k ? STATUS_META[k].badge + ' ring-1 ring-current' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-50'}">""",
"""                  class="px-2 py-1 rounded-lg text-[11px] font-bold border transition ${vStat === k ? STATUS_META[k].badge + ' ring-1 ring-current' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-50'}">""", 'att table: button state')

rep("""              ${displayStatus(emp) !== 'none' ? `<span class="block text-[9px] font-bold ${((emp.attSrc || {})[isoDate()] === 'geo') ? 'text-sky-600' : 'text-slate-400'} mt-1">${((emp.attSrc || {})[isoDate()] === 'geo') ? 'من الموقع' : 'بالإيد'}</span>` : ''}""",
"""              ${vStat !== 'none' ? `<span class="block text-[9px] font-bold ${((emp.attSrc || {})[attDate] === 'geo') ? 'text-sky-600' : (((emp.attSrc || {})[attDate] === 'geo-late') ? 'text-amber-700' : 'text-slate-400')} mt-1">${((emp.attSrc || {})[attDate] === 'geo') ? 'من الموقع' : (((emp.attSrc || {})[attDate] === 'geo-late') ? 'من الموقع — اتسجل متأخر' : 'بالإيد')}</span>` : ''}""", 'att table: source tag for view date')

rep("""          const st = statusBtn.dataset.setStatus;
          setAtt(emp, st);
          attSrcOf(emp)[isoDate()] = 'manual';
          emp.checkIn = (st === 'present') ? getNowTime() : '—';""",
"""          const st = statusBtn.dataset.setStatus;
          const onDay = attDate;
          setAttOn(emp, st, onDay);
          attSrcOf(emp)[onDay] = 'manual';
          if (onDay === isoDate()) emp.checkIn = (st === 'present') ? getNowTime() : '—';""", 'status click: view date')

rep("""          let msg = `تم تحديث حالة ${emp.name} إلى ${STATUS_META[st].label}`;""",
"""          let msg = `تم تحديث حالة ${emp.name} إلى ${STATUS_META[st].label}` + (onDay === isoDate() ? '' : ` — يوم ${attDateLabel(onDay)}`);""", 'status toast: date')

rep("""    document.getElementById('markAllPresentBtn').addEventListener('click', () => {
      if (state.role !== 'manager') return;
      const now = getNowTime();
      state.employees.forEach(e => {
        const cur = displayStatus(e);
        if (cur !== 'leave' && cur !== 'off') {
          setAtt(e, 'present');
          e.checkIn = now;
        }
      });
      saveState();
      renderAll();
      showToast('تم تحضير جميع الموظفين المتاحين');""",
"""    document.getElementById('attPrevDay').addEventListener('click', function () { shiftAttDate(-1); });
    document.getElementById('attNextDay').addEventListener('click', function () { shiftAttDate(1); });
    document.getElementById('attDatePick').addEventListener('change', function () { setAttDate(this.value); });
    document.getElementById('attTodayBtn').addEventListener('click', function () { setAttDate(isoDate()); });

    document.getElementById('markAllPresentBtn').addEventListener('click', () => {
      if (state.role !== 'manager') return;
      const now = getNowTime();
      const onDay = attDate;
      state.employees.forEach(e => {
        const cur = statusOn(e, onDay);
        if (cur !== 'leave' && cur !== 'off') {
          setAttOn(e, 'present', onDay);
          if (onDay === isoDate()) e.checkIn = now;
        }
      });
      saveState();
      renderAll();
      showToast(onDay === isoDate() ? 'تم تحضير جميع الموظفين المتاحين' : ('تم تحضير الكل على يوم ' + attDateLabel(onDay)));""", 'mark all: view date')

rep("""      if (t !== daySeen) {
        daySeen = t;""",
"""      if (t !== daySeen) {
        if (attDate === daySeen) attDate = t;
        daySeen = t;""", 'rollover: keep following today')

rep("""      renderLogins();
      refreshDateLabels();""", """      renderLogins();
      refreshDateLabels();
      renderAttDateBar();""", 'renderAll: attendance date bar')

# ---- 28 Dec: قوايم «جوه النطاق» و«الدخول» بأسماء وحالة لكل واحد ----
rep("""    function renderPresenceList() {
      const box = document.getElementById('presenceList');
      if (!box) return;
      const rows = presenceInside();
      if (!rows.length) { box.innerHTML = '<div class="text-slate-500 font-bold">مفيش حد جوه النطاق دلوقتي.</div>'; return; }
      box.innerHTML = rows.map(function (p) {
        const emp = getEmp(p.id);
        const mins = Math.max(0, Math.round((p.age || 0) / 60));
        const when = mins < 1 ? 'آخر نبضة دلوقتي' : ('آخر نبضة من ' + mins + ' دقيقة');
        return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2"><span class="font-extrabold text-slate-800">' + (emp ? emp.name : p.id) + '</span><span class="text-[10px] text-slate-400 font-bold">' + when + '</span></div>';
      }).join('');
    }""",
"""    function presenceById() {
      const m = {};
      (state.presence || []).forEach(function (p) { m[p.id] = p; });
      return m;
    }
    function locStateOf(id) {
      const p = presenceById()[id];
      if (!p || typeof p.age !== 'number' || p.age > PRESENCE_FRESH_SEC) return 'unknown';
      return p.inside ? 'inside' : 'outside';
    }
    function locWordOf(id) {
      const s = locStateOf(id);
      return s === 'inside' ? 'جوه' : (s === 'outside' ? 'بره النطاق' : 'مجهول');
    }
    function locPillHTML(id) {
      const s = locStateOf(id);
      const cls = s === 'inside' ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
        : (s === 'outside' ? 'bg-rose-50 text-rose-700 border-rose-200'
        : 'bg-slate-100 text-slate-500 border-slate-200');
      return '<span class="px-2 py-0.5 rounded-full border text-[10px] font-extrabold shrink-0 ' + cls + '">' + locWordOf(id) + '</span>';
    }
    // اللي جوه النطاق، وبعدهم اللي بره، وبعدهم أي حد فتح التطبيق النهارده من غير نبضة
    function presenceListIds() {
      const seen = {};
      const out = [];
      presenceFresh().forEach(function (p) { if (!seen[p.id]) { seen[p.id] = 1; out.push(p.id); } });
      loginRows('today').forEach(function (r) { if (!seen[r.id]) { seen[r.id] = 1; out.push(r.id); } });
      const rank = { inside: 0, outside: 1, unknown: 2 };
      return out.sort(function (a, b) { return rank[locStateOf(a)] - rank[locStateOf(b)]; });
    }
    function renderPresenceList() {
      const box = document.getElementById('presenceList');
      if (!box) return;
      const ids = presenceListIds();
      if (!ids.length) {
        box.innerHTML = '<div class="text-slate-500 font-bold leading-relaxed">مفيش حد فتح التطبيق النهارده لسه. العدد ده بيتحسب من الموبايلات اللي التطبيق فاتح عليها وبتبعت نبضة.</div>';
        return;
      }
      box.innerHTML = ids.map(function (id) {
        const p = presenceById()[id];
        const emp = getEmp(id);
        let when = 'مفيش نبضة حديثة';
        if (p && typeof p.age === 'number' && p.age <= PRESENCE_FRESH_SEC) {
          const mins = Math.max(0, Math.round(p.age / 60));
          when = mins < 1 ? 'آخر نبضة دلوقتي' : ('آخر نبضة من ' + mins + ' دقيقة');
        }
        return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2"><span class="font-extrabold text-slate-800 truncate">' + (emp ? emp.name : id) + '</span><span class="flex items-center gap-1.5">' + locPillHTML(id) + '<span class="text-[10px] text-slate-400 font-bold whitespace-nowrap">' + when + '</span></span></div>';
      }).join('');
    }""", 'presence list: names + states')

rep("""      <p class="text-[10px] text-slate-400 mt-3 leading-relaxed">اللي مش في القايمة يا إما بره النطاق، يا إما التطبيق مقفول على موبايله، يا إما آخر نبضة بقالها أكتر من 5 دقايق.</p>""",
"""      <p class="text-[10px] text-slate-400 mt-3 leading-relaxed">جوه = نبضة من أقل من 5 دقايق وهو في النطاق · بره النطاق = نبضة حديثة من بره النطاق · مجهول = فتح التطبيق بس مفيش نبضة حديثة (مقفول أو من غير إذن الموقع).</p>""", 'presence modal: legend')

rep("""    function loginRowHTML(r, withTime) {
      const n = r.n || 1;
      const devs = (r.devices || []).length;
      const tail = withTime ? (n + ' مرة · آخر دخول ' + fmtClock(r.last) + ' · ' + devs + ' جهاز') : (n + ' مرة · ' + devs + ' جهاز');
      return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2"><span class="font-extrabold text-slate-800">' + empNameOf(r.id) + '</span><span class="text-[10px] text-slate-500 font-bold">' + tail + '</span></div>';
    }""",
"""    function loginRowHTML(r, withTime) {
      const n = r.n || 1;
      const devs = (r.devices || []).length;
      const tail = withTime ? (n + ' مرة · آخر دخول ' + fmtClock(r.last) + ' · ' + devs + ' جهاز') : (n + ' مرة · ' + devs + ' جهاز');
      return '<div class="rounded-xl border border-slate-200 px-3 py-2"><div class="flex items-center justify-between gap-2"><span class="font-extrabold text-slate-800 truncate">' + empNameOf(r.id) + '</span>' + locPillHTML(r.id) + '</div><div class="text-[10px] text-slate-500 font-bold mt-0.5">' + tail + '</div></div>';
    }""", 'login rows: location state')

rep("""      const body = rows.length ? rows.map(function (r) { return loginRowHTML(r, true); }).join('') : '<div class="text-slate-500 font-bold">محدش دخل النهارده لسه.</div>';""",
"""      const body = rows.length ? rows.map(function (r) { return loginRowHTML(r, true); }).join('') : '<div class="text-slate-500 font-bold leading-relaxed">مفيش دخول متسجل النهارده. السجل بيبدأ من البيلد ده — أول ما حد يفتح التطبيق ويختار اسمه هيظهر هنا.</div>';""", 'login list: empty today')

rep("""      const weekBody = week.length ? week.map(function (r) { return loginRowHTML(r, false); }).join('') : '<div class="text-slate-500 font-bold">مفيش دخول الأسبوع ده.</div>';""",
"""      const weekBody = week.length ? week.map(function (r) { return loginRowHTML(r, false); }).join('') : '<div class="text-slate-500 font-bold leading-relaxed">مفيش دخول متسجل الأسبوع ده لسه.</div>';""", 'login list: empty week')

# ---- 28 Dec: المدير بيدخل السجل + القوايم بجداول مش صندوق فاضي ----
rep("""    function loginLogFor(empId) {
      if (!sessionCode || !empId || sessionRole === 'manager') return;
      apiRpc('app_login_log', { p_team: TEAM_ID, p_code: sessionCode, p_emp: empId }).catch(function () {});
    }""",
"""    function loginLogFor(empId) {
      if (!sessionCode) return;
      const who = (sessionRole === 'manager') ? 'manager' : empId;
      if (!who) return;
      apiRpc('app_login_log', { p_team: TEAM_ID, p_code: sessionCode, p_emp: who }).catch(function () {});
    }""", 'login log: manager row')

rep("""      if (sessionRole === 'emp' && sessionEmp) loginLogFor(sessionEmp);
      else if (sessionRole === 'staff') { const picked = geoWhoId(); if (picked) loginLogFor(picked); }""",
"""      if (sessionRole === 'manager') loginLogFor('manager');
      else if (sessionRole === 'emp' && sessionEmp) loginLogFor(sessionEmp);
      else if (sessionRole === 'staff') { const picked = geoWhoId(); if (picked) loginLogFor(picked); }""", 'enterApp: log manager')

rep("""    function empNameOf(id) { const e = getEmp(id); return e ? e.name : id; }""",
"""    function empNameOf(id) { if (id === 'manager') return 'المدير (انت)'; const e = getEmp(id); return e ? e.name : id; }""", 'empNameOf: manager label')

rep("""    function renderPresenceList() {
      const box = document.getElementById('presenceList');
      if (!box) return;
      const ids = presenceListIds();
      if (!ids.length) {
        box.innerHTML = '<div class="text-slate-500 font-bold leading-relaxed">مفيش حد فتح التطبيق النهارده لسه. العدد ده بيتحسب من الموبايلات اللي التطبيق فاتح عليها وبتبعت نبضة.</div>';
        return;
      }
      box.innerHTML = ids.map(function (id) {
        const p = presenceById()[id];
        const emp = getEmp(id);
        let when = 'مفيش نبضة حديثة';
        if (p && typeof p.age === 'number' && p.age <= PRESENCE_FRESH_SEC) {
          const mins = Math.max(0, Math.round(p.age / 60));
          when = mins < 1 ? 'آخر نبضة دلوقتي' : ('آخر نبضة من ' + mins + ' دقيقة');
        }
        return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2"><span class="font-extrabold text-slate-800 truncate">' + (emp ? emp.name : id) + '</span><span class="flex items-center gap-1.5">' + locPillHTML(id) + '<span class="text-[10px] text-slate-400 font-bold whitespace-nowrap">' + when + '</span></span></div>';
      }).join('');
    }""",
"""    function renderPresenceList() {
      const box = document.getElementById('presenceList');
      if (!box) return;
      const head = '<div class="flex items-center justify-between px-3 text-[10px] font-extrabold text-slate-400"><span>الموظف</span><span>الحالة · آخر نبضة</span></div>';
      // القايمة دايمًا الفريق كله: جوه الأول، وبعده بره النطاق، وبعده مجهول
      const ids = [];
      const seen = {};
      function addId(id) { if (id && !seen[id]) { seen[id] = 1; ids.push(id); } }
      state.employees.forEach(function (e) { addId(e.id); });
      presenceFresh().forEach(function (p) { addId(p.id); });
      loginRows('today').forEach(function (r) { addId(r.id); });
      const rank = { inside: 0, outside: 1, unknown: 2 };
      ids.sort(function (a, b) { return rank[locStateOf(a)] - rank[locStateOf(b)]; });
      if (!ids.length) {
        box.innerHTML = head + '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2 text-slate-500 font-bold"><span>مفيش أسماء لسه</span><span class="text-[10px]">لسه مفيش فريق ولا نبضات</span></div>';
        return;
      }
      const note = (presenceFresh().length ? '' : '<div class="text-[10px] font-bold text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-1.5 leading-relaxed">محدش بعت نبضة النهارده — كل الأسماء تحت «مجهول» لحد ما حد يفتح التطبيق على موبايله.</div>');
      box.innerHTML = head + note + ids.map(function (id) {
        const p = presenceById()[id];
        let when = 'مفيش نبضة حديثة';
        if (p && typeof p.age === 'number' && p.age <= PRESENCE_FRESH_SEC) {
          const mins = Math.max(0, Math.round(p.age / 60));
          when = mins < 1 ? 'آخر نبضة دلوقتي' : ('آخر نبضة من ' + mins + ' دقيقة');
        }
        return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2"><span class="font-extrabold text-slate-800 truncate">' + empNameOf(id) + '</span><span class="flex items-center gap-1.5">' + locPillHTML(id) + '<span class="text-[10px] text-slate-400 font-bold whitespace-nowrap">' + when + '</span></span></div>';
      }).join('');
    }""", 'presence list: table + team fallback')

rep("""      const head = '<div class="text-[11px] font-extrabold text-slate-700">النهارده (' + rows.length + ')</div>';
      const body = rows.length ? rows.map(function (r) { return loginRowHTML(r, true); }).join('') : '<div class="text-slate-500 font-bold leading-relaxed">مفيش دخول متسجل النهارده. السجل بيبدأ من البيلد ده — أول ما حد يفتح التطبيق ويختار اسمه هيظهر هنا.</div>';
      const weekHead = '<div class="text-[11px] font-extrabold text-slate-700 pt-1">الأسبوع ده (' + week.length + ')</div>';
      const weekBody = week.length ? week.map(function (r) { return loginRowHTML(r, false); }).join('') : '<div class="text-slate-500 font-bold leading-relaxed">مفيش دخول متسجل الأسبوع ده لسه.</div>';""",
"""      const cols = '<div class="flex items-center justify-between px-3 text-[10px] font-extrabold text-slate-400"><span>الموظف</span><span>الحالة · الدخول</span></div>';
      const head = '<div class="text-[11px] font-extrabold text-slate-700">النهارده (' + rows.length + ')</div>' + cols;
      const body = rows.length ? rows.map(function (r) { return loginRowHTML(r, true); }).join('') : '<div class="rounded-xl border border-slate-200 px-3 py-2 text-slate-500 font-bold leading-relaxed">مفيش دخول متسجل النهارده — السجل بيبدأ من البيلد ده، وأول ما حد يفتح التطبيق ويختار اسمه هيظهر هنا.</div>';
      const weekHead = '<div class="text-[11px] font-extrabold text-slate-700 pt-1">الأسبوع ده (' + week.length + ')</div>' + cols;
      const weekBody = week.length ? week.map(function (r) { return loginRowHTML(r, false); }).join('') : '<div class="rounded-xl border border-slate-200 px-3 py-2 text-slate-500 font-bold leading-relaxed">مفيش دخول متسجل الأسبوع ده لسه.</div>';""", 'login list: header rows')

# المدير مش عضو في الفريق: صفّه في السجل بياخد شارة «مدير» بدل حالة النبضة، ومش بيظهر في قايمة الحضور
rep("""empNameOf(r.id) + '</span>' + locPillHTML(r.id) + '</div><div class="text-[10px] text-slate-500 font-bold mt-0.5">' + tail""",
"""empNameOf(r.id) + '</span>' + (r.id === 'manager' ? '<span class="px-2 py-0.5 rounded-full border text-[10px] font-extrabold shrink-0 bg-indigo-50 text-indigo-700 border-indigo-200">مدير</span>' : locPillHTML(r.id)) + '</div><div class="text-[10px] text-slate-500 font-bold mt-0.5">' + tail""", 'login rows: manager pill')

rep("""      function addId(id) { if (id && !seen[id]) { seen[id] = 1; ids.push(id); } }""",
"""      function addId(id) { if (!id || id === 'manager' || seen[id]) return; seen[id] = 1; ids.push(id); }""", 'presence list: skip manager')

# إشارات أجهزة الفريق ما بتحسبش أجهزة المدير نفسه — مش عضو في الفريق وبتزوّد العدد
rep("""    function loginFlags() {
      const rows = loginRows('today');
      const total = state.employees.length;""",
"""    function loginFlags() {
      const rows = loginRows('today').filter(function (r) { return r.id !== 'manager'; });
      const total = state.employees.length;""", 'login flags: skip manager devices')

# ---- 28 Dec: «مين انت؟» — أول ما موظف يفتح بكود الفريق من غير اسم متحفظ، يسأله مرة واحدة ويسجّل دخوله
rep("""  <div id="presenceModal" class="fixed inset-0 z-50 hidden""",
"""  <div id="whoModal" class="fixed inset-0 z-[60] hidden items-center justify-center bg-slate-900/60 p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-5 shadow-xl fade-in">
      <h3 class="text-base font-extrabold text-slate-900">مين انت؟</h3>
      <p class="text-xs text-slate-500 mt-1 mb-3 leading-relaxed">اختار اسمك مرة واحدة — بعد كده التطبيق بيفتكرك، وبيسجّل دخولك وحضورك لوحده.</p>
      <div id="whoList" class="space-y-1.5 max-h-[50vh] overflow-y-auto"></div>
      <button type="button" id="whoSkip" class="mt-3 w-full py-2 text-[11px] font-bold text-slate-400">مش دلوقتي</button>
    </div>
  </div>
  <div id="presenceModal" class="fixed inset-0 z-50 hidden""", 'who modal')

rep("""      presenceStart();
      if (sessionRole === 'manager') loginLogFor('manager');
      else if (sessionRole === 'emp' && sessionEmp) loginLogFor(sessionEmp);
      else if (sessionRole === 'staff') { const picked = geoWhoId(); if (picked) loginLogFor(picked); }""",
"""      presenceStart();
      if (sessionRole === 'manager') loginLogFor('manager');
      else if (sessionRole === 'emp' && sessionEmp) loginLogFor(sessionEmp);
      else if (sessionRole === 'staff') {
        // الاسم محفوظ من قبل؟ سجّل الدخول على طول من غير ما يلمس حاجة. مفيش اسم؟ اسأله مرة واحدة.
        const picked = geoWhoId();
        if (picked && getEmp(picked)) loginLogFor(picked);
        else { geoStore(GEO_WHO_KEY, null); showWhoModal(); }
      }""", 'enterApp: who prompt + log')

rep("""    document.getElementById('geoWho').addEventListener('change', function () {
      geoStore(GEO_WHO_KEY, this.value || null);
      geoMsg = '';
      loginLogFor(this.value);
      geoMaybe();
    });""",
"""    document.getElementById('geoWho').addEventListener('change', function () {
      geoStore(GEO_WHO_KEY, this.value || null);
      geoMsg = '';
      loginLogFor(this.value);
      geoMaybe();
    });

    // ====== «مين انت؟» أول مرة ======
    function renderWhoList() {
      const box = document.getElementById('whoList');
      if (!box) return;
      box.innerHTML = state.employees.map(function (e) {
        return '<button type="button" data-who="' + e.id + '" class="w-full text-right rounded-xl border border-slate-200 px-3 py-2.5 font-extrabold text-slate-800 bg-white">' + e.name + '</button>';
      }).join('');
    }
    function showWhoModal() {
      const m = document.getElementById('whoModal');
      if (!m) return;
      renderWhoList();
      m.classList.remove('hidden');
      m.classList.add('flex');
    }
    function hideWhoModal() {
      const m = document.getElementById('whoModal');
      if (!m) return;
      m.classList.add('hidden');
      m.classList.remove('flex');
    }
    document.getElementById('whoList').addEventListener('click', function (ev) {
      const btn = ev.target.closest('[data-who]');
      if (!btn) return;
      const id = btn.getAttribute('data-who');
      geoStore(GEO_WHO_KEY, id);
      hideWhoModal();
      loginLogFor(id);
      geoMsg = '';
      geoMaybe();
      showToast('تمام يا ' + empNameOf(id) + ' — سجلناك');
    });
    document.getElementById('whoSkip').addEventListener('click', hideWhoModal);""", 'who modal: js')

# ---- 28 Dec: حارس النسخة — أي صفحة مش آخر بيلد تنبّه و تحوّل على البيت الجديد
rep("""      presenceStart();
      if (sessionRole === 'manager') loginLogFor('manager');""",
"""      presenceStart();
      versionGuard();
      if (sessionRole === 'manager') loginLogFor('manager');""", 'enterApp: version guard call')

rep("""    function loginLogFor(empId) {""",
"""    // لو الصفحة دي مش آخر بيلد (لينك قديم أو تاب مفتوح من امبارح) — شريط واضح وتحويل تلقائي
    function versionGuard() {
      try {
        fetch('current.txt?t=' + Date.now(), { cache: 'no-store' })
          .then(function (r) { return r.ok ? r.text() : ''; })
          .then(function (t) {
            var v = (t || '').trim();
            if (!/^[0-9]{8}-[0-9]{6}$/.test(v) || v === BUILD_ID) return;
            if (document.getElementById('oldBuildBar')) return;
            var bar = document.createElement('div');
            bar.id = 'oldBuildBar';
            bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:99998;background:#b45309;color:#fff;font:700 12px system-ui;padding:9px 10px;text-align:center;direction:rtl;box-shadow:0 2px 8px rgba(0,0,0,.2)';
            bar.innerHTML = 'النسخة دي قديمة — مش هتسجل على النسخة الحالية. <a href="./" style="color:#fff;text-decoration:underline">افتح النسخة الجديدة</a>';
            document.body.appendChild(bar);
            setTimeout(function () { location.replace('./'); }, 6000);
          })
          .catch(function () {});
      } catch (e) {}
    }
    function loginLogFor(empId) {""", 'version guard fn')

# ================= 28 Dec: صلاحيات الموظف + مفيش «مجهول» لحد معروف =================

# 1) app_get بيبعت الاسم المطالب بيه مع كود الفريق، عشان السيرفر يرجّع سجله هو بس
rep("""        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: saved });""",
"""        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: saved, p_emp: (geoWhoId() || null) });""", 'boot: app_get with emp')

rep("""        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: sessionCode });
        if (!res || res.ok !== true) {
          // الكود بقى غلط""",
"""        const res = await apiRpc('app_get', { p_team: TEAM_ID, p_code: sessionCode, p_emp: (geoWhoId() || null) });
        if (!res || res.ok !== true) {
          // الكود بقى غلط""", 'refresh: app_get with emp')

# 2) تابات المدير تختفي للموظف، ويهبط على شاشته هو
rep("""    function applySession() {
      state.role = sessionRole === 'manager' ? 'manager' : 'employee';""",
"""    function applySession() {
      state.role = sessionRole === 'manager' ? 'manager' : 'employee';
      // الموظف: مفيش نظرة عامة ولا طلبات الفريق ولا شاشة الموظفين — شاشته هو بس
      const mgrTabs = ['overview', 'leaves', 'employees'];
      const mgrSession = sessionRole === 'manager';
      mgrTabs.forEach(function (t) {
        const btn = document.querySelector('.tab-btn[data-tab="' + t + '"]');
        if (btn) btn.classList.toggle('hidden', !mgrSession);
      });
      if (!mgrSession && mgrTabs.indexOf(state.activeTab) > -1) state.activeTab = 'attendance';""", 'applySession: employee tabs')

rep("""      setTab(state.activeTab || 'overview');
      renderAll();
      startPolling();""",
"""      setTab(sessionRole === 'manager'
        ? (state.activeTab || 'overview')
        : ((state.activeTab === 'attendance' || state.activeTab === 'schedule') ? state.activeTab : 'attendance'));
      renderAll();
      startPolling();""", 'enterApp: employee default tab')

# 3) كارت الموظف: رصيده وطلباته هو
rep("""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">""",
"""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">
      <div id="myLeaveCard" class="hidden bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <div>
            <div class="text-[11px] font-bold text-slate-500">رصيد إجازاتك</div>
            <div id="myLeaveBalance" class="text-lg font-extrabold text-slate-900">—</div>
            <div id="myLeaveDetail" class="text-[10px] text-slate-500 mt-0.5">—</div>
          </div>
          <button type="button" id="myLeaveBtn" class="px-3 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold shrink-0">طلب إجازة</button>
        </div>
        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>
      </div>""", 'employee: my leave card')

rep("""      renderLeaves();
      renderEmployees();""",
"""      renderLeaves();
      renderMyLeave();
      renderEmployees();""", 'renderAll: my leave')

rep("""    function renderLeaves() {""",
"""    function renderMyLeave() {
      const card = document.getElementById('myLeaveCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', isMgr);
      if (isMgr) return;
      const me = sessionEmp || geoWhoId();
      const emp = me ? getEmp(me) : null;
      const balEl = document.getElementById('myLeaveBalance');
      const detEl = document.getElementById('myLeaveDetail');
      const listEl = document.getElementById('myLeavesList');
      if (!emp) {
        balEl.textContent = 'اختار اسمك الأول';
        detEl.textContent = 'من «مين انت؟» أول ما تفتح التطبيق.';
        listEl.innerHTML = '';
        return;
      }
      const b = balanceOf(emp);
      balEl.textContent = b.known ? (b.remaining + ' يوم من ' + b.base) : 'لسه';
      detEl.textContent = b.known ? balanceDetailText(emp) : 'الرصيد الافتتاحي لسه مااتحددش — كلّم المدير.';
      const mine = (state.leaves || []).filter(function (l) { return l.empId === emp.id; });
      const stWord = { pending: 'منتظر', approved: 'موافق', rejected: 'مرفوض' };
      listEl.innerHTML = mine.length ? mine.slice(-6).reverse().map(function (l) {
        const cls = l.status === 'approved' ? 'text-emerald-700' : (l.status === 'rejected' ? 'text-rose-600' : 'text-amber-600');
        return '<div class="flex items-center justify-between gap-2 rounded-lg border border-slate-200 px-2.5 py-1.5"><span class="font-bold text-slate-700">' + l.from + ' ← ' + l.to + ' · ' + (l.type || '') + '</span><span class="text-[10px] font-extrabold ' + cls + '">' + (stWord[l.status] || l.status || '') + '</span></div>';
      }).join('') : '<div class="text-[11px] text-slate-400 font-bold">مفيش طلبات لسه.</div>';
    }
    document.getElementById('myLeaveBtn').addEventListener('click', function () { populateLeaveEmpSelect(); openModal('leaveModal'); });
    function renderLeaves() {""", 'my leave render')

# 4) طلب الإجازة للموظف عبر RPC مخصص (مش app_patch)
rep("""    document.getElementById('leaveForm').addEventListener('submit', (e) => {
      e.preventDefault();
      const empPick = sessionEmp || document.getElementById('leaveEmpSelect').value;
      if (!empPick) {
        showToast('اختار الموظف الأول من القائمة');
        return;
      }
      const from = document.getElementById('leaveStartDate').value;
      const to = document.getElementById('leaveEndDate').value;
      if (to < from) {
        showToast('تاريخ الانتهاء لازم يكون بعد تاريخ البداية');
        return;
      }""",
"""    document.getElementById('leaveForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const empPick = sessionEmp || document.getElementById('leaveEmpSelect').value;
      if (!empPick) {
        showToast('اختار الموظف الأول من القائمة');
        return;
      }
      const from = document.getElementById('leaveStartDate').value;
      const to = document.getElementById('leaveEndDate').value;
      if (to < from) {
        showToast('تاريخ الانتهاء لازم يكون بعد تاريخ البداية');
        return;
      }
      if (sessionRole !== 'manager') {
        const me = sessionEmp || geoWhoId();
        if (!me) { showToast('اختار اسمك الأول من «مين انت؟»'); return; }
        try {
          const res = await apiRpc('app_leave_request', {
            p_team: TEAM_ID, p_code: sessionCode, p_emp: me,
            p_type: document.getElementById('leaveTypeSelect').value,
            p_from: from, p_to: to,
            p_reason: document.getElementById('leaveReason').value.trim()
          });
          if (!res || res.ok !== true) { showToast('الطلب مااتسجلش — جرّب تاني'); return; }
        } catch (err) { showToast('مفيش نت — الطلب مااتسجلش'); return; }
        e.target.reset();
        closeModal('leaveModal');
        await refreshFromServer(true);
        showToast('تم إرسال طلب الإجازة');
        return;
      }""", 'leave submit: employee rpc')

# 5) «مين انت؟» إجباري: مفيش دخول بكود الفريق من غير اسم
rep("""      <button type="button" id="whoSkip" class="mt-3 w-full py-2 text-[11px] font-bold text-slate-400">مش دلوقتي</button>""",
"""      <p class="text-[10px] text-slate-400 mt-3 leading-relaxed">لو اسمك مش في القايمة، كلّم المدير يضيفك الأول.</p>""", 'who modal: no skip')

rep("""    document.getElementById('whoSkip').addEventListener('click', hideWhoModal);""", """""", 'who modal: drop skip handler')

rep("""      geoStore(GEO_WHO_KEY, id);
      hideWhoModal();
      loginLogFor(id);
      geoMsg = '';
      geoMaybe();""",
"""      geoStore(GEO_WHO_KEY, id);
      sessionEmp = id;
      hideWhoModal();
      loginLogFor(id);
      geoMsg = '';
      refreshFromServer(true, true);
      fetchNotes();
      renderAll();
      geoRan = false;
      geoMaybe();""", 'who modal: refresh after pick')

rep("""      box.innerHTML = state.employees.map(function (e) {
        return '<button type=\"button\" data-who=\"' + e.id + '\"""",
"""      const whoList = (state.employees && state.employees.length) ? state.employees : (state.teamSchedule || []);
      if (!whoList.length) { box.innerHTML = '<div class=\"text-xs font-bold text-slate-500\">مفيش أسماء في الفريق لسه — كلّم المدير.</div>'; return; }
      box.innerHTML = whoList.map(function (e) {
        return '<button type=\"button\" data-who=\"' + e.id + '\"""", 'who modal: roster source')

# 6) مفيش «مجهول» لحد معروف: الحالة بقت «مفيش نبضة»
rep("""      return s === 'inside' ? 'جوه' : (s === 'outside' ? 'بره النطاق' : 'مجهول');""",
"""      return s === 'inside' ? 'جوه' : (s === 'outside' ? 'بره النطاق' : 'مفيش نبضة');""", 'loc word: no unknown')

rep("""جوه = نبضة من أقل من 5 دقايق وهو في النطاق · بره النطاق = نبضة حديثة من بره النطاق · مجهول = فتح التطبيق بس مفيش نبضة حديثة (مقفول أو من غير إذن الموقع).""",
"""جوه = نبضة من أقل من 5 دقايق وهو في النطاق · بره النطاق = نبضة حديثة من بره النطاق · مفيش نبضة = فتح التطبيق بس مفيش نبضة حديثة (مقفول أو من غير إذن الموقع).""", 'legend: no unknown')

rep("""محدش بعت نبضة النهارده — كل الأسماء تحت «مجهول» لحد ما حد يفتح التطبيق على موبايله.""",
"""محدش بعت نبضة النهارده — كل الأسماء تحت «مفيش نبضة» لحد ما حد يفتح التطبيق على موبايله.""", 'note: no unknown')


# ================= 29 Dec: تنبيهات المدير (طلب إجازة جديد + شيفت بدأ ومفيش تسجيل) =================
rep("""    <section id="tab-overview" class="tab-panel fade-in space-y-5">""",
"""    <section id="tab-overview" class="tab-panel fade-in space-y-5">
      <div id="mgrAlertsCard" class="hidden bg-white rounded-2xl border border-amber-200 p-4 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <div class="text-xs font-extrabold text-slate-800">تنبيهات</div>
          <button type="button" id="notifyBtn" class="text-[10px] font-bold text-indigo-600 underline">فعّل تنبيهات الموبايل</button>
        </div>
        <div id="mgrAlertsList" class="mt-2 space-y-1.5 text-xs"></div>
      </div>""", 'alerts card')

rep("""    function renderMyLeave() {""",
"""    // ====== تنبيهات المدير: طلبات إجازة جديدة + شيفت بدأ ومفيش تسجيل حضور ======
    const SHIFT_START_MIN = { morning: 9 * 60, evening: 13 * 60 };
    const SHIFT_START_TXT = { morning: '٩ الصبح', evening: '١ الضهر' };
    const ALERT_LATE_MIN = 15;
    function cairoMinutes() {
      try {
        const p = new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Cairo', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date());
        let h = 0, m = 0;
        p.forEach(function (x) { if (x.type === 'hour') h = Number(x.value); if (x.type === 'minute') m = Number(x.value); });
        return (h % 24) * 60 + m;
      } catch (e) { const d = new Date(); return d.getHours() * 60 + d.getMinutes(); }
    }
    function todayShiftIndex() {
      try {
        const d = new Date(isoDate() + 'T12:00:00Z');
        return (d.getUTCDay() + 1) % 7;   // 0 = السبت
      } catch (e) { return -1; }
    }
    function shiftAlertsToday() {
      const idx = todayShiftIndex();
      const nowMin = cairoMinutes();
      const t = isoDate();
      const out = [];
      (state.employees || []).forEach(function (emp) {
        const shift = (emp.schedule && emp.schedule[idx]) || 'off';
        const start = SHIFT_START_MIN[shift];
        if (!start) return;                       // راحة / أونلاين: مفيش ميعاد بداية ثابت
        if (nowMin < start + ALERT_LATE_MIN) return;
        const st = (emp.att || {})[t];
        if (st) return;                           // اتسجل — مفيش تنبيه
        out.push({ id: 'shift:' + t + ':' + emp.id, kind: 'shift', emp: emp, shift: shift, txt: emp.name + ' شيفته بدأ ' + SHIFT_START_TXT[shift] + ' ومفيش تسجيل حضور' });
      });
      return out;
    }
    function pendingLeaveAlerts() {
      return (state.leaves || []).filter(function (l) { return l.status === 'pending'; }).map(function (l) {
        const emp = getEmp(l.empId);
        return { id: 'leave:' + l.id, kind: 'leave', leave: l, txt: 'طلب إجازة من ' + (emp ? emp.name : 'موظف') + ' — من ' + l.from + ' لـ ' + l.to };
      });
    }
    function renderMgrAlerts() {
      const card = document.getElementById('mgrAlertsCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      if (!isMgr) return;
      const leaveAlerts = pendingLeaveAlerts();
      const shiftAlerts = shiftAlertsToday();
      const all = leaveAlerts.concat(shiftAlerts);
      const box = document.getElementById('mgrAlertsList');
      if (!all.length) {
        box.innerHTML = '<div class="text-[11px] font-bold text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-1.5">مفيش تنبيهات دلوقتي — كل حاجة متسجلة.</div>';
      } else {
        box.innerHTML = all.map(function (a) {
          const cls = a.kind === 'leave' ? 'bg-indigo-50 border-indigo-200 text-indigo-900' : 'bg-amber-50 border-amber-200 text-amber-900';
          return '<div class="flex items-center justify-between gap-2 rounded-lg border px-3 py-2 ' + cls + '"><span class="font-bold leading-relaxed">' + a.txt + '</span></div>';
        }).join('');
      }
      // شارة عدد على تاب طلبات الإجازات
      const leavesBtn = document.querySelector('.tab-btn[data-tab="leaves"]');
      if (leavesBtn) {
        let badge = document.getElementById('leavesBadge');
        if (!badge) {
          badge = document.createElement('span');
          badge.id = 'leavesBadge';
          badge.className = 'inline-flex items-center justify-center min-w-[16px] h-4 px-1 rounded-full bg-rose-600 text-white text-[10px] font-extrabold';
          leavesBtn.appendChild(badge);
        }
        badge.textContent = String(leaveAlerts.length);
        badge.classList.toggle('hidden', !leaveAlerts.length);
      }
      // تنبيه على الموبايل (لو الإذن متاح) — مرة واحدة لكل تنبيه
      const sig = all.map(function (a) { return a.id; }).sort().join(',');
      try {
        if (sig && sig !== localStorage.getItem('alerts_notified_v1')) {
          localStorage.setItem('alerts_notified_v1', sig);
          if (window.Notification && Notification.permission === 'granted') {
            new Notification('دفتر الفريق', { body: all[0].txt, tag: 'daftar-' + all[0].id });
          }
        }
      } catch (e) {}
    }
    function renderMyLeave() {""", 'alerts render')

rep("""      renderLeaves();
      renderMyLeave();""",
"""      renderLeaves();
      renderMyLeave();
      renderMgrAlerts();""", 'renderAll: alerts')

rep("""    document.getElementById('myLeaveBtn').addEventListener('click', function () { populateLeaveEmpSelect(); openModal('leaveModal'); });""",
"""    document.getElementById('myLeaveBtn').addEventListener('click', function () { populateLeaveEmpSelect(); openModal('leaveModal'); });
    document.getElementById('notifyBtn').addEventListener('click', function () {
      if (!window.Notification) { showToast('المتصفح ده مش بيدعم التنبيهات'); return; }
      Notification.requestPermission().then(function (p) {
        showToast(p === 'granted' ? 'التنبيهات اتفعّلت على الموبايل' : 'التنبيهات متقفلة من إعدادات المتصفح');
      }).catch(function () { showToast('التنبيهات مش متاحة'); });
    });""", 'alerts notify button')


# ================= 29 Dec: تقرير الشهر لكل موظف (صورة) =================
rep("""          <div class="text-xs font-extrabold text-slate-800">تنبيهات</div>
          <button type="button" id="notifyBtn" class="text-[10px] font-bold text-indigo-600 underline">فعّل تنبيهات الموبايل</button>""",
"""          <div class="flex items-center gap-3">
            <button type="button" id="reportBtn" class="text-[10px] font-bold text-indigo-600 underline">تقرير الشهر</button>
            <button type="button" id="notifyBtn" class="text-[10px] font-bold text-indigo-600 underline">فعّل تنبيهات الموبايل</button>
          </div>""", 'alerts header: report button')

rep("""  <div id="presenceModal" class="fixed inset-0 z-50 hidden""",
"""  <div id="reportModal" class="fixed inset-0 z-[55] hidden items-center justify-center bg-slate-900/50 p-4">
    <div class="bg-white rounded-2xl max-w-md w-full p-4 shadow-xl max-h-[92vh] overflow-y-auto">
      <div class="flex items-center justify-between gap-2 mb-3">
        <h3 class="text-base font-extrabold text-slate-900">تقرير الشهر</h3>
        <button type="button" data-close-modal="reportModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <input type="month" id="reportMonth" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm mb-3">
      <canvas id="reportCanvas" class="w-full rounded-xl border border-slate-200"></canvas>
      <button type="button" id="reportSave" class="mt-3 w-full py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-extrabold">حفظ الصورة</button>
      <p class="text-[10px] text-slate-400 mt-2 leading-relaxed">الأرقام من الحضور بس: شغل / إجازة / راحة. مفيش أي خصم ولا حساب تلقائي.</p>
    </div>
  </div>
  <div id="presenceModal" class="fixed inset-0 z-50 hidden""", 'report modal')

rep("""    function renderMyLeave() {""",
"""    // ====== تقرير الشهر: شغل / إجازة / راحة لكل موظف ======
    function monthOfCairo() { return isoDate().slice(0, 7); }
    function monthLabel(ym) {
      try {
        const d = new Date(ym + '-01T12:00:00Z');
        return new Intl.DateTimeFormat('ar-EG', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(d);
      } catch (e) { return ym; }
    }
    function monthReport(ym) {
      return (state.employees || []).map(function (e) {
        const att = e.att || {};
        let work = 0, leave = 0, off = 0;
        Object.keys(att).forEach(function (d) {
          if (d.slice(0, 7) !== ym) return;
          const st = att[d];
          if (st === 'present') work += 1;
          else if (st === 'leave') leave += 1;
          else if (st === 'off') off += 1;
        });
        return { id: e.id, name: e.name, work: work, leave: leave, off: off, total: work + leave + off };
      });
    }
    function drawMonthReport() {
      const cv = document.getElementById('reportCanvas');
      if (!cv) return;
      const ym = (document.getElementById('reportMonth').value || monthOfCairo()).slice(0, 7);
      const rows = monthReport(ym);
      const tot = rows.reduce(function (a, r) { return { work: a.work + r.work, leave: a.leave + r.leave, off: a.off + r.off, total: a.total + r.total }; }, { work: 0, leave: 0, off: 0, total: 0 });
      const W = 720, headH = 96, rowH = 40, footH = 46;
      const H = headH + rowH * (rows.length + 1) + footH;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      cv.width = W * dpr; cv.height = H * dpr;
      cv.style.height = 'auto';
      const x = cv.getContext('2d');
      x.scale(dpr, dpr);
      x.direction = 'rtl';
      x.textAlign = 'right';
      x.textBaseline = 'middle';
      x.fillStyle = '#ffffff'; x.fillRect(0, 0, W, H);
      x.fillStyle = '#4f46e5'; x.fillRect(0, 0, W, 62);
      x.fillStyle = '#ffffff';
      x.font = 'bold 22px system-ui, -apple-system, sans-serif';
      x.fillText('دفتر الفريق — تقرير ' + monthLabel(ym), W - 22, 32);
      const colX = { name: W - 22, work: 330, leave: 240, off: 150, total: 80 };
      x.fillStyle = '#334155';
      x.font = 'bold 15px system-ui, -apple-system, sans-serif';
      x.fillText('الموظف', colX.name, headH - 18);
      x.fillText('شغل', colX.work, headH - 18);
      x.fillText('إجازة', colX.leave, headH - 18);
      x.fillText('راحة', colX.off, headH - 18);
      x.fillText('مسجّل', colX.total, headH - 18);
      let y = headH + rowH / 2;
      rows.forEach(function (r, i) {
        if (i % 2 === 0) { x.fillStyle = '#f8fafc'; x.fillRect(0, y - rowH / 2, W, rowH); }
        x.fillStyle = '#0f172a';
        x.font = 'bold 15px system-ui, -apple-system, sans-serif';
        x.fillText(r.name, colX.name, y);
        x.font = '15px system-ui, -apple-system, sans-serif';
        x.fillStyle = '#047857'; x.fillText(String(r.work), colX.work, y);
        x.fillStyle = '#0369a1'; x.fillText(String(r.leave), colX.leave, y);
        x.fillStyle = '#3f3f46'; x.fillText(String(r.off), colX.off, y);
        x.fillStyle = '#475569'; x.fillText(String(r.total), colX.total, y);
        y += rowH;
      });
      x.fillStyle = '#eef2ff'; x.fillRect(0, y - rowH / 2, W, rowH);
      x.fillStyle = '#312e81';
      x.font = 'bold 15px system-ui, -apple-system, sans-serif';
      x.fillText('إجمالي الفريق', colX.name, y);
      x.fillText(String(tot.work), colX.work, y);
      x.fillText(String(tot.leave), colX.leave, y);
      x.fillText(String(tot.off), colX.off, y);
      x.fillText(String(tot.total), colX.total, y);
      x.fillStyle = '#94a3b8';
      x.font = '12px system-ui, -apple-system, sans-serif';
      x.fillText('الأرقام من الحضور بس — شغل / إجازة / راحة', W - 22, H - 20);
    }
    function renderMyLeave() {""", 'month report draw')

rep("""    document.getElementById('notifyBtn').addEventListener('click', function () {""",
"""    document.getElementById('reportBtn').addEventListener('click', function () {
      const m = document.getElementById('reportMonth');
      if (!m.value) m.value = monthOfCairo();
      openModal('reportModal');
      drawMonthReport();
    });
    document.getElementById('reportMonth').addEventListener('change', drawMonthReport);
    document.getElementById('reportSave').addEventListener('click', function () {
      const cv = document.getElementById('reportCanvas');
      const ym = (document.getElementById('reportMonth').value || monthOfCairo()).slice(0, 7);
      try {
        const a = document.createElement('a');
        a.href = cv.toDataURL('image/png');
        a.download = 'تقرير-' + ym + '.png';
        document.body.appendChild(a);
        a.click();
        a.remove();
        showToast('الصورة اتحفظت');
      } catch (e) { showToast('الصورة مااتحفظتش — جرّب من متصفح تاني'); }
    });
    document.getElementById('notifyBtn').addEventListener('click', function () {""", 'report wiring')


# ================= 29 Dec: ملاحظة من المدير لموظف واحد =================
rep("""<button type="button" data-emp-code="${emp.id}" class="text-emerald-700 hover:text-emerald-900 font-bold text-[11px]">كود الموظف</button>""",
"""<button type="button" data-emp-code="${emp.id}" class="text-emerald-700 hover:text-emerald-900 font-bold text-[11px]">كود الموظف</button><button type="button" data-emp-note="${emp.id}" class="text-amber-700 hover:text-amber-900 font-bold text-[11px]">ملاحظة</button>""", 'card: note button')

rep("""  <div id="reportModal" class="fixed inset-0 z-[55] hidden""",
"""  <div id="noteModal" class="fixed inset-0 z-[56] hidden items-center justify-center bg-slate-900/50 p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-4 shadow-xl max-h-[92vh] overflow-y-auto">
      <div class="flex items-center justify-between gap-2 mb-2">
        <h3 class="text-base font-extrabold text-slate-900">ملاحظة لـ <span id="noteWho"></span></h3>
        <button type="button" data-close-modal="noteModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <textarea id="noteBody" rows="3" maxlength="600" placeholder="اكتب الملاحظة…" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"></textarea>
      <button type="button" id="noteSend" class="mt-2 w-full py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-extrabold">إرسال</button>
      <div class="text-[11px] font-extrabold text-slate-500 mt-3 mb-1">الملاحظات اللي اتبعتت له</div>
      <div id="noteList" class="space-y-1.5 text-xs"></div>
      <p class="text-[10px] text-slate-400 mt-2 leading-relaxed">الملاحظة رسالة بس — مالهاش أي علاقة بالحضور ولا الإجازات ولا الرصيد.</p>
    </div>
  </div>
  <div id="reportModal" class="fixed inset-0 z-[55] hidden""", 'note modal')

rep("""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">
      <div id="myLeaveCard" """,
"""    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-4">
      <div id="myNotesCard" class="hidden bg-white rounded-2xl border border-amber-200 p-4 shadow-sm">
        <div class="text-xs font-extrabold text-slate-800 mb-2">ملاحظات من المدير</div>
        <div id="myNotesList" class="space-y-1.5 text-xs"></div>
      </div>
      <div id="myLeaveCard" """, 'employee notes card')

rep("""    // ====== تقرير الشهر: شغل / إجازة / راحة لكل موظف ======""",
"""    // ====== ملاحظات المدير ======
    let noteEmpId = '';
    function notesFor(empId) {
      return (state.notes || []).filter(function (n) { return n.emp_id === empId; });
    }
    function noteDate(n) {
      try {
        const d = new Date(n.created_at);
        return new Intl.DateTimeFormat('ar-EG', { timeZone: 'Africa/Cairo', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }).format(d);
      } catch (e) { return ''; }
    }
    async function fetchNotes() {
      if (!sessionCode) return;
      try {
        const res = await apiRpc('app_notes_list', { p_team: TEAM_ID, p_code: sessionCode, p_emp: (geoWhoId() || null) });
        if (res && res.ok === true) { state.notes = res.notes || []; renderNotes(); }
      } catch (e) {}
    }
    function renderNotes() {
      // الموظف: ملاحظاته هو بس (السيرفر بيرجّع اللي باسمه)
      const card = document.getElementById('myNotesCard');
      if (card) {
        const me = sessionEmp || geoWhoId();
        const mine = me ? notesFor(me) : [];
        card.classList.toggle('hidden', sessionRole === 'manager' || !mine.length);
        const box = document.getElementById('myNotesList');
        if (box && sessionRole !== 'manager') {
          box.innerHTML = mine.map(function (n) {
            const unread = !n.read_at;
            return '<div class="rounded-xl border ' + (unread ? 'border-amber-300 bg-amber-50' : 'border-slate-200 bg-white') + ' px-3 py-2">'
              + '<div class="flex items-center justify-between gap-2"><span class="text-[10px] font-extrabold text-slate-500">من المدير · ' + noteDate(n) + '</span>'
              + (unread ? '<button type="button" data-note-read="' + n.id + '" class="text-[10px] font-extrabold text-indigo-600 underline shrink-0">تم الاطلاع</button>' : '<span class="text-[10px] font-bold text-emerald-700 shrink-0">اتقريت ✓</span>')
              + '</div><div class="mt-1 font-bold text-slate-800 leading-relaxed whitespace-pre-wrap">' + String(n.body || '').replace(/</g, '&lt;') + '</div></div>';
          }).join('');
        }
      }
      // المدير: قايمة ملاحظات الموظف المفتوح
      const list = document.getElementById('noteList');
      if (list && sessionRole === 'manager') {
        const rows = noteEmpId ? notesFor(noteEmpId) : [];
        list.innerHTML = rows.length ? rows.map(function (n) {
          return '<div class="rounded-lg border border-slate-200 px-2.5 py-1.5"><div class="flex items-center justify-between gap-2"><span class="text-[10px] font-bold text-slate-400">' + noteDate(n) + '</span>'
            + '<span class="text-[10px] font-extrabold ' + (n.read_at ? 'text-emerald-700' : 'text-amber-600') + '">' + (n.read_at ? ('اتقريت ' + (noteDate(n.read_at) || fmtClock(n.read_at))) : 'لسه مااتقريتش') + '</span></div>'
            + '<div class="font-bold text-slate-700 leading-relaxed whitespace-pre-wrap mt-0.5">' + String(n.body || '').replace(/</g, '&lt;') + '</div></div>';
        }).join('') : '<div class="text-[11px] text-slate-400 font-bold">مفيش ملاحظات لسه.</div>';
      }
    }
    function openNoteModal(id) {
      noteEmpId = id;
      const emp = getEmp(id);
      document.getElementById('noteWho').textContent = emp ? emp.name : id;
      document.getElementById('noteBody').value = '';
      renderNotes();
      openModal('noteModal');
    }
    // ====== تقرير الشهر: شغل / إجازة / راحة لكل موظف ======""", 'notes logic')

rep("""      renderMyLeave();
      renderMgrAlerts();""",
"""      renderMyLeave();
      renderNotes();
      renderMgrAlerts();""", 'renderAll: notes')

rep("""    document.getElementById('reportBtn').addEventListener('click', function () {""",
"""    document.addEventListener('click', function (ev) {
      const noteBtn = ev.target.closest('[data-emp-note]');
      if (noteBtn) { openNoteModal(noteBtn.getAttribute('data-emp-note')); return; }
      const readBtn = ev.target.closest('[data-note-read]');
      if (readBtn) {
        const id = Number(readBtn.getAttribute('data-note-read'));
        apiRpc('app_note_read', { p_team: TEAM_ID, p_code: sessionCode, p_emp: (geoWhoId() || null), p_id: id })
          .then(function () { fetchNotes(); })
          .catch(function () { showToast('مااتسجلتش — جرّب تاني'); });
      }
    });
    document.getElementById('noteSend').addEventListener('click', async function () {
      const body = (document.getElementById('noteBody').value || '').trim();
      if (!body) { showToast('اكتب الملاحظة الأول'); return; }
      try {
        const res = await apiRpc('app_note_send', { p_team: TEAM_ID, p_code: sessionCode, p_emp: noteEmpId, p_body: body });
        if (!res || res.ok !== true) { showToast('الملاحظة مااتبعتتش — جرّب تاني'); return; }
        document.getElementById('noteBody').value = '';
        await fetchNotes();
        showToast('الملاحظة اتبعتت');
      } catch (e) { showToast('مفيش نت — الملاحظة مااتبعتتش'); }
    });
    document.getElementById('reportBtn').addEventListener('click', function () {""", 'notes wiring')

rep("""      if (sessionRole === 'manager') loginLogFor('manager');""",
"""      fetchNotes();
      if (sessionRole === 'manager') loginLogFor('manager');""", 'enterApp: fetch notes')


# ================= 29 Dec: تأكيد اليوم (قفل) + صياغة تنبيه الشيفت =================
rep("""        <div id="attNotToday" class="hidden mt-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-[11px] font-extrabold text-amber-800 leading-relaxed">—</div>""",
"""        <div id="attNotToday" class="hidden mt-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-[11px] font-extrabold text-amber-800 leading-relaxed">—</div>
        <div id="attLockBar" class="hidden mt-2"></div>""", 'attendance: lock bar')

rep("""      state.staffCodeOn = !(data.meta && data.meta.staffCodeOn === false);""",
"""      state.staffCodeOn = !(data.meta && data.meta.staffCodeOn === false);
      state.dayLocks = (data.day_locks || []).map(function (x) { return x.day; });""", 'enterApp: day locks')

rep("""          state.staffCodeOn = !(res.data && res.data.meta && res.data.meta.staffCodeOn === false);""",
"""          state.staffCodeOn = !(res.data && res.data.meta && res.data.meta.staffCodeOn === false);
          state.dayLocks = ((res.data && res.data.day_locks) || []).map(function (x) { return x.day; });""", 'poll: day locks')

rep("""    function renderAttDateBar() {""",
"""    // ====== تأكيد اليوم (قفل) ======
    function isDayLocked(day) { return (state.dayLocks || []).indexOf(day) > -1; }
    async function confirmDay() {
      try {
        const res = await apiRpc('app_day_confirm', { p_team: TEAM_ID, p_code: sessionCode, p_day: attDate });
        if (!res || res.ok !== true) { showToast('اليوم مااتأكدش — جرّب تاني'); return; }
        await refreshFromServer(true, true);
        renderAll();
        showToast('اليوم اتأكد — التعديل اتقفل عليه');
      } catch (e) { showToast('مفيش نت — اليوم مااتأكدش'); }
    }
    async function reopenDay() {
      try {
        const res = await apiRpc('app_day_reopen', { p_team: TEAM_ID, p_code: sessionCode, p_day: attDate });
        if (!res || res.ok !== true) { showToast('اليوم مااتفتحش — جرّب تاني'); return; }
        await refreshFromServer(true, true);
        renderAll();
        showToast('اليوم اتفتح تاني — التعديل رجع');
      } catch (e) { showToast('مفيش نت — اليوم مااتفتحش'); }
    }
    function renderLockBar() {
      const bar = document.getElementById('attLockBar');
      if (!bar) return;
      if (sessionRole !== 'manager') { bar.classList.add('hidden'); bar.innerHTML = ''; return; }
      bar.classList.remove('hidden');
      if (isDayLocked(attDate)) {
        bar.innerHTML = '<div class="flex items-center justify-between gap-2 rounded-xl border border-emerald-300 bg-emerald-50 px-3 py-2">'
          + '<span class="text-[11px] font-extrabold text-emerald-800">اليوم ده متأكد ✓ — التعديل مقفول عليه</span>'
          + '<button type="button" id="attReopenBtn" class="px-2.5 py-1 rounded-lg border border-emerald-300 bg-white text-emerald-800 text-[11px] font-extrabold shrink-0">فتح اليوم</button></div>';
        const b = document.getElementById('attReopenBtn');
        if (b) b.addEventListener('click', reopenDay);
      } else {
        bar.innerHTML = '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">'
          + '<span class="text-[11px] font-bold text-slate-600">اليوم ده لسه مفتوح — لما تخلص، اقفله</span>'
          + '<button type="button" id="attConfirmBtn" class="px-2.5 py-1 rounded-lg bg-indigo-600 text-white text-[11px] font-extrabold shrink-0">تأكيد اليوم</button></div>';
        const b = document.getElementById('attConfirmBtn');
        if (b) b.addEventListener('click', confirmDay);
      }
    }
    function renderAttDateBar() {""", 'lock helpers')

rep("""      const attLbl = document.getElementById('attTodayLabel');
      if (attLbl) attLbl.textContent = attDateLabel(attDate);
    }""",
"""      const attLbl = document.getElementById('attTodayLabel');
      if (attLbl) attLbl.textContent = attDateLabel(attDate);
      renderLockBar();
    }""", 'attendance bar: lock')

# تنبيه الشيفت: الصياغة الصح — التطبيق لسه ما شافوش
rep("""txt: emp.name + ' شيفته بدأ ' + SHIFT_START_TXT[shift] + ' ومفيش تسجيل حضور'""",
"""txt: emp.name + ' شيفته بدأ ' + SHIFT_START_TXT[shift] + ' — التطبيق لسه ما شافوش في النطاق'""", 'alert wording')

# الموظف لو حاول والتطبيق مقفول اليوم
rep("""          } else if (r && r.error === 'locked') {
            geoSetLine('محاولات غلط كتير على الكود — استنى دقيقة وجرّب تاني.');""",
"""          } else if (r && r.error === 'locked_day') {
            geoSetLine('اليوم ده متأكد من المدير — الحضور مقفول. لو فيه تصحيح، كلّمه.');
          } else if (r && r.error === 'locked') {
            geoSetLine('محاولات غلط كتير على الكود — استنى دقيقة وجرّب تاني.');""", 'geo: locked day')

# تقرير الشهر: أيام متأكدة
rep("""      x.fillStyle = '#94a3b8';
      x.font = '12px system-ui, -apple-system, sans-serif';
      x.fillText('الأرقام من الحضور بس — شغل / إجازة / راحة', W - 22, H - 20);""",
"""      x.fillStyle = '#94a3b8';
      x.font = '12px system-ui, -apple-system, sans-serif';
      const locksInMonth = (state.dayLocks || []).filter(function (d) { return d.slice(0, 7) === ym; }).sort();
      const lockTxt = locksInMonth.length ? (' · أيام متأكدة: ' + locksInMonth.map(function (d) { return String(Number(d.slice(8, 10))); }).join('، ')) : '';
      x.fillText('الأرقام من الحضور بس — شغل / إجازة / راحة' + lockTxt, W - 22, H - 20);""", 'report: locked days')


# ================= 29 Dec: تسجيل محفوظ على الموبايل (بدون نت) =================
rep("""    function geoMaybe() {""",
"""    // ====== طابور الحضور المحفوظ على الموبايل ======
    const ATT_QUEUE_KEY = 'att_queue_v1';
    function attQueue() { try { return JSON.parse(localStorage.getItem(ATT_QUEUE_KEY) || '[]'); } catch (e) { return []; } }
    function attQueueSave(q) { try { localStorage.setItem(ATT_QUEUE_KEY, JSON.stringify(q)); } catch (e) {} }
    function attQueueAdd(empId, date, at) {
      const q = attQueue().filter(function (x) { return !(x.emp === empId && x.d === date); });
      q.push({ emp: empId, d: date, at: at });
      attQueueSave(q);
    }
    function attQueueLine() {
      const n = attQueue().length;
      return n ? ('فيه ' + n + ' تسجيل محفوظ على الموبايل — هيتبعت لوحده لما النت يرجع.') : '';
    }
    async function flushAttQueue() {
      const q = attQueue();
      if (!q.length || !sessionCode) return;
      const keep = [];
      let sent = 0;
      for (let i = 0; i < q.length; i++) {
        const item = q[i];
        try {
          const r = await apiRpc('app_att_geo_at', { p_team: TEAM_ID, p_code: sessionCode, p_emp: item.emp, p_date: item.d, p_at: item.at });
          if (r && r.ok === true) { sent += 1; continue; }
          if (r && (r.error === 'locked_day' || r.error === 'bad_date' || r.error === 'no_emp' || r.error === 'bad_code')) continue;
          keep.push(item);
        } catch (e) { keep.push(item); }
      }
      attQueueSave(keep);
      if (sent) {
        showToast(sent === 1 ? 'اتسجل حضور محفوظ من الموبايل' : ('اتسجل ' + sent + ' تسجيل محفوظ من الموبايل'));
        refreshFromServer(true, true);
      }
      if (keep.length) geoSetLine(attQueueLine());
    }
    window.addEventListener('online', function () { flushAttQueue(); });

    function geoMaybe() {""", 'att queue helpers')

rep("""        } catch (e) {
          geoSetLine('مفيش نت كفاية لتسجيل الحضور — قول للمدير يسجله.');
        }""",
"""        } catch (e) {
          attQueueAdd(emp.id, t, new Date().toISOString());
          geoSetLine('مفيش نت — حفظنا حضورك على الموبايل وهيتسجل لوحده لما النت يرجع.');
        }""", 'geo: queue on failure')

rep("""      fetchNotes();
      if (sessionRole === 'manager') loginLogFor('manager');""",
"""      fetchNotes();
      flushAttQueue();
      if (sessionRole === 'manager') loginLogFor('manager');""", 'enterApp: flush queue')

rep("""      navigator.geolocation.getCurrentPosition(function (pos) {
        presenceSend(geoMeters(pos.coords.latitude, pos.coords.longitude, GEO_LAT, GEO_LNG) <= GEO_RADIUS);
      }""",
"""      navigator.geolocation.getCurrentPosition(function (pos) {
        presenceSend(geoMeters(pos.coords.latitude, pos.coords.longitude, GEO_LAT, GEO_LNG) <= GEO_RADIUS);
        if (attQueue().length) flushAttQueue();
      }""", 'presence: flush queue')

# علامة «اتسجل متأخر» في شاشة الحضور
rep("""        const vStat = statusOn(emp, attDate);
        const meta = STATUS_META[vStat] || STATUS_META.none;""",
"""        const vStat = statusOn(emp, attDate);
        const meta = STATUS_META[vStat] || STATUS_META.none;
        const lateMark = (emp.attSrc && emp.attSrc[attDate] === 'geo-late')
          ? '<div class="text-[10px] font-extrabold text-amber-700 mt-0.5">اتسجل متأخر من الموبايل</div>' : '';""", 'attendance: late mark var')


# ================= 29 Dec: النسخة الاحتياطية الأسبوعية =================
rep("""            <button type="button" id="reportBtn" class="text-[10px] font-bold text-indigo-600 underline">تقرير الشهر</button>""",
"""            <button type="button" id="reportBtn" class="text-[10px] font-bold text-indigo-600 underline">تقرير الشهر</button>
            <button type="button" id="backupBtn" class="text-[10px] font-bold text-indigo-600 underline">نسخة احتياطية</button>""", 'alerts header: backup button')

rep("""  <div id="noteModal" class="fixed inset-0 z-[56] hidden""",
"""  <div id="backupModal" class="fixed inset-0 z-[57] hidden items-center justify-center bg-slate-900/50 p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-4 shadow-xl max-h-[92vh] overflow-y-auto">
      <div class="flex items-center justify-between gap-2 mb-2">
        <h3 class="text-base font-extrabold text-slate-900">النسخ الاحتياطية</h3>
        <button type="button" data-close-modal="backupModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <button type="button" id="backupNowBtn" class="w-full py-2.5 rounded-xl bg-indigo-600 text-white text-xs font-extrabold">خد نسخة دلوقتي</button>
      <div id="backupList" class="mt-3 space-y-1.5 text-xs"></div>
      <p class="text-[10px] text-slate-400 mt-3 leading-relaxed">نسخة تلقائية كل أسبوع (الأحد ٢ الفجر) — بنحتفظ بآخر ٨ نسخ. النسخة فيها الموظفين وكل أيام الحضور والإجازات والجدول والملاحظات وأيام التأكيد. أكواد الدخول مش بتتحفظ وبتفضل زي ما هي.</p>
    </div>
  </div>
  <div id="noteModal" class="fixed inset-0 z-[56] hidden""", 'backup modal')

rep("""    // ====== ملاحظات المدير ======""",
"""    // ====== النسخ الاحتياطية ======
    let backupRows = [];
    function fmtBackupDate(ts) {
      try { return new Intl.DateTimeFormat('ar-EG', { timeZone: 'Africa/Cairo', dateStyle: 'medium', timeStyle: 'short' }).format(new Date(ts)); } catch (e) { return ts; }
    }
    async function loadBackups() {
      try {
        const res = await apiRpc('app_backup_list', { p_team: TEAM_ID, p_code: sessionCode });
        backupRows = (res && res.ok && res.backups) ? res.backups : [];
      } catch (e) { backupRows = []; }
      renderBackups();
    }
    function renderBackups() {
      const box = document.getElementById('backupList');
      if (!box) return;
      box.innerHTML = backupRows.length ? backupRows.map(function (b) {
        return '<div class="rounded-xl border border-slate-200 px-3 py-2">'
          + '<div class="flex items-center justify-between gap-2"><span class="font-extrabold text-slate-800">' + fmtBackupDate(b.created_at) + '</span>'
          + '<span class="text-[10px] font-bold text-slate-400">' + Math.round((b.bytes || 0) / 1024) + ' كيلو</span></div>'
          + '<div class="flex items-center gap-3 mt-1">'
          + '<button type="button" data-backup-dl="' + b.id + '" class="text-[11px] font-extrabold text-indigo-600 underline">تحميل CSV</button>'
          + '<button type="button" data-backup-restore="' + b.id + '" class="text-[11px] font-extrabold text-rose-600 underline">رجوع للنسخة دي</button>'
          + '</div></div>';
      }).join('') : '<div class="text-[11px] text-slate-400 font-bold">مفيش نسخ لسه.</div>';
    }
    function backupToCsv(p) {
      const rows = [];
      const push = function (a) { rows.push(a.map(function (v) { return '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"'; }).join(',')); };
      push(['النوع', 'الموظف', 'الاسم', 'التاريخ', 'الحالة', 'ملاحظات']);
      const emps = ((p.state || {}).employees) || [];
      emps.forEach(function (e) {
        push(['موظف', e.id, e.name, '', '', (e.role || '') + ' · ' + (e.dept || '')]);
        Object.keys(e.att || {}).forEach(function (d) { push(['حضور', e.id, e.name, d, (STATUS_META[e.att[d]] || {}).label || e.att[d], ((e.attSrc || {})[d] === 'geo-late') ? 'اتسجل متأخر' : ((e.attSrc || {})[d] === 'geo' ? 'من الموقع' : '')]); });
        const weeks = e.weeks || {};
        Object.keys(weeks).forEach(function (w) { push(['جدول', e.id, e.name, w, (weeks[w] || []).join(' '), 'أسبوع يبدأ ' + w]); });
      });
      ((p.state || {}).leaves || []).forEach(function (l) {
        const emp = emps.filter(function (x) { return x.id === l.empId; })[0];
        push(['إجازة', l.empId, emp ? emp.name : '', (l.from || '') + ' → ' + (l.to || ''), l.status || '', l.type || '']);
      });
      (p.notes || []).forEach(function (n) {
        const emp = emps.filter(function (x) { return x.id === n.emp_id; })[0];
        push(['ملاحظة', n.emp_id, emp ? emp.name : '', String(n.created_at || '').slice(0, 10), n.read_at ? 'اتقريت' : 'لسه', n.body || '']);
      });
      (p.locks || []).forEach(function (l) { push(['تأكيد يوم', '', '', l.day, l.reopened_at ? 'اتفتح' : 'متأكد', '']); });
      return String.fromCharCode(65279) + rows.join(String.fromCharCode(13, 10));
    }
    async function downloadBackup(id) {
      try {
        const res = await apiRpc('app_backup_get', { p_team: TEAM_ID, p_code: sessionCode, p_id: Number(id) });
        if (!res || res.ok !== true) { showToast('النسخة مااتقرتش'); return; }
        const csv = backupToCsv(res.payload || {});
        const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = 'نسخة-دفتر-الفريق-' + id + '.csv';
        document.body.appendChild(a); a.click(); a.remove();
        showToast('النسخة اتحملت');
      } catch (e) { showToast('مفيش نت — النسخة مااتحملتش'); }
    }
    async function restoreBackup(id) {
      if (!window.confirm('هترجع البيانات زي ما كانت في النسخة دي. أي تغيير بعدها هيتشال. متأكد؟')) return;
      try {
        const res = await apiRpc('app_backup_restore', { p_team: TEAM_ID, p_code: sessionCode, p_id: Number(id) });
        if (!res || res.ok !== true) { showToast('الرجوع مااتعملش'); return; }
        await refreshFromServer(true, true);
        await loadBackups();
        renderAll();
        showToast('البيانات رجعت للنسخة دي');
      } catch (e) { showToast('مفيش نت — الرجوع مااتعملش'); }
    }
    // ====== ملاحظات المدير ======""", 'backup logic')

rep("""    document.getElementById('reportBtn').addEventListener('click', function () {""",
"""    document.getElementById('backupBtn').addEventListener('click', function () {
      openModal('backupModal');
      loadBackups();
    });
    document.getElementById('backupNowBtn').addEventListener('click', async function () {
      try {
        const res = await apiRpc('app_backup_now', { p_team: TEAM_ID, p_code: sessionCode });
        if (!res || res.ok !== true) { showToast('النسخة مااتاخدتش'); return; }
        await loadBackups();
        showToast('اتاخدت نسخة جديدة');
      } catch (e) { showToast('مفيش نت — النسخة مااتاخدتش'); }
    });
    document.addEventListener('click', function (ev) {
      const dl = ev.target.closest('[data-backup-dl]');
      if (dl) { downloadBackup(dl.getAttribute('data-backup-dl')); return; }
      const rs = ev.target.closest('[data-backup-restore]');
      if (rs) { restoreBackup(rs.getAttribute('data-backup-restore')); }
    });
    document.getElementById('reportBtn').addEventListener('click', function () {""", 'backup wiring')

# ================= 29 Dec: نظرة عامة أبسط وأصغر (شكل هادي ومنظم) =================
# طلبه: البلاطات فوق أصغر، الكارت اللي فيه العدادات أصغر، والشيفت شارت يتشال،
# وأسماء الموظفين تحت تبقى أيقونة واحدة تفتح القايمة. مفيش رقم بيتشال.

# 1) الشيفت شارت بيتشال بالكامل، ومكانه زرار واحد للـ«الموظفين»
_ch_s = out.index('      <!-- Chart + Quick Status -->')
_ch_e = out.index('      <!-- Pending Leaves Preview -->')
TEAM_BTN = '''      <!-- الموظفين: زرار واحد بيفتح القايمة -->
      <div class="bg-white rounded-2xl border border-slate-200 p-2.5 shadow-sm">
        <button type="button" id="teamListBtn" class="w-full flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
          <span class="flex items-center gap-2 min-w-0">
            <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" data-lucide="users" class="lucide lucide-users w-4 h-4 text-slate-600"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
            <span class="text-xs font-extrabold text-slate-800">الموظفين</span>
          </span>
          <span class="flex items-center gap-1.5 shrink-0">
            <span id="teamListCount" class="text-[10px] font-bold text-slate-500">— موظف</span>
            <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-3.5 h-3.5 text-slate-400"><path d="m15 18-6-6 6-6"></path></svg>
          </span>
        </button>
      </div>

'''
out = out[: _ch_s] + TEAM_BTN + out[_ch_e :]
print('chart removed:', 'attendanceChart' not in out.split('<!-- Pending Leaves Preview -->')[0][-4000:])

# 2) بلاطات الأرقام فوق: أصغر وأهدى، نفس الأرقام
_k_s = out.index('      <!-- KPI Cards -->')
_k_e = out.index('      <!-- سجّلوا حضور النهارده + جوه النطاق دلوقتي -->')
kpi = out[_k_s:_k_e]
kpi = kpi.replace('gap-3 sm:gap-4', 'gap-2')
kpi = kpi.replace(' p-4 shadow-sm', ' p-2.5 shadow-sm')
kpi = kpi.replace('flex items-center justify-between mb-2', 'flex items-center justify-between mb-1')
kpi = kpi.replace('w-8 h-8 rounded-xl', 'w-6 h-6 rounded-xl')
kpi = kpi.replace('w-4 h-4', 'w-3 h-3')
kpi = kpi.replace('text-2xl sm:text-3xl font-extrabold', 'text-lg sm:text-xl font-extrabold')
kpi = kpi.replace('text-xs font-bold', 'text-[10px] font-bold')
kpi = kpi.replace('text-[11px] text-slate-500 mt-1', 'text-[10px] text-slate-500 mt-0.5')
kpi = kpi.replace('text-[11px] text-emerald-600 font-semibold mt-1', 'text-[9px] text-emerald-600 font-semibold mt-0.5')
kpi = kpi.replace('text-[11px] text-amber-600 mt-1', 'text-[9px] text-amber-600 mt-0.5')
out = out[:_k_s] + kpi + out[_k_e:]

# 3) الكارت اللي فوق اللي فيه العدادات (حضور النهارده + الدخول): أصغر
out = out.replace('<div id="presenceCard" class="hidden bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">',
                  '<div id="presenceCard" class="hidden bg-white rounded-2xl border border-slate-200 p-2.5 shadow-sm">')
out = out.replace('<div id="loginCard" class="hidden bg-white rounded-2xl border border-slate-200 p-3.5 shadow-sm">',
                  '<div id="loginCard" class="hidden bg-white rounded-2xl border border-slate-200 p-2.5 shadow-sm">')
out = out.replace('id="presenceBtn" class="mt-2 w-full flex items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2"',
                  'id="presenceBtn" class="mt-1.5 w-full flex items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-2.5 py-1.5"')
out = out.replace('id="loginBtn" class="mt-2 w-full flex items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2"',
                  'id="loginBtn" class="mt-1.5 w-full flex items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-2.5 py-1.5"')
out = out.replace('class="text-[10px] text-slate-400 mt-1.5 leading-relaxed"', 'class="text-[9px] text-slate-400 mt-1 leading-relaxed"')

# 4) مسافات النظرة العامة: أهدى
out = out.replace('<section id="tab-overview" class="tab-panel fade-in space-y-5">',
                  '<section id="tab-overview" class="tab-panel fade-in space-y-3">')
out = out.replace('<div id="mgrAlertsCard" class="hidden bg-white rounded-2xl border border-amber-200 p-4 shadow-sm">',
                  '<div id="mgrAlertsCard" class="hidden bg-white rounded-2xl border border-amber-200 p-3 shadow-sm">')
out = out.replace('<div class="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-sm">\n        <div class="flex flex-wrap items-center justify-between gap-2 mb-3">\n          <div>\n            <h2 class="text-sm sm:text-base font-extrabold text-slate-900">آخر طلبات الإجازات</h2>',
                  '<div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">\n        <div class="flex flex-wrap items-center justify-between gap-2 mb-2">\n          <div>\n            <h2 class="text-sm font-extrabold text-slate-900">آخر طلبات الإجازات</h2>')

# 5) نافذة الموظفين (زي نافذة «جوه الفندق دلوقتي»)
rep('''  <div id="empCodeModal"''',
'''  <div id="teamModal" class="fixed inset-0 z-50 hidden items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
    <div class="bg-white rounded-2xl max-w-sm w-full p-5 shadow-xl fade-in">
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-base font-extrabold text-slate-900">الموظفين</h3>
        <button type="button" data-close-modal="teamModal" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500">إغلاق</button>
      </div>
      <div id="teamList" class="space-y-2 text-xs max-h-[55vh] overflow-y-auto"></div>
      <button type="button" id="teamOpenAttendance" class="mt-3 w-full py-2 rounded-xl border border-slate-200 text-xs font-extrabold text-slate-700">افتح شاشة الحضور</button>
    </div>
  </div>
  <div id="empCodeModal"''', 'team modal markup')

# 6) القايمة بقت في النافذة
rep("""    function renderOverviewLists() {
      const teamEl = document.getElementById('overviewTeamList');""",
"""    function renderOverviewLists() {
      const teamEl = document.getElementById('teamList');
      const cntEl = document.getElementById('teamListCount');
      if (cntEl) cntEl.textContent = state.employees.length + ' موظف';""", 'team list into modal')

rep("""    document.getElementById('presenceBtn').addEventListener('click', function () { renderPresenceList(); openModal('presenceModal'); });""",
"""    document.getElementById('presenceBtn').addEventListener('click', function () { renderPresenceList(); openModal('presenceModal'); });
    document.getElementById('teamListBtn').addEventListener('click', function () { renderOverviewLists(); openModal('teamModal'); });
    document.getElementById('teamOpenAttendance').addEventListener('click', function () { closeModal('teamModal'); setTab('attendance'); });""", 'team button wiring')

# ================= 29 Dec (2): البلاطات بشكل أوضح + شاشة الموظف بنفس الهدوء =================

_k_s = out.index('      <!-- KPI Cards -->')
_k_e = out.index('      <!-- سجّلوا حضور النهارده + جوه النطاق دلوقتي -->')
def _tile(border, label, lab_cls, icon_cls, icon_path, num_id, num_cls, sub, sub_cls):
    return f'''        <div class="bg-white rounded-2xl border {border} p-2.5 shadow-sm">
          <div class="flex items-center gap-1.5">
            <span class="w-5 h-5 rounded-lg {icon_cls} flex items-center justify-center shrink-0"><svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-3 h-3">{icon_path}</svg></span>
            <span class="text-[10px] font-bold {lab_cls} truncate">{label}</span>
          </div>
          <div id="{num_id}" class="mt-1 text-xl font-extrabold {num_cls} leading-none">0</div>
          <div class="{sub_cls} text-[9px] leading-tight mt-1">{sub}</div>
        </div>
'''
KPI_NEW = '      <!-- KPI Cards -->\n      <div class="grid grid-cols-2 lg:grid-cols-4 gap-2">\n' + \
  _tile('border-slate-200', 'إجمالي الموظفين', 'text-slate-500', 'bg-slate-100 text-slate-600',
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path>',
        'kpiTotal', 'text-slate-900', 'نشط على القوة', 'text-slate-400') + \
  _tile('border-emerald-100', 'شغل النهارده', 'text-emerald-700', 'bg-emerald-50 text-emerald-600',
        '<path d="M21.801 10A10 10 0 1 1 17 3.335"></path><path d="m9 11 3 3L22 4"></path>',
        'kpiPresent', 'text-emerald-700', '<span id="kpiPresentPct">— من الفريق</span>', 'text-emerald-600 font-bold') + \
  _tile('border-indigo-100', 'إجازات اليوم', 'text-indigo-700', 'bg-indigo-50 text-indigo-600',
        '<circle cx="12" cy="12" r="10"></circle><line x1="12" x2="12" y1="8" y2="12"></line><line x1="12" x2="12.01" y1="16" y2="16"></line>',
        'kpiLeaveToday', 'text-indigo-700', '<span id="kpiOffToday">راحة النهارده: 0</span>', 'text-slate-400') + \
  _tile('border-amber-100', 'طلبات معلقة', 'text-amber-700', 'bg-amber-50 text-amber-600',
        '<circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline>',
        'kpiPendingLeaves', 'text-amber-700', 'تحتاج مراجعة المدير', 'text-amber-600') + \
  '      </div>\n\n'
out = out[: _k_s] + KPI_NEW + out[_k_e :]

_old_alerts = out[out.index('      <div id="mgrAlertsCard"'): out.index('      <!-- KPI Cards -->')]
NEW_TOP = '''      <div id="mgrToolsRow" class="hidden">
        <div class="flex items-center justify-center gap-2.5 text-[10px] font-bold">
          <button type="button" id="reportBtn" class="text-indigo-600">تقرير الشهر</button>
          <span class="text-slate-300">·</span>
          <button type="button" id="backupBtn" class="text-indigo-600">نسخة احتياطية</button>
          <span class="text-slate-300">·</span>
          <button type="button" id="notifyBtn" class="text-indigo-600">تنبيهات الموبايل</button>
        </div>
      </div>
      <div id="mgrAlertsCard" class="hidden bg-white rounded-2xl border border-amber-200 p-3 shadow-sm">
        <div class="text-[10px] font-bold text-amber-700 mb-1.5">محتاج مراجعتك</div>
        <div id="mgrAlertsList" class="space-y-1.5 text-xs"></div>
      </div>
'''
out = out.replace(_old_alerts, NEW_TOP, 1)

rep("""      const card = document.getElementById('mgrAlertsCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      if (!isMgr) return;""",
"""      const card = document.getElementById('mgrAlertsCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      const tools = document.getElementById('mgrToolsRow');
      if (tools) tools.classList.toggle('hidden', !isMgr);
      if (!isMgr) { card.classList.add('hidden'); return; }""", 'alerts: tools row')

rep("""      if (!all.length) {
        box.innerHTML = '<div class="text-[11px] font-bold text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-1.5">مفيش تنبيهات دلوقتي — كل حاجة متسجلة.</div>';
      } else {""",
"""      card.classList.toggle('hidden', !all.length);
      if (!all.length) {
        box.innerHTML = '';
      } else {""", 'alerts: hide empty card')

rep('''        <div class="mt-1">
          دوس على حالة كل موظف في عمود «تحديث الحالة»:''',
'''        <div id="attMgrHint" class="mt-1">
          دوس على حالة كل موظف في عمود «تحديث الحالة»:''', 'att explainer: manager hint id')
rep('''          الجدول الأسبوعي خطة بس ومش بيأثر على الرصيد.
        </div>''',
'''          الجدول الأسبوعي خطة بس ومش بيأثر على الرصيد.
        </div>
        <div id="attEmpHint" class="mt-1 hidden">
          حالتك بتتسجل لوحدها من التطبيق وانت جوه الفندق. الجدول الأسبوعي خطة بس ومش بيأثر على الرصيد.
        </div>''', 'att explainer: employee hint')

rep('''      <div class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">''',
'''      <div id="attFilterCard" class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">''', 'att filter card id')

rep('''                <th class="px-4 py-3">تحديث الحالة</th>''',
'''                <th id="attActionsTh" class="px-4 py-3">تحديث الحالة</th>''', 'att actions th id')

rep("""      const toggle = document.getElementById('roleToggle');
      if (toggle) toggle.classList.toggle('hidden', sessionRole !== 'manager');""",
"""      const toggle = document.getElementById('roleToggle');
      if (toggle) toggle.classList.toggle('hidden', sessionRole !== 'manager');
      const fCard = document.getElementById('attFilterCard');
      if (fCard) fCard.classList.toggle('hidden', !mgrSession);
      const aTh = document.getElementById('attActionsTh');
      if (aTh) aTh.classList.toggle('hidden', !mgrSession);
      const mHint = document.getElementById('attMgrHint');
      if (mHint) mHint.classList.toggle('hidden', !mgrSession);
      const eHint = document.getElementById('attEmpHint');
      if (eHint) eHint.classList.toggle('hidden', mgrSession);""", 'employee attendance: hide manager bits')

_a_s = out.index('    <section id="tab-attendance"')
_a_e = out.index('    <section id="tab-schedule"')
att = out[_a_s:_a_e]
att = att.replace('class="tab-panel hidden fade-in space-y-4"', 'class="tab-panel hidden fade-in space-y-3"')
att = att.replace(' p-4 shadow-sm', ' p-3 shadow-sm')
out = out[:_a_s] + att + out[_a_e:]

# ================= 29 Dec (3): شاشة الموظف — كارت واحد لحالته بدل جدول فاضي =================

# 1) كارت الموظف + إخفاء الجدول للموظف
rep('''      <div id="attFilterCard" class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">''',
'''      <div id="myDayCard" class="hidden"></div>
      <div id="attFilterCard" class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">''', 'my day card slot')

rep('''      <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-right border-collapse">''',
'''      <div id="attTableCard" class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-right border-collapse">''', 'att table card id')

# 2) الموظف: مفيش جدول ولا فلتر — كارت حالته هو
rep('''    function renderAttendanceTable() {
      const q = (document.getElementById('attSearch').value || '').trim().toLowerCase();''',
'''    function renderMyDayCard(emp) {
      const card = document.getElementById('myDayCard');
      if (!card) return;
      if (!emp) { card.classList.add('hidden'); card.innerHTML = ''; return; }
      const idx = state.employees.findIndex(e => e.id === emp.id);
      const vStat = statusOn(emp, attDate);
      const meta = STATUS_META[vStat] || STATUS_META.none;
      const src = (emp.attSrc || {})[attDate];
      const srcTxt = src === 'geo' ? 'اتسجل من الموقع' : (src === 'geo-late' ? 'اتسجل من الموقع — متأخر' : (src === 'manual' ? 'سجّله المدير' : ''));
      card.classList.remove('hidden');
      card.innerHTML = `
        <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              ${avatarHTML(emp, idx < 0 ? 0 : idx, 'w-8 h-8', 'rounded-full', 'text-xs')}
              <div class="min-w-0">
                <div class="text-sm font-extrabold text-slate-900 truncate">${emp.name}</div>
                <div class="text-[10px] text-slate-500 truncate">${emp.role}</div>
              </div>
            </div>
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold border ${meta.badge} shrink-0">
              <span class="w-1.5 h-1.5 rounded-full ${meta.dot}"></span>${meta.label}
            </span>
          </div>
          <div class="mt-2 grid grid-cols-2 gap-2">
            <div class="rounded-xl bg-slate-50 px-2.5 py-1.5">
              <div class="text-[9px] font-bold text-slate-400">وقت الحضور</div>
              <div class="text-xs font-extrabold text-slate-800 mt-0.5">${emp.checkIn || '—'}</div>
            </div>
            <div class="rounded-xl bg-slate-50 px-2.5 py-1.5">
              <div class="text-[9px] font-bold text-slate-400">رصيد الإجازة</div>
              <div class="text-xs font-extrabold text-slate-800 mt-0.5">${balanceCellHTML(emp, true)}</div>
            </div>
          </div>
          ${srcTxt ? `<div class="text-[9px] font-bold text-slate-400 mt-1.5">${srcTxt}</div>` : ''}
        </div>`;
    }

    function renderAttendanceTable() {
      const isMgrNow = state.role === 'manager';
      const tableCard = document.getElementById('attTableCard');
      const dayCard = document.getElementById('myDayCard');
      if (!isMgrNow) {
        if (tableCard) tableCard.classList.add('hidden');
        if (dayCard) dayCard.classList.remove('hidden');
        renderMyDayCard(state.employees.length === 1 ? state.employees[0] : (getEmp(sessionEmp) || state.employees[0]));
        return;
      }
      if (tableCard) tableCard.classList.remove('hidden');
      if (dayCard) { dayCard.classList.add('hidden'); dayCard.innerHTML = ''; }
      const q = (document.getElementById('attSearch').value || '').trim().toLowerCase();''', 'employee day card render')

# 3) نص البانر للموظف يوصف اللي بيشوفه فعلاً
rep("""        document.getElementById('roleNoticeText').innerHTML = '<strong>وضع الموظف مفعّل:</strong> تقدر تشوف حالة الفريق، الجدول الأسبوعي، وتقدّم طلب إجازة جديدة.';""",
"""        document.getElementById('roleNoticeText').innerHTML = '<strong>وضع الموظف مفعّل:</strong> بتشوف حضورك ورصيدك وطلباتك، والجدول الأسبوعي. مش بتشوف بيانات حد تاني.';""", 'employee banner text')

# ================= 29 Dec (4): تفاصيل الشكل — رصيد مختصر في كارت الموظف، وصندوق الشرح أهدى =================

rep("""            <div class="rounded-xl bg-slate-50 px-2.5 py-1.5">
              <div class="text-[9px] font-bold text-slate-400">رصيد الإجازة</div>
              <div class="text-xs font-extrabold text-slate-800 mt-0.5">${balanceCellHTML(emp, true)}</div>
            </div>""",
"""            <div class="rounded-xl bg-slate-50 px-2.5 py-1.5">
              <div class="text-[9px] font-bold text-slate-400">رصيد الإجازة</div>
              <div class="mt-0.5 leading-tight">${myBalanceHTML(emp)}</div>
            </div>""", 'my day card: compact balance')

rep("""    function renderMyDayCard(emp) {""",
"""    function myBalanceHTML(emp) {
      const b = balanceOf(emp);
      if (!b.started) {
        return '<span class="text-xs font-extrabold text-slate-800">' + b.base + ' يوم</span>'
          + '<div class="text-[9px] font-bold text-indigo-600">الخصم يبدأ 1 يناير</div>';
      }
      if (!b.known) return '<span class="text-xs font-extrabold text-slate-400">لسه</span>';
      const cls = b.remaining > 0 ? 'text-emerald-700' : (b.remaining === 0 ? 'text-amber-600' : 'text-rose-600');
      return '<span class="text-xs font-extrabold ' + cls + '">' + b.remaining + '</span>'
        + '<span class="text-[9px] font-bold text-slate-400 whitespace-nowrap"> من ' + b.base + '</span>';
    }

    function renderMyDayCard(emp) {""", 'myBalanceHTML helper')

# صندوق الشرح: أبيض هادي بدل الأزرق الكبير
rep('''      <div class="bg-indigo-50/70 border border-indigo-100 rounded-2xl px-4 py-3 text-[11px] sm:text-xs text-indigo-900 leading-relaxed">
        <span class="font-extrabold">حالة اليوم بتتحدد من هنا بس</span>
        <span class="text-indigo-500 font-bold">·</span>''',
'''      <div class="bg-white border border-slate-200 rounded-2xl px-3 py-2.5 text-[10px] text-slate-500 leading-relaxed">
        <span class="font-extrabold text-slate-800">حالة اليوم بتتحدد من هنا بس</span>
        <span class="text-slate-300 font-bold">·</span>''', 'explainer: calm box')

rep("""          startNote.className = 'mt-1.5 font-extrabold text-emerald-700';""",
"""          startNote.className = 'mt-1.5 font-bold text-emerald-700';""", 'start note: calmer emerald')
rep("""          startNote.className = 'mt-1.5 font-extrabold text-rose-700';""",
"""          startNote.className = 'mt-1.5 font-bold text-amber-700';""", 'start note: calmer amber')

# ================= 29 Dec (5): العدادات في كارت واحد بدل اتنين =================
_c_s = out.index('      <div id="presenceCard"')
_c_e = out.index('      <!-- الموظفين: زرار واحد بيفتح القايمة -->')
COUNTERS = '''      <div id="countersCard" class="hidden bg-white rounded-2xl border border-slate-200 p-2.5 shadow-sm">
        <div id="presenceCard" class="hidden">
          <div class="flex items-center justify-between gap-2">
            <span class="text-[10px] font-bold text-slate-500">سجّلوا حضور النهارده</span>
            <span id="presTodayLine" class="text-[11px] font-extrabold text-slate-900">— من —</span>
          </div>
          <button type="button" id="presenceBtn" class="mt-1 w-full flex items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-2.5 py-1.5">
            <span class="text-[11px] font-extrabold text-emerald-800">جوه الفندق دلوقتي: <span id="presInsideLine">— من —</span></span>
            <span class="text-[10px] font-bold text-emerald-700 underline">اعرف مين</span>
          </button>
          <div class="text-[9px] text-slate-400 mt-1">نبضة من أقل من 5 دقايق · مفيش إحداثيات بتتخزن.</div>
        </div>
        <div id="loginCard" class="hidden mt-2 pt-2 border-t border-slate-100">
          <div class="flex items-center justify-between gap-2">
            <span class="text-[10px] font-bold text-slate-500">دخلوا النهارده</span>
            <span id="loginTodayLine" class="text-[11px] font-extrabold text-slate-900">— من —</span>
          </div>
          <button type="button" id="loginBtn" class="mt-1 w-full flex items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-2.5 py-1.5">
            <span class="text-[11px] font-extrabold text-indigo-800">دخلوا الأسبوع ده: <span id="loginWeekLine">— من —</span></span>
            <span class="text-[10px] font-bold text-indigo-700 underline">اعرف مين</span>
          </button>
          <div id="loginFlags" class="hidden mt-1.5 rounded-xl border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[10px] font-bold text-amber-800 leading-relaxed"></div>
          <div class="text-[9px] text-slate-400 mt-1">للمتابعة بس — مش بيمنع حد.</div>
        </div>
      </div>

'''
out = out[: _c_s] + COUNTERS + out[_c_e :]

rep("""    function renderPresence() {
      const card = document.getElementById('presenceCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      if (!isMgr) return;""",
"""    function syncCountersCard() {
      const cc = document.getElementById('countersCard');
      if (!cc) return;
      const p = document.getElementById('presenceCard');
      const l = document.getElementById('loginCard');
      const any = (p && !p.classList.contains('hidden')) || (l && !l.classList.contains('hidden'));
      cc.classList.toggle('hidden', !any);
    }
    function renderPresence() {
      const card = document.getElementById('presenceCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      syncCountersCard();
      if (!isMgr) return;""", 'counters: presence sync')

rep("""    function renderLogins() {
      const card = document.getElementById('loginCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      if (!isMgr) return;""",
"""    function renderLogins() {
      const card = document.getElementById('loginCard');
      if (!card) return;
      const isMgr = sessionRole === 'manager';
      card.classList.toggle('hidden', !isMgr);
      syncCountersCard();
      if (!isMgr) return;""", 'counters: login sync')

# اسم البلاطة يفضل واضح
out = out.replace('<span class="text-[10px] font-bold text-amber-700 truncate">طلبات معلقة</span>',
                  '<span class="text-[10px] font-bold text-amber-700 truncate">طلبات إجازة</span>')
# سطر الرصيد في كارت الموظف يبقى سطر واحد
out = out.replace("""+ '<div class="text-[9px] font-bold text-indigo-600">الخصم يبدأ 1 يناير</div>';""",
                  """+ '<div class="text-[9px] font-bold text-indigo-600 whitespace-nowrap">من 1 يناير</div>';""")

# ================= 29 Dec (6): شاشة الموظف بقت كارت واحد بس =================

# 1) كارت الموظف يبقى أول حاجة في الشاشة
_md = '      <div id="myDayCard" class="hidden"></div>'
_sec = '    <section id="tab-attendance" class="tab-panel hidden fade-in space-y-3">'
assert out.count(_md) == 1 and out.count(_sec) == 1
out = out.replace(_md, '', 1)
out = out.replace(_sec, _sec + '\n' + _md, 1)

# 2) اللي بيتشال من شاشة الموظف: شريط الأيام والتاريخ، وصندوق الشرح
rep('''      <div class="bg-white border border-slate-200 rounded-2xl px-3 py-2.5 text-[10px] text-slate-500 leading-relaxed">''',
'''      <div id="attHintBox" class="bg-white border border-slate-200 rounded-2xl px-3 py-2.5 text-[10px] text-slate-500 leading-relaxed">''', 'hint box id')
rep('''      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <button id="attPrevDay"''',
'''      <div id="attDayNav" class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <button id="attPrevDay"''', 'day nav id')

# 3) كارت الإجازات: للموظف يبقى طلباته بس (الرصيد بقى في كارت حالته)
rep('''      <div id="myLeaveCard" class="hidden bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <div>
            <div class="text-[11px] font-bold text-slate-500">رصيد إجازاتك</div>''',
'''      <div id="myLeaveCard" class="hidden bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
        <div class="flex items-center justify-between gap-2">
          <div id="myLeaveBalBox">
            <div class="text-[11px] font-bold text-slate-500">رصيد إجازاتك</div>''', 'leave card: balance box id')
rep('''          <button type="button" id="myLeaveBtn" class="px-3 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold shrink-0">طلب إجازة</button>''',
'''          <div id="myLeaveTitleEmp" class="hidden text-xs font-extrabold text-slate-800">طلباتك</div>
          <button type="button" id="myLeaveBtn" class="px-3 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold shrink-0">طلب إجازة</button>''', 'leave card: employee title')

rep("""      const eHint = document.getElementById('attEmpHint');
      if (eHint) eHint.classList.toggle('hidden', mgrSession);""",
"""      const eHint = document.getElementById('attEmpHint');
      if (eHint) eHint.classList.toggle('hidden', mgrSession);
      const dayNav = document.getElementById('attDayNav');
      if (dayNav) dayNav.classList.toggle('hidden', !mgrSession);
      const hintBox = document.getElementById('attHintBox');
      if (hintBox) hintBox.classList.toggle('hidden', !mgrSession);
      const balBox = document.getElementById('myLeaveBalBox');
      if (balBox) balBox.classList.toggle('hidden', !mgrSession);
      const leaveTitle = document.getElementById('myLeaveTitleEmp');
      if (leaveTitle) leaveTitle.classList.toggle('hidden', mgrSession);""", 'employee screen: strip manager bits')

# الشيفت شارت اتشال، فمكتبة الرسم مش محتاجة تتحمل على الموبايل
_chart_cdn = '  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js" crossorigin="anonymous"></script>'
if _chart_cdn in out:
    out = out.replace(_chart_cdn, '  <!-- chart.js اتشال مع الشيفت شارت -->')

# ================= 29 Dec: تبديل الشيفت (موظف يطلب → زميل يوافق → مدير يعتمد) =================

rep("""          <div id="myLeaveTitleEmp" class="hidden text-xs font-extrabold text-slate-800">طلباتك</div>
          <button type="button" id="myLeaveBtn" class="px-3 py-2 rounded-xl bg-indigo-600 text-white text-xs font-bold shrink-0">طلب إجازة</button>""",
"""          <div id="myLeaveTitleEmp" class="hidden text-xs font-extrabold text-slate-800">طلباتك</div>
          <div class="flex items-center gap-1.5 shrink-0">
            <button type="button" id="mySwapBtn" class="px-2.5 py-2 rounded-xl border border-slate-300 bg-white text-slate-700 text-[11px] font-bold">تبديل شيفت</button>
            <button type="button" id="myLeaveBtn" class="px-2.5 py-2 rounded-xl bg-indigo-600 text-white text-[11px] font-bold">طلب إجازة</button>
          </div>""", 'swap: requests header buttons')

rep("""        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>""",
"""        <div id="myCarryNote" class="hidden mt-2 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[10px] font-extrabold text-amber-800 leading-relaxed">رصيد الإجازة لسه مش متحمّل — الأرقام مش نهائية.</div>
        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>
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

# ================= 29 Dec: اللون الكحلي + الذهبي الدافي (اختيار صاحب العمل: «الأزرق أحلى») =================
NAVY_PALETTE = """<style id="palette-navy">
/* ===== كحلي هادي + ذهبي دافي على أبيض ===== */
body { background-color:#FFFFFF !important; color:#1F2933 !important; }
#authScreen { background:#F7F9FB !important; }
.bg-white { background-color:#FFFFFF !important; }
.bg-slate-50 { background-color:#F7F9FB !important; }
.bg-slate-100 { background-color:#EEF2F6 !important; }
.border-slate-200 { border-color:#E1E7ED !important; }
.border-slate-100 { border-color:#EDF1F5 !important; }
.text-slate-900 { color:#1F2933 !important; }
.text-slate-800 { color:#2A3540 !important; }
.text-slate-700 { color:#3A4652 !important; }
.text-slate-600 { color:#4E5B68 !important; }
.text-slate-500 { color:#66737F !important; }
.text-slate-400 { color:#8B96A1 !important; }
.text-slate-300 { color:#B3BCC5 !important; }

/* الكحلي: الأساس */
.bg-indigo-600 { background-color:#16324F !important; }
.hover\\:bg-indigo-700:hover { background-color:#0F2438 !important; }
.bg-indigo-50 { background-color:#EDF2F7 !important; }
.bg-indigo-100 { background-color:#E2EAF2 !important; }
.text-indigo-600, .text-indigo-700, .text-indigo-800, .text-indigo-900 { color:#16324F !important; }
.border-indigo-100 { border-color:#E0E8F0 !important; }
.border-indigo-200 { border-color:#D2DDE8 !important; }
.tab-btn.active { background-color:#16324F !important; box-shadow:0 2px 8px rgba(22,50,79,.20) !important; }
.tab-btn.active, .tab-btn.active * { color:#FFFFFF !important; }

/* الذهبي: للانتظار والتنبيه بس */
.bg-amber-50 { background-color:#FBF6EA !important; }
.bg-amber-100 { background-color:#F6EEDB !important; }
.text-amber-600, .text-amber-700, .text-amber-800 { color:#8A6A1E !important; }
.border-amber-200 { border-color:#EBDFC2 !important; }
.border-amber-300 { border-color:#DFCFA6 !important; }
.bg-amber-500, .bg-amber-600 { background-color:#B08D3F !important; }

/* شغل */
.bg-emerald-50 { background-color:#EDF5F0 !important; }
.bg-emerald-100 { background-color:#E3EFE8 !important; }
.text-emerald-600, .text-emerald-700, .text-emerald-800 { color:#2C6B4F !important; }
.border-emerald-200 { border-color:#CFE3D8 !important; }

/* إجازة */
.bg-sky-50 { background-color:#EDF3F8 !important; }
.text-sky-700 { color:#2F5D7C !important; }
.border-sky-200 { border-color:#D5E2EC !important; }

/* رفض */
.bg-rose-50 { background-color:#FBF0F1 !important; }
.text-rose-600, .text-rose-700 { color:#9B3B47 !important; }
.border-rose-200 { border-color:#F0D9DC !important; }

/* كارت التبديل: رمادي كحلي هادي */
.bg-violet-50 { background-color:#F1F4F8 !important; }
.text-violet-900 { color:#1F3A56 !important; }
.border-violet-200 { border-color:#DCE4EC !important; }
</style>"""
assert out.count('</head>') == 1, 'head marker'
out = out.replace('</head>', NAVY_PALETTE + '</head>', 1)

# ================= design pass: نظام تصميم واحد (1 Jan 2027) =================
DESIGN_PASS = """<style id="design-pass">
/* ===== توكنز: مصدر واحد للألوان والمسافات والحواف ===== */
:root{
  --ds-ink:#1F2933; --ds-ink2:#4E5B68; --ds-ink3:#8B96A1;
  --ds-line:#E1E7ED; --ds-line2:#EDF1F5;
  --ds-navy:#16324F; --ds-navy2:#0F2438; --ds-gold:#B08D3F;
  --ds-r:14px; --ds-r-sm:10px;
  --ds-shadow:0 1px 2px rgba(16,24,40,.04), 0 8px 20px -12px rgba(16,24,40,.18);
  --ds-shadow-2:0 2px 4px rgba(16,24,40,.06), 0 18px 40px -20px rgba(16,24,40,.28);
}
/* 4) typography: مقياس واحد، وأرقام بعرض ثابت عشان الأوقات تتراص */
body{ line-height:1.62; }
[class*="text-[10px]"]{ font-size:11px !important; line-height:1.45 !important; }
[class*="text-[11px]"]{ font-size:12px !important; line-height:1.5 !important; }
.text-2xl{ font-size:1.55rem !important; line-height:1.25 !important; }
.text-sm{ font-size:.9rem !important; }
td, th, .font-extrabold, .font-bold{ font-variant-numeric:tabular-nums; }
/* 6+7) design system: حافة واحدة، ظل واحد، حدود واحدة */
.rounded-2xl{ border-radius:var(--ds-r) !important; }
.rounded-xl{ border-radius:12px !important; }
.rounded-lg{ border-radius:var(--ds-r-sm) !important; }
.shadow-sm{ box-shadow:var(--ds-shadow) !important; }
.shadow-xl{ box-shadow:var(--ds-shadow-2) !important; }
.border-slate-200{ border-color:var(--ds-line) !important; }
/* 3) بدون glassmorphism: الهيدر صلب */
.backdrop-blur, [class*="backdrop-blur"]{ -webkit-backdrop-filter:none !important; backdrop-filter:none !important; }
header.sticky{ background:#FFFFFF !important; box-shadow:0 1px 0 var(--ds-line); }
/* 9) أيقونات التابات بحجم وسمك واحد */
.tab-btn svg{ width:18px; height:18px; stroke-width:1.9; }
/* 13+14) مساحات لمس أكبر + حلقة تركيز واضحة */
.tab-btn{ min-height:38px; }
[data-set-status]{ min-height:32px; padding-left:10px !important; padding-right:10px !important; }
input, select, textarea{ min-height:44px; }
:focus-visible{ outline:2px solid var(--ds-navy); outline-offset:2px; border-radius:6px; }
/* 11+12) تفاعل خفيف بدل الأنيميشن */
button{ transition:transform .12s ease, background-color .12s ease, border-color .12s ease, color .12s ease; }
button:active{ transform:scale(.985); }
@media (prefers-reduced-motion: reduce){ *{ transition:none !important; animation:none !important; } }
/* 8) الجدول يتنفس */
tbody tr{ height:54px; }
/* 5) هرمية بصرية: الكارت الرئيسي أهدى من التفاصيل */
#attTableCard{ box-shadow:var(--ds-shadow); }
</style>"""
out = out.replace('</head>', DESIGN_PASS + '</head>', 1)

rep('<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="">',
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="">' + chr(10) +
    '  <link rel="preconnect" href="https://fwsyhjtuippyvfoyvxen.supabase.co" crossorigin="">' + chr(10) +
    '  <meta name="theme-color" content="#2E90D1">', 'head: theme-color + supabase preconnect')

# ================= 2 Jan 2027: ألوان صاحب العمل (أزرق فاتح أساسي + أسود + أحمر + أخضر) =================
COLOUR_PASS = """<style id="palette-lightblue">
/* ===== أزرق فاتح أساسي، نص أسود، أحمر للتأكيد، أخضر بيفصل الأقسام ===== */
:root{
  --lb:#2E90D1; --lb-d:#1F76B0; --lb-t:#E8F3FB; --lb-t2:#D3E9F8;
  --ink:#0B0B0B; --red:#C62828; --red-t:#FBEDEC;
  --grn:#2E8B57; --grn-d:#1E6B44; --grn-t:#E8F3EC;
  --ds-navy:#2E90D1; --ds-navy2:#1F76B0;
}

/* 1) النص أسود */
body{ color:var(--ink) !important; }
.text-slate-900{ color:#0B0B0B !important; }
.text-slate-800{ color:#141414 !important; }
.text-slate-700{ color:#1F1F1F !important; }
.text-slate-600{ color:#2E2E2E !important; }
.text-slate-500{ color:#4A4A4A !important; }
.text-slate-400{ color:#6B6B6B !important; }
.text-slate-300{ color:#9A9A9A !important; }

/* 2) الأزرق الفاتح: اللون الأساسي بدل الكحلي */
.bg-indigo-600{ background-color:var(--lb) !important; }
.hover\\:bg-indigo-700:hover{ background-color:var(--lb-d) !important; }
.bg-indigo-50{ background-color:var(--lb-t) !important; }
.bg-indigo-100{ background-color:var(--lb-t2) !important; }
.text-indigo-600, .text-indigo-700, .text-indigo-800, .text-indigo-900{ color:var(--lb-d) !important; }
.border-indigo-100{ border-color:var(--lb-t2) !important; }
.border-indigo-200{ border-color:#BFDCF1 !important; }
.focus\\:border-indigo-500:focus{ border-color:var(--lb) !important; }
.focus\\:ring-indigo-500\\/30:focus{ --tw-ring-color:rgba(46,144,209,.30) !important; }
.tab-btn.active{ background-color:var(--lb) !important; }
.tab-btn.active, .tab-btn.active *{ color:#FFFFFF !important; }

/* 4) الأخضر: بيفصل الأقسام (مش صبغة على كل حاجة) */
header.sticky{ border-bottom:2px solid var(--grn) !important; }
.tab-btn.active{ box-shadow:0 2px 8px rgba(46,144,209,.28), inset 0 -3px 0 var(--grn) !important; }
.tab-panel{ border-top:3px solid var(--grn) !important; padding-top:12px; }
.tab-panel h2{ color:var(--grn-d) !important; }

/* حاضر = أخضر */
.bg-emerald-500, .bg-emerald-600{ background-color:var(--grn) !important; }
.hover\\:bg-emerald-700:hover{ background-color:var(--grn-d) !important; }
.hover\\:bg-emerald-100:hover{ background-color:#D9EBDD !important; }
.bg-emerald-50{ background-color:var(--grn-t) !important; }
.bg-emerald-100{ background-color:#D9EBDD !important; }
.text-emerald-400, .text-emerald-600, .text-emerald-700, .text-emerald-800{ color:var(--grn-d) !important; }
.border-emerald-100{ border-color:#D5EADB !important; }
.border-emerald-200{ border-color:#BFDEC8 !important; }

/* أحمر للتأكيد: غايب / متأخر / عدّاد الطلبات / تاريخ النهارده */
.bg-rose-500{ background-color:var(--red) !important; }
.bg-rose-50, .bg-rose-100{ background-color:var(--red-t) !important; }
.text-rose-500, .text-rose-600, .text-rose-700{ color:var(--red) !important; }
.hover\\:text-rose-700:hover{ color:#8E1F1F !important; }
.border-rose-100, .border-rose-200{ border-color:#F0CFCC !important; }
.bg-amber-500{ background-color:var(--red) !important; }
.bg-amber-50{ background-color:var(--red-t) !important; }
.bg-amber-100{ background-color:#F9E0DD !important; }
.text-amber-600, .text-amber-700, .text-amber-800{ color:#A62020 !important; }
.border-amber-100, .border-amber-200, .border-amber-300{ border-color:#F0CFCC !important; }
#pendingLeaveBadge{ background-color:var(--red) !important; }
#todayDateLabel{ color:var(--red) !important; }

/* إجازة = أزرق فاتح */
.bg-sky-500{ background-color:var(--lb) !important; }
.bg-sky-50{ background-color:var(--lb-t) !important; }
.bg-sky-100{ background-color:var(--lb-t2) !important; }
.text-sky-600, .text-sky-700{ color:var(--lb-d) !important; }
.border-sky-200{ border-color:#BFDCF1 !important; }
.bg-teal-50{ background-color:var(--lb-t2) !important; }
.text-teal-700{ color:var(--lb-d) !important; }
.border-teal-200{ border-color:#BFDCF1 !important; }
.bg-violet-50, .bg-purple-50, .bg-purple-100{ background-color:var(--lb-t) !important; }
.text-violet-700, .text-violet-900{ color:var(--lb-d) !important; }
.text-purple-700{ color:var(--lb-d) !important; }
.border-violet-200, .border-purple-200{ border-color:#BFDCF1 !important; }

/* باقي درجات الأزرق القديم (روابط وحواف وشفافيات) */
.bg-indigo-500, .bg-indigo-700{ background-color:var(--lb) !important; }
.bg-indigo-50\\/40{ background-color:rgba(46,144,209,.14) !important; }
.bg-indigo-50\\/60{ background-color:rgba(46,144,209,.20) !important; }
.border-indigo-500, .border-indigo-700{ border-color:var(--lb) !important; }
.bg-emerald-50\\/70{ background-color:rgba(46,139,87,.14) !important; }
.border-emerald-300{ border-color:#A9D3B8 !important; }
.text-emerald-900{ color:#14512F !important; }
.bg-rose-600{ background-color:var(--red) !important; }
.bg-rose-50\\/70{ background-color:rgba(198,40,40,.10) !important; }
.text-amber-900{ color:#7E1A1A !important; }

/* 3) خطوة أصغر في حجم الخط — من غير ما تصغّر أهداف اللمس */
.text-xs{ font-size:.71rem !important; line-height:1.12rem !important; }
.text-sm{ font-size:.82rem !important; line-height:1.22rem !important; }
.sm\\:text-sm{ font-size:.82rem !important; }
.text-base{ font-size:.94rem !important; }
.sm\\:text-base{ font-size:.94rem !important; }
.sm\\:text-lg{ font-size:1.02rem !important; }
.text-2xl{ font-size:1.42rem !important; line-height:1.82rem !important; }
.sm\\:text-3xl{ font-size:1.72rem !important; line-height:2rem !important; }
[class*="text-[10px]"]{ font-size:9.5px !important; }
[class*="text-[11px]"]{ font-size:10.5px !important; }
td, th{ font-size:.8rem !important; }
.tab-btn{ min-height:38px !important; }
[data-set-status]{ min-height:32px !important; }
input, select, textarea{ min-height:44px !important; }
</style>"""
out = out.replace('</head>', COLOUR_PASS + '</head>', 1)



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


# ================= 30 Dec: علامة «لسه مش متحمّل» على رصيد الإجازة =================
# الرصيد مش بيتغيّر ومفيش حاجة بتتقفل: العلامة بتظهر بس وطول ما المرحّل مش متسجل (carry = null)،
# وبتختفي لوحدها أول ما يتحمّل (أي رقم، حتى صفر).

rep("""    function balanceCellHTML(emp, compact) {""",
"""    function carryNotLoaded(emp) {
      const c = emp ? emp.carry : null;
      return c === null || c === undefined || c === '';
    }
    function carryPillHTML() {
      return '<span class="inline-flex items-center px-1.5 py-0.5 rounded-full bg-amber-50 border border-amber-300 text-[9px] font-extrabold text-amber-700 align-middle whitespace-nowrap">لسه مش متحمّل</span>';
    }

    function balanceCellHTML(emp, compact) {""", 'carry: helpers')

rep("""          + '<span class="text-[10px] font-bold text-amber-600">الرصيد الافتتاحي مش متحدد</span></span>';""",
"""          + '<span class="text-[10px] font-bold text-amber-600">الرصيد الافتتاحي مش متحدد</span> '
          + '<span class="mt-0.5">' + carryPillHTML() + '</span></span>';""", 'carry: manager card pill')

rep("""    function myBalanceHTML(emp) {
      const b = balanceOf(emp);
      if (!b.started) {
        return '<span class="text-xs font-extrabold text-slate-800">' + b.base + ' يوم</span>'
          + '<div class="text-[9px] font-bold text-indigo-600 whitespace-nowrap">من 1 يناير</div>';
      }
      if (!b.known) return '<span class="text-xs font-extrabold text-slate-400">لسه</span>';
      const cls = b.remaining > 0 ? 'text-emerald-700' : (b.remaining === 0 ? 'text-amber-600' : 'text-rose-600');
      return '<span class="text-xs font-extrabold ' + cls + '">' + b.remaining + '</span>'
        + '<span class="text-[9px] font-bold text-slate-400 whitespace-nowrap"> من ' + b.base + '</span>';
    }""",
"""    function myBalanceHTML(emp) {
      const b = balanceOf(emp);
      const pill = carryNotLoaded(emp) ? '<div class="mt-0.5">' + carryPillHTML() + '</div>' : '';
      if (!b.started) {
        return '<span class="text-xs font-extrabold text-slate-800">' + b.base + ' يوم</span>'
          + '<div class="text-[9px] font-bold text-indigo-600">الخصم يبدأ 1 يناير</div>'
          + pill;
      }
      if (!b.known) return '<span class="text-xs font-extrabold text-slate-400">لسه</span>' + pill;
      const cls = b.remaining > 0 ? 'text-emerald-700' : (b.remaining === 0 ? 'text-amber-600' : 'text-rose-600');
      return '<span class="text-xs font-extrabold ' + cls + '">' + b.remaining + '</span>'
        + '<span class="text-[9px] font-bold text-slate-400 whitespace-nowrap"> من ' + b.base + '</span>'
        + pill;
    }""", 'carry: employee day card pill')

rep("""      balEl.textContent = b.known ? (b.remaining + ' يوم من ' + b.base) : 'لسه';
      detEl.textContent = b.known ? balanceDetailText(emp) : 'الرصيد الافتتاحي لسه مااتحددش — كلّم المدير.';""",
"""      balEl.textContent = b.known ? (b.remaining + ' يوم من ' + b.base) : 'لسه';
      detEl.textContent = b.known ? balanceDetailText(emp) : 'الرصيد الافتتاحي لسه مااتحددش — كلّم المدير.';
      const carryNote = document.getElementById('myCarryNote');
      if (carryNote) carryNote.classList.toggle('hidden', !carryNotLoaded(emp));
      if (carryNotLoaded(emp)) {
        balEl.innerHTML = balEl.textContent + ' ' + carryPillHTML();
        detEl.textContent = detEl.textContent + ' · الرصيد لسه مش متحمّل — الرقم مش نهائي.';
      }

      if (carryNotLoaded(emp)) {
        balEl.innerHTML = balEl.textContent + ' ' + carryPillHTML();
        detEl.textContent = detEl.textContent + ' · الرصيد لسه مش متحمّل — الرقم مش نهائي.';
      }""", 'carry: leave section pill')

rep("""      if (!b.started) {
        return '<span class="inline-flex flex-col leading-tight">'
          + '<span class="font-extrabold text-indigo-700">يبدأ 1 يناير</span>'
          + '<span class="text-[10px] font-bold text-slate-500">' + b.base + ' يوم · مفيش خصم قبل كده</span></span>';
      }""",
"""      if (!b.started) {
        return '<span class="inline-flex flex-col leading-tight">'
          + '<span class="font-extrabold text-indigo-700">يبدأ 1 يناير</span>'
          + '<span class="text-[10px] font-bold text-slate-500">' + b.base + ' يوم · مفيش خصم قبل كده</span>'
          + (carryNotLoaded(emp) ? '<span class="mt-0.5">' + carryPillHTML() + '</span>' : '')
          + '</span>';
      }""", 'carry: card pill before 1 Jan')

rep("""      return compact ? txt : '<span class="inline-flex flex-col leading-tight">' + txt + '</span>';""",
"""      return compact ? txt : '<span class="inline-flex flex-col leading-tight">' + txt
        + (carryNotLoaded(emp) ? '<span class="mt-0.5">' + carryPillHTML() + '</span>' : '') + '</span>';""", 'carry: card pill after 1 Jan')

import os, glob
os.makedirs(os.path.join(ROOT, 'app'), exist_ok=True)
# ================= اسم التطبيق بالإنجليزي + أيام الراحة بدل سطر القسم =================
REST_HELPER = """    // أيام الراحة: 4 في الشهر و48 في السنة، وتنقص لما المدير يسجّل «راحة» لليوم (نفس att)
    const REST_YEAR_TOTAL = 48;
    const REST_MONTH_TOTAL = 4;
    function restDaysUsed(emp, scope) {
      const att = emp && emp.att ? emp.att : {};
      const y = String(Math.max(cairoYear(), Number(WORK_COUNT_START.slice(0, 4))));
      const m = isoDate().slice(0, 7);
      let n = 0;
      Object.keys(att).forEach(function (d) {
        if (d < WORK_COUNT_START) return;
        if (att[d] !== 'off') return;
        if (scope === 'month') { if (d.slice(0, 7) !== m) return; }
        else if (d.slice(0, 4) !== y) return;
        n += 1;
      });
      return n;
    }
    function restDaysHTML(emp) {
      const yr = Math.max(0, REST_YEAR_TOTAL - restDaysUsed(emp, 'year'));
      const mo = Math.max(0, REST_MONTH_TOTAL - restDaysUsed(emp, 'month'));
      const cy = yr > 0 ? 'text-emerald-700' : 'text-rose-600';
      const cm = mo > 0 ? 'text-emerald-700' : 'text-rose-600';
      return '<span class="inline-flex flex-col leading-tight">'
        + '<span class="whitespace-nowrap font-extrabold ' + cy + '">' + yr + '/' + REST_YEAR_TOTAL
        + '<span class="text-[8px] font-bold text-slate-400"> سنة</span></span>'
        + '<span class="whitespace-nowrap font-extrabold ' + cm + '">' + mo + '/' + REST_MONTH_TOTAL
        + '<span class="text-[8px] font-bold text-slate-400"> شهر</span></span>'
        + '</span>';
    }

"""

def swap1(old, new, label):
    global out
    assert out.count(old) == 1, label + ' count=' + str(out.count(old))
    out = out.replace(old, new)

swap1('          <h2 class="text-base font-extrabold text-slate-900 leading-tight">دَفتر الفريق</h2>', '          <h2 class="text-base font-extrabold text-slate-900 leading-tight">Room Service</h2>', 'login h2: Room Service')
swap1("            new Notification('دفتر الفريق', { body: all[0].txt, tag: 'daftar-' + all[0].id });", "            new Notification('Room Service', { body: all[0].txt, tag: 'daftar-' + all[0].id });", 'notification: Room Service')
swap1("      x.fillText('دفتر الفريق — تقرير ' + monthLabel(ym), W - 22, 32);", "      x.fillText('Room Service — تقرير ' + monthLabel(ym), W - 22, 32);", 'report header: Room Service')
swap1('                  <div class="text-[9px] text-slate-500 leading-tight">${emp.dept}</div>', '                  <div class="text-[9px] leading-tight">${restDaysHTML(emp)}</div>', 'roster line: rest days instead of dept')
swap1('    function balanceOf(emp) {', REST_HELPER + '    function balanceOf(emp) {', 'rest-days helper')

# ================= كارت التثبيت على الشاشة الرئيسية + إشعارات الموبايل =================
VAPID_PUBLIC = 'BBBlJV-KGm0tEnMWHSFHpnMCwpqSOhbhuRwpH6UkLCIFgPCl9zog40-IGScorCvKKqjr1EgQ-LXi2x0vfgkYkXI'

CARD_HTML = """
  <!-- كارت التثبيت + الإشعارات (مرة واحدة لكل جهاز) -->
  <div id="installCard" class="hidden max-w-7xl mx-auto px-3 sm:px-6 mt-3">
    <div class="bg-white rounded-2xl border border-indigo-100 shadow-sm p-3">
      <div class="flex items-start justify-between gap-2">
        <div class="text-sm font-extrabold text-slate-900">خلّي التطبيق على شاشة موبايلك</div>
        <button id="installClose" type="button" class="text-slate-400 hover:text-slate-600 text-[11px] font-bold">إغلاق</button>
      </div>
      <div class="mt-2 text-[12px] text-slate-600 leading-relaxed space-y-1">
        <div><span class="font-extrabold text-slate-800">1.</span> افتح اللينك في كروم.</div>
        <div><span class="font-extrabold text-slate-800">2.</span> من زرار <span class="font-extrabold">⋮</span> فوق يمين اختار «إضافة إلى الشاشة الرئيسية».</div>
        <div><span class="font-extrabold text-slate-800">3.</span> افتح التطبيق من الأيقونة اللي على الشاشة.</div>
        <div><span class="font-extrabold text-slate-800">4.</span> اضغط «السماح» لما يطلب منك الإشعارات.</div>
        <div class="text-slate-500">آيفون (سفاري): نفس الخطوات من زرار المشاركة ← «إضافة إلى الشاشة الرئيسية».</div>
      </div>
      <div class="mt-2 flex flex-wrap gap-2">
        <button id="installAllowBtn" type="button" class="px-3 py-2 rounded-xl bg-indigo-600 text-white text-[11px] font-extrabold">السماح بالإشعارات</button>
        <button id="installLaterBtn" type="button" class="px-3 py-2 rounded-xl border border-slate-200 text-slate-600 text-[11px] font-bold">مش دلوقتي</button>
      </div>
      <div id="installNote" class="mt-1.5 text-[11px] text-slate-500 hidden leading-relaxed"></div>
    </div>
  </div>
"""

PUSH_JS = """    // ====== التثبيت على الشاشة الرئيسية + إشعارات الموبايل ======
    const VAPID_PUBLIC = '__VAPID__';
    const INSTALL_KEY = 'installCardV1';
    let swReg = null;

    function urlB64ToU8(base64) {
      const pad = '='.repeat((4 - base64.length % 4) % 4);
      const s = (base64 + pad).replace(/-/g, '+').replace(/_/g, '/');
      const raw = atob(s);
      const out = new Uint8Array(raw.length);
      for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
      return out;
    }
    function pushSupported() {
      return ('serviceWorker' in navigator) && ('PushManager' in window) && ('Notification' in window);
    }
    async function registerSW() {
      if (!('serviceWorker' in navigator)) return null;
      try { swReg = await navigator.serviceWorker.register('sw.js', { scope: './' }); }
      catch (e) { swReg = null; }
      return swReg;
    }
    function pushEmpId() {
      return sessionEmp || geoWhoId() || (sessionRole === 'manager' ? 'manager' : '');
    }
    async function savePushSub(sub) {
      try {
        const res = await apiRpc('app_push_sub', { p_team: TEAM_ID, p_code: sessionCode, p_emp: pushEmpId() || null, p_sub: sub.toJSON() });
        return !!(res && res.ok === true);
      } catch (e) { return false; }
    }
    async function syncPushSub() {
      if (!pushSupported() || !sessionCode) return false;
      if (!('Notification' in window) || Notification.permission !== 'granted') return false;
      const reg = swReg || await registerSW();
      if (!reg) return false;
      let sub = null;
      try { sub = await reg.pushManager.getSubscription(); } catch (e) { sub = null; }
      if (!sub) {
        try { sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlB64ToU8(VAPID_PUBLIC) }); }
        catch (e) { return false; }
      }
      return await savePushSub(sub);
    }
    function installSay(msg) {
      const n = document.getElementById('installNote');
      if (n) { n.textContent = msg; n.classList.remove('hidden'); }
    }
    function installCardShow() {
      const card = document.getElementById('installCard');
      if (!card) return;
      const empLike = (sessionRole !== 'manager');
      const seen = localStorage.getItem(INSTALL_KEY) === '1';
      const allowed = ('Notification' in window) && Notification.permission === 'granted';
      if (!empLike || seen || allowed) { card.classList.add('hidden'); return; }
      card.classList.remove('hidden');
    }
    function installCardHide(remember) {
      const card = document.getElementById('installCard');
      if (card) card.classList.add('hidden');
      if (remember) localStorage.setItem(INSTALL_KEY, '1');
    }
    async function askPushPermission() {
      if (!pushSupported()) {
        installSay('المتصفح ده مش بيدعم الإشعارات. على الآيفون لازم تضيف التطبيق للشاشة الرئيسية الأول (iOS 16.4 أو أحدث)، وعلى أندرويد استخدم كروم.');
        return false;
      }
      let perm = Notification.permission;
      if (perm === 'default') {
        try { perm = await Notification.requestPermission(); } catch (e) { perm = 'denied'; }
      }
      if (perm !== 'granted') {
        installSay('الإشعارات مقفولة من إعدادات المتصفح. تقدر تفتحها في أي وقت من إعدادات الموقع.');
        return false;
      }
      const ok = await syncPushSub();
      installSay(ok ? 'تم. إشعارات المدير هتوصلك على الموبايل.' : 'الإشعارات اتفتحت على الموبايل بس مش متسجلة على السيرفر — جرّب تاني.');
      if (ok) installCardHide(true);
      return ok;
    }
    function initInstallCard() {
      registerSW();
      syncPushSub();
      installCardShow();
    }

"""
def swap2(old, new, label):
    global out
    assert out.count(old) == 1, label + ' count=' + str(out.count(old))
    out = out.replace(old, new)

swap2('</header>', '</header>' + CARD_HTML, 'install card markup')
swap2('    function showAuth(msg) {', PUSH_JS.replace('__VAPID__', VAPID_PUBLIC) + '    function showAuth(msg) {', 'push helpers')
swap2("""    function hideAuth() {
      document.getElementById('authScreen').classList.add('hidden');
      document.body.classList.add('authed');
    }""",
"""    function hideAuth() {
      document.getElementById('authScreen').classList.add('hidden');
      document.body.classList.add('authed');
      setTimeout(function () { initInstallCard(); }, 400);
    }""", 'hideAuth hook')
swap2("""        if (res.updated_at) lastUpdatedAt = res.updated_at;
        takeSnapshot();""",
"""        if (res.updated_at) lastUpdatedAt = res.updated_at;
        // جدول جديد؟ بلّغ الموظفين بس لو المدير عدّل خانة في الجدول بنفسه
        try {
          if (rosterEdited && patch.employees && patch.employees.length) {
            const nowMs = Date.now();
            if (nowMs - lastSchedulePushAt > 60000) {
              lastSchedulePushAt = nowMs;
              apiRpc('app_push_enqueue', { p_team: TEAM_ID, p_code: sessionCode, p_kind: 'schedule', p_title: 'جدول جديد', p_body: 'المدير نزّل جدول الشيفتات. افتح التطبيق تشوفه.' });
            }
          }
        } catch (e) {}
        rosterEdited = false;
        takeSnapshot();""", 'enqueue on schedule publish')
swap2("""        showToast('الملاحظة اتبعتت');""",
"""        showToast('الملاحظة اتبعتت');
        try { apiRpc('app_push_enqueue', { p_team: TEAM_ID, p_code: sessionCode, p_kind: 'note', p_title: 'رسالة جديدة من المدير', p_body: body.slice(0, 120) }); } catch (e) {}""", 'enqueue on note')

# events for the card buttons: hook after an existing DOMContentLoaded-independent listener block
swap2("""    document.getElementById('backupBtn').addEventListener('click', function () {""",
"""    document.getElementById('installClose').addEventListener('click', function () { installCardHide(true); });
    document.getElementById('installLaterBtn').addEventListener('click', function () { installCardHide(true); });
    document.getElementById('installAllowBtn').addEventListener('click', function () { askPushPermission(); });
    document.getElementById('backupBtn').addEventListener('click', function () {""", 'install card buttons')

# ================= شيل القسم من التطبيق كله =================
DEPT_SWAPS = [
    ('                <th class="px-4 py-3 hidden sm:table-cell">القسم</th>\n', '', 'attendance th: dept'),
    ('            <td class="px-4 py-3 hidden sm:table-cell text-slate-600 font-semibold">${emp.dept}</td>\n', '', 'attendance td: dept'),
    ("""              <div class="bg-slate-50 rounded-xl p-2">
                <div class="text-[10px] text-slate-400 font-bold">القسم</div>
                <div class="font-bold text-slate-700 truncate">${emp.dept}</div>
              </div>
""", '', 'employee modal: dept tile'),
    ('                  <div class="text-xs text-slate-500 truncate">${emp.role}</div>\n', '', 'employee card: role line'),
    ("${empDept ? empDept + ' · ' : ''}${empRole || '—'}", "${empRole || '—'}", 'presence list: dept prefix'),
    ('            <label class="block text-xs font-bold text-slate-700 mb-1">القسم</label>\n', '', 'add form: dept label'),
    ('            <input id="empDept" type="text" required="" placeholder="مثال: المالية" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">\n', '', 'add form: dept input'),
    ('            <label class="block text-xs font-bold text-slate-700 mb-1">القسم / الشيفت</label>\n', '', 'edit form: dept label'),
    ('            <input id="editDept" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">\n', '', 'edit form: dept input'),
    ("      const dept = document.getElementById('empDept').value.trim();", "      const dept = '';", 'add emp: no dept read'),
    ("      if (!name || !role || !dept) return;", "      if (!name || !role) return;", 'add emp: no dept required'),
    ("      emp.dept = document.getElementById('editDept').value.trim();", "      ", 'edit emp: no dept write'),
    ("      document.getElementById('editDept').value = emp.dept || '';", "      ", 'edit emp: no dept load'),
    ('<option value="${e.id}">${e.name} (${e.dept})</option>', '<option value="${e.id}">${e.name}</option>', 'leave picker: no dept'),
    ("lines.push([e.name, e.role, e.dept, label, e.checkIn || ''", "lines.push([e.name, e.role, label, e.checkIn || ''", 'csv: no dept column'),
    ("push(['موظف', e.id, e.name, '', '', (e.role || '') + ' · ' + (e.dept || '')]);", "push(['موظف', e.id, e.name, '', '', (e.role || '')]);", 'share list: no dept'),
    ("      const dept = document.getElementById('attDeptFilter').value;", "      const dept = 'all';", 'att filter: no dept read'),
    ("    document.getElementById('attDeptFilter').addEventListener('change', renderAttendanceTable);", "", 'att filter: no listener'),
    ("""      const depts = [...new Set(state.employees.map(e => e.dept))];
      sel.innerHTML = '<option value="all">كل الأقسام</option>' + depts.map(d => `<option value="${d}">${d}</option>`).join('');
      if (depts.includes(current) || current === 'all') sel.value = current;""",
     "      if (sel) sel.value = 'all';", 'att filter: no options'),
    ("      const empDept = emp ? (emp.dept || '') : '';", "      const empDept = '';", 'presence: no dept'),
]

for old, new, label in DEPT_SWAPS:
    if out.count(old) != 1:
        raise SystemExit('DEPT patch failed: %s count=%d' % (label, out.count(old)))
    out = out.replace(old, new)

# فلتر القسم نفسه: نشيله من الشاشة
import re as _re
out = _re.sub(r'<select id="attDeptFilter".*?</select>', '', out, count=1, flags=_re.S)
assert 'id="attDeptFilter"' not in out, 'attDeptFilter still present'
# سطر الدور تحت اسم الموظف في كارت الموظف (كان بيبان كأنه القسم)
ROLE_LINE = """<div class="text-[11px] text-slate-500 truncate">${empRole || '\u2014'}</div>"""
if out.count(ROLE_LINE) == 1:
    out = out.replace(ROLE_LINE, '')
else:
    raise SystemExit('employee card role line not found')

# سطور الدور في الجدول والكارت (نفس شكل القسم)
for _role_line in [
    '<div class="text-[11px] text-slate-500 truncate">${emp.role}</div>',
    '<div class="text-[10px] text-slate-500 truncate">${emp.role}</div>',
    '<div class="text-[11px] text-slate-500">${emp.role}</div>',
]:
    if out.count(_role_line) != 1:
        raise SystemExit('role line missing: ' + _role_line)
    out = out.replace(_role_line, '')

# خانة الدور في نموذج الإضافة والتعديل
for _role_field in [
    '            <label class="block text-xs font-bold text-slate-700 mb-1">الدور الوظيفي</label>\n',
    '            <input id="empRole" type="text" required="" placeholder="مثال: محاسب" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">\n',
    '            <input id="editRole" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/30">\n',
]:
    if out.count(_role_field) == 1:
        out = out.replace(_role_field, '')

if out.count("      const role = document.getElementById('empRole').value.trim();") == 1:
    out = out.replace("      const role = document.getElementById('empRole').value.trim();", "      const role = '';")
if out.count("      if (!name || !role) return;") == 1:
    out = out.replace("      if (!name || !role) return;", "      if (!name) return;")
if out.count("      document.getElementById('editRole').value = emp.role || '';") == 1:
    out = out.replace("      document.getElementById('editRole').value = emp.role || '';", "      ")
if out.count("      emp.role = document.getElementById('editRole').value.trim();") == 1:
    out = out.replace("      emp.role = document.getElementById('editRole').value.trim();", "      ")

# كارت الموظف: أيام الراحة مكان القسم، والرصيد 21 يوم + المرحّل جنبه، وشيل سطر الخصم
CARD_OLD = """            <div class="grid grid-cols-2 gap-2 text-xs mb-3">
              <div class="bg-slate-50 rounded-xl p-2">
                <div class="text-[10px] text-slate-400 font-bold">رصيد الإجازة السنوية</div>
                <div class="text-sm">${balanceCellHTML(emp)}</div>
              </div>"""
CARD_NEW = """            <div class="grid grid-cols-2 gap-2 text-xs mb-3">
              <div class="bg-slate-50 rounded-xl p-2">
                <div class="text-[10px] text-slate-400 font-bold">أيام الراحة</div>
                <div class="text-sm">${restDaysHTML(emp)}</div>
              </div>
              <div class="bg-slate-50 rounded-xl p-2">
                <div class="text-[10px] text-slate-400 font-bold">رصيد الإجازة السنوية</div>
                <div class="text-sm">${balanceCardHTML(emp)}</div>
              </div>"""
if out.count(CARD_OLD) != 1:
    raise SystemExit('card grid not found: %d' % out.count(CARD_OLD))
out = out.replace(CARD_OLD, CARD_NEW)

DETAIL_OLD = """            <div class="text-[11px] text-slate-500 mb-2">${balanceDetailText(emp)}</div>\n"""
if out.count(DETAIL_OLD) != 1:
    raise SystemExit('detail line not found: %d' % out.count(DETAIL_OLD))
out = out.replace(DETAIL_OLD, '')

BALCARD = """    // رصيد الكارت: الاستحقاق السنوي زي ما هو، والمرحّل جنبه (مش مضاف عليه)
    function balanceCardHTML(emp) {
      const ent = entitlementOf(emp);
      const carry = carryOf(emp);
      return '<span class="inline-flex items-baseline gap-1 flex-wrap">'
        + '<span class="font-extrabold text-slate-900">' + ent + ' يوم</span>'
        + '<span class="text-[10px] font-bold text-slate-400">مرحّل ' + (carry === null ? 0 : carry) + '</span>'
        + '</span>';
    }

"""
if out.count('    function balanceCardHTML') == 0:
    out = out.replace('    function balanceDetailText(emp) {', BALCARD + '    function balanceDetailText(emp) {')

# Dayoff / Vacation: الأسماء والألوان
LABEL_SWAPS = [
    ('<div class="text-[10px] text-slate-400 font-bold">أيام الراحة</div>',
     '<div class="text-[10px] font-extrabold text-amber-700">Dayoff</div>', 'card: Dayoff label'),
    ('<div class="text-[10px] text-slate-400 font-bold">رصيد الإجازة السنوية</div>',
     '<div class="text-[10px] font-extrabold text-indigo-700">Vacation</div>', 'card: Vacation label'),
    ('<th class="px-4 py-3 hidden sm:table-cell">رصيد الإجازة السنوية</th>',
     '<th class="px-4 py-3 hidden sm:table-cell text-indigo-700">Vacation</th>', 'attendance th: Vacation'),
    ("leave:   { label: 'إجازة', badge: 'bg-sky-50 text-sky-700 border-sky-200',             dot: 'bg-sky-500' },",
     "leave:   { label: 'Vacation', badge: 'bg-indigo-50 text-indigo-700 border-indigo-200',   dot: 'bg-indigo-500' },", 'status: Vacation'),
    ("off:     { label: 'راحة',  badge: 'bg-zinc-100 text-zinc-700 border-zinc-300',          dot: 'bg-zinc-500' },",
     "off:     { label: 'Dayoff', badge: 'bg-amber-50 text-amber-700 border-amber-200',        dot: 'bg-amber-500' },", 'status: Dayoff'),
    ('<option value="leave">إجازة</option>', '<option value="leave">Vacation</option>', 'select: Vacation'),
    ('<option value="off">راحة</option>', '<option value="off">Dayoff</option>', 'select: Dayoff'),
    ('<span class="px-2 py-1 rounded-lg bg-rose-50 text-rose-700 border border-rose-200">OFF راحة</span>',
     '<span class="px-2 py-1 rounded-lg bg-slate-100 text-slate-600 border border-slate-200">OFF Dayoff</span>', 'legend: Dayoff'),
    ('<span class="px-2 py-1 rounded-lg bg-rose-600 text-white border border-rose-700">V إجازة</span>',
     '<span class="px-2 py-1 rounded-lg bg-rose-50 text-rose-700 border border-rose-200">V Vacation</span>', 'legend: Vacation'),
    ("off:     { label: 'راحة OFF',     cls: 'bg-slate-100 text-slate-600 border-slate-200' },",
     "off:     { label: 'Dayoff OFF',    cls: 'bg-slate-100 text-slate-600 border-slate-200' },", 'family label: Dayoff'),
]
for old, new, label in LABEL_SWAPS:
    if out.count(old) != 1:
        raise SystemExit('label swap failed: %s count=%d' % (label, out.count(old)))
    out = out.replace(old, new)

# نوع الإجازة السنوية يظهر Vacation، والاسم العربي في القوايم برضه
TYPE_SWAPS = [
    ('<option value="سنوية">إجازة سنوية</option>', '<option value="سنوية">Vacation</option>', 'leave form: Vacation option'),
    ('${nDays} يوم · ${leave.type}', '${nDays} يوم · ${leaveTypeLabel(leave.type)}', 'leave list: type label'),
    ("' · ' + (l.type || '')", "' · ' + leaveTypeLabel(l.type)", 'employee leave list: type label'),
]
for old, new, label in TYPE_SWAPS:
    if out.count(old) != 1:
        raise SystemExit('type swap failed: %s count=%d' % (label, out.count(old)))
    out = out.replace(old, new)

TYPE_HELPER = """    // اسم نوع الإجازة على الشاشة: السنوية بقت Vacation
    function leaveTypeLabel(t) {
      return String(t || '') === 'سنوية' ? 'Vacation' : String(t || '');
    }

"""
if out.count('    function leaveTypeLabel') == 0:
    out = out.replace('    function balanceDetailText(emp) {', TYPE_HELPER + '    function balanceDetailText(emp) {')

# الدالة نفسها بقت بلا وظيفة (العنصر اتشال)
out = _re.sub(r"    function renderDeptFilter\(\) \{.*?\n    \}\n", "    function renderDeptFilter() { }\n", out, count=1, flags=_re.S)
assert 'attDeptFilter' not in out, 'attDeptFilter reference left'

# ====== وقت الحضور لكل يوم على حدة (مش قيمة واحدة للموظف) ======
ATT_HELPERS = """    // وقت الحضور بتاع يوم معيّن: الطابع الزمني المحفوظ (attAt)، وإلا وقت النهاردة القديم
    function clockFromISO(iso) {
      try {
        const d = new Date(iso);
        if (isNaN(d.getTime())) return '';
        const parts = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Africa/Cairo' }).formatToParts(d);
        const hh = parts.find(function (p) { return p.type === 'hour'; });
        const mm = parts.find(function (p) { return p.type === 'minute'; });
        if (!hh || !mm) return '';
        let h = parseInt(hh.value, 10) % 24;
        const suffix = h >= 12 ? 'م' : 'ص';
        h = h % 12 || 12;
        return String(h).padStart(2, '0') + ':' + mm.value + '\u00A0' + suffix;
      } catch (e) { return ''; }
    }

    function attClockOf(emp, date) {
      const at = ((emp && emp.attAt) || {})[date];
      if (at) {
        const t = clockFromISO(at);
        if (t) return t;
      }
      if (date === isoDate()) return String((emp && emp.checkIn) || '—').replace(/ /g, '\u00A0');
      return '—';
    }

    function attClockCSV(emp) {
      const t = attClockOf(emp, isoDate());
      return t === '—' ? '' : t;
    }

    function setAttClock(emp, date, iso) {
      if (!emp.attAt) emp.attAt = {};
      if (iso) emp.attAt[date] = iso;
      else delete emp.attAt[date];
    }

"""
rep("""    function openModal(id) {""", ATT_HELPERS + """    function openModal(id) {""", 'att clock helpers')

rep("""                <th class="px-4 py-3 hidden md:table-cell">وقت الحضور</th>""",
    """                <th class="px-4 py-3">وقت الحضور</th>""",
    'att table: time header on phones too')

rep("""            <td class="px-4 py-3 hidden md:table-cell font-bold text-slate-600">${emp.checkIn || '—'}</td>""",
    """            <td class="px-4 py-3 font-bold text-slate-600">${attClockOf(emp, attDate)}</td>""",
    'att table: per-date time')

rep("""              <div class="text-xs font-extrabold text-slate-800 mt-0.5">${emp.checkIn || '—'}</div>""",
    """              <div class="text-xs font-extrabold text-slate-800 mt-0.5">${attClockOf(emp, isoDate())}</div>""",
    'employee card: per-date time')

rep("""          setAttOn(emp, st, onDay);
          attSrcOf(emp)[onDay] = 'manual';
          if (onDay === isoDate()) emp.checkIn = (st === 'present') ? getNowTime() : '—';""",
    """          setAttOn(emp, st, onDay);
          attSrcOf(emp)[onDay] = 'manual';
          setAttClock(emp, onDay, st === 'present' ? new Date().toISOString() : null);
          if (onDay === isoDate()) emp.checkIn = (st === 'present') ? getNowTime() : '—';""",
    'manual status: per-date time')

rep("""          setAttOn(e, 'present', onDay);
          if (onDay === isoDate()) e.checkIn = now;""",
    """          setAttOn(e, 'present', onDay);
          setAttClock(e, onDay, new Date().toISOString());
          if (onDay === isoDate()) e.checkIn = now;""",
    'mark all: per-date time')

rep("""                setAtt(emp, 'leave');
                emp.checkIn = '—';""",
    """                setAtt(emp, 'leave');
                setAttClock(emp, todayISO, null);
                emp.checkIn = '—';""",
    'leave approved: clear the time')

rep("""e.checkIn || ''""", """attClockCSV(e)""", 'csv: per-date time')

# ====== تنبيه الإشعارات للموظفين في الشغل ======
rep('  <!-- كارت التثبيت + الإشعارات (مرة واحدة لكل جهاز) -->\n  <div id="installCard" class="hidden max-w-7xl mx-auto px-3 sm:px-6 mt-3">\n    <div class="bg-white rounded-2xl border border-indigo-100 shadow-sm p-3">\n      <div class="flex items-start justify-between gap-2">\n        <div class="text-sm font-extrabold text-slate-900">خلّي التطبيق على شاشة موبايلك</div>\n        <button id="installClose" type="button" class="text-slate-400 hover:text-slate-600 text-[11px] font-bold">إغلاق</button>\n      </div>\n      <div class="mt-2 text-[12px] text-slate-600 leading-relaxed space-y-1">\n        <div><span class="font-extrabold text-slate-800">1.</span> افتح اللينك في كروم.</div>\n        <div><span class="font-extrabold text-slate-800">2.</span> من زرار <span class="font-extrabold">⋮</span> فوق يمين اختار «إضافة إلى الشاشة الرئيسية».</div>\n        <div><span class="font-extrabold text-slate-800">3.</span> افتح التطبيق من الأيقونة اللي على الشاشة.</div>\n        <div><span class="font-extrabold text-slate-800">4.</span> اضغط «السماح» لما يطلب منك الإشعارات.</div>\n        <div class="text-slate-500">آيفون (سفاري): نفس الخطوات من زرار المشاركة ← «إضافة إلى الشاشة الرئيسية».</div>\n      </div>\n      <div class="mt-2 flex flex-wrap gap-2">\n        <button id="installAllowBtn" type="button" class="px-3 py-2 rounded-xl bg-indigo-600 text-white text-[11px] font-extrabold">السماح بالإشعارات</button>\n        <button id="installLaterBtn" type="button" class="px-3 py-2 rounded-xl border border-slate-200 text-slate-600 text-[11px] font-bold">مش دلوقتي</button>\n      </div>\n      <div id="installNote" class="mt-1.5 text-[11px] text-slate-500 hidden leading-relaxed"></div>\n    </div>\n  </div>', '  <!-- تنبيه الإشعارات للموظفين: يظهر كل مرة يفتحوا التطبيق في الشغل لحد ما يفعّلوها -->\n  <div id="installCard" class="hidden max-w-7xl mx-auto px-3 sm:px-6 mt-3">\n    <div class="rounded-2xl border-2 border-amber-300 bg-amber-50 shadow-sm p-3.5">\n      <div class="flex items-start gap-2.5">\n        <div class="w-9 h-9 rounded-xl bg-amber-500 text-white flex items-center justify-center shrink-0">\n          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg>\n        </div>\n        <div class="min-w-0">\n          <div class="text-[15px] font-extrabold text-amber-900 leading-tight">فعّل إشعارات الموبايل — من غيرها مش هيوصلك حاجة</div>\n          <div class="text-[12px] font-bold text-amber-800 mt-1 leading-relaxed">انت في الشغل. عشان يوصلك إشعار لما المدير يطلب منك حاجة أو زميل يطلب تبديل شيفت، فعّل الإشعارات مرة واحدة.</div>\n        </div>\n      </div>\n      <div class="mt-2.5 text-[12px] text-amber-900 leading-relaxed space-y-1 bg-white/80 rounded-xl p-2.5">\n        <div><span class="font-extrabold">1.</span> من زرار <span class="font-extrabold">⋮</span> فوق يمين في كروم اختار «إضافة إلى الشاشة الرئيسية».</div>\n        <div><span class="font-extrabold">2.</span> افتح التطبيق من الأيقونة اللي على شاشة الموبايل.</div>\n        <div><span class="font-extrabold">3.</span> اضغط «السماح» لما يطلب منك الإشعارات.</div>\n        <div class="text-amber-700">آيفون (سفاري): من زرار المشاركة ← «إضافة إلى الشاشة الرئيسية»، وبعدها افتح من الأيقونة.</div>\n      </div>\n      <div class="mt-2.5 flex flex-wrap items-center gap-2">\n        <button id="installAllowBtn" type="button" class="px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-[13px] font-extrabold shadow-sm">السماح بالإشعارات</button>\n        <span class="text-[11px] font-bold text-amber-700">التنبيه ده بيفضل ظاهر لحد ما تفعّلها.</span>\n      </div>\n      <div id="installNote" class="mt-1.5 text-[11px] font-bold text-amber-800 hidden leading-relaxed"></div>\n    </div>\n  </div>', 'notify: staff prompt card')
rep("    function installCardShow() {\n      const card = document.getElementById('installCard');\n      if (!card) return;\n      const empLike = (sessionRole !== 'manager');\n      const seen = localStorage.getItem(INSTALL_KEY) === '1';\n      const allowed = ('Notification' in window) && Notification.permission === 'granted';\n      if (!empLike || seen || allowed) { card.classList.add('hidden'); return; }\n      card.classList.remove('hidden');\n    }\n    function installCardHide(remember) {\n      const card = document.getElementById('installCard');\n      if (card) card.classList.add('hidden');\n      if (remember) localStorage.setItem(INSTALL_KEY, '1');\n    }", "    let pushSubOk = false;      // الاشتراك متسجل على السيرفر؟\n    let notifyInside = null;    // true = جوه نطاق الفندق، false = برّه، null = لسه مش عارفين\n\n    function notifyGate(v) { notifyInside = v; installCardShow(); }\n\n    function notifyCardNeeded() {\n      if (sessionRole === 'manager') return false;      // المدير مش بنزنقه\n      if (!pushEmpId()) return false;                    // لسه مختارش اسمه\n      const allowed = ('Notification' in window) && Notification.permission === 'granted';\n      if (allowed && pushSubOk) return false;            // اتفتحت واتسجلت خلاص\n      if (notifyInside === false) return false;          // برّه الشغل\n      return true;\n    }\n    function installCardShow() {\n      const card = document.getElementById('installCard');\n      if (!card) return;\n      if (!notifyCardNeeded()) { card.classList.add('hidden'); return; }\n      card.classList.remove('hidden');\n      if (('Notification' in window) && Notification.permission === 'denied') {\n        installSay('الإشعارات مقفولة من إعدادات المتصفح على الموبايل ده. افتحها من إعدادات الموقع ← الإشعارات ← السماح، وبعدين افتح التطبيق تاني.');\n      }\n    }\n    function installCardHide(remember) {\n      const card = document.getElementById('installCard');\n      if (card) card.classList.add('hidden');\n    }", 'notify: gate logic')
rep('    function initInstallCard() {\n      registerSW();\n      syncPushSub();\n      installCardShow();\n    }', '    function initInstallCard() {\n      registerSW()\n        .then(function () { return syncPushSub(); })\n        .then(function (ok) { pushSubOk = !!ok; installCardShow(); })\n        .catch(function () { installCardShow(); });\n      installCardShow();\n    }', 'notify: init')
rep("    document.getElementById('installClose').addEventListener('click', function () { installCardHide(true); });\n    document.getElementById('installLaterBtn').addEventListener('click', function () { installCardHide(true); });", "    (function () { var c = document.getElementById('installClose'); if (c) c.addEventListener('click', function () { installCardHide(true); }); })();\n    (function () { var l = document.getElementById('installLaterBtn'); if (l) l.addEventListener('click', function () { installCardHide(true); }); })();", 'notify: null-safe listeners')
rep('      return await savePushSub(sub);\n    }', '      const okSub = await savePushSub(sub);\n      pushSubOk = okSub;\n      return okSub;\n    }', 'notify: track subscription')
rep("      const ok = await syncPushSub();\n      installSay(ok ? 'تم. إشعارات المدير هتوصلك على الموبايل.' : 'الإشعارات اتفتحت على الموبايل بس مش متسجلة على السيرفر — جرّب تاني.');\n      if (ok) installCardHide(true);\n      return ok;", "      const ok = await syncPushSub();\n      pushSubOk = ok;\n      installSay(ok ? 'تم. الإشعارات اتفعّلت على الموبايل ده وهتوصلك.' : 'الإشعارات اتفتحت على الموبايل بس مش متسجلة على السيرفر — جرّب تاني.');\n      installCardShow();\n      return ok;", 'notify: permission result')
rep("      if (!empId) { geoSetLine('اختار اسمك فوق عشان الحضور يتسجل لوحده من مكان الشغل.'); return; }", "      if (!empId) { geoSetLine('اختار اسمك فوق عشان الحضور يتسجل لوحده من مكان الشغل.'); notifyGate(null); return; }", 'notify: geo gate 0')
rep("        geoSetLine('من غير إذن الموقع مش هنقدر نسجل الحضور لوحده. سجّله مع المدير من شاشة الحضور.');\n        return;", "        geoSetLine('من غير إذن الموقع مش هنقدر نسجل الحضور لوحده. سجّله مع المدير من شاشة الحضور.');\n        notifyGate(null);\n        return;", 'notify: geo gate 1')
rep("        geoSetLine('الموبايل ده مش بيدعم تحديد المكان — سجّل الحضور مع المدير.');\n        return;", "        geoSetLine('الموبايل ده مش بيدعم تحديد المكان — سجّل الحضور مع المدير.');\n        notifyGate(null);\n        return;", 'notify: geo gate 2')
rep('        const d = geoMeters(pos.coords.latitude, pos.coords.longitude, GEO_LAT, GEO_LNG);\n        const t = isoDate();', '        const d = geoMeters(pos.coords.latitude, pos.coords.longitude, GEO_LAT, GEO_LNG);\n        notifyGate(d <= GEO_RADIUS);\n        const t = isoDate();', 'notify: geo gate 3')
rep("      }, function (err) {\n        if (err && err.code === 1) geoStore(GEO_PERM_KEY, 'denied');", "      }, function (err) {\n        notifyGate(null);\n        if (err && err.code === 1) geoStore(GEO_PERM_KEY, 'denied');", 'notify: geo gate 4')

# ================= 1 Jan 2027: الموافقة بنوعين (Vacation / راحة) + إشعار المدير بالطلب =================
# قرار صاحب العمل 1 يناير: «التطبيق يقولي الطلب وصل، وأنا أقرر إجازة ولا راحة»، والحضور بيسجله هو بنفسه كل يوم.
rep("    const LEAVE_ANNUAL = 'سنوية';",
    "    const LEAVE_ANNUAL = 'سنوية';\n    const LEAVE_DAYOFF = 'راحة';",
    'leave: dayoff type constant')

rep("      return String(t || '') === 'سنوية' ? 'Vacation' : String(t || '');",
    "      const s = String(t || '');\n      if (s === 'سنوية') return 'Vacation';\n      if (s === 'راحة') return 'راحة (بدون خصم)';\n      return s;",
    'leave: label for dayoff')

rep("""          <div class="flex items-center gap-2 pt-3 border-t border-slate-100 mt-3">
            <button type="button" data-leave-action="approved" data-leave-id="${leave.id}" class="flex-1 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition">موافقة</button>
            <button type="button" data-leave-action="rejected" data-leave-id="${leave.id}" class="flex-1 py-1.5 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-bold transition">رفض</button>
          </div>""",
"""          <div class="pt-3 border-t border-slate-100 mt-3 space-y-2">
            <div class="text-[11px] font-bold text-slate-500">وافق عليه إيه؟ اختار النوع بنفسك</div>
            <div class="grid grid-cols-2 gap-2">
              <button type="button" data-leave-action="approved" data-leave-kind="annual" data-leave-id="${leave.id}" class="py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-extrabold leading-tight transition">موافقة · Vacation<span class="block text-[9px] font-bold opacity-80">يخصم من الـ 21</span></button>
              <button type="button" data-leave-action="approved" data-leave-kind="dayoff" data-leave-id="${leave.id}" class="py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-[11px] font-extrabold leading-tight transition">موافقة · راحة<span class="block text-[9px] font-bold opacity-80">من غير خصم</span></button>
            </div>
            <button type="button" data-leave-action="rejected" data-leave-id="${leave.id}" class="w-full py-1.5 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-bold transition">رفض</button>
          </div>""",
    'leave: two-choice approve buttons')

rep("""          if (leaveAction.dataset.leaveAction === 'approved' && leave.type === LEAVE_ANNUAL) {
            const empBal = getEmp(leave.empId);
            if (empBal) {
              const b = balanceOf(empBal);
              const d = daysInYear(leave, empBal);
              if (b.started && b.known && d > b.remaining) {
                const go = confirm('الطلب ' + d + ' يوم، والمتبقي لـ' + empBal.name + ' ' + b.remaining + ' يوم بس.\\nتحب توافق برضه؟');
                if (!go) return;
              }
            }
          }
          leave.status = leaveAction.dataset.leaveAction;
          if (leave.status === 'approved') {
            const emp = getEmp(leave.empId);
            if (emp) {
              const todayISO = isoDate();
              if (leave.from <= todayISO && leave.to >= todayISO) {
                setAtt(emp, 'leave');
                setAttClock(emp, todayISO, null);
                emp.checkIn = '—';
              }
            }
          }
          saveState();
          renderAll();
          showToast(leave.status === 'approved' ? 'تمت الموافقة على طلب الإجازة' : 'تم رفض طلب الإجازة');""",
"""          const act = leaveAction.dataset.leaveAction;
          if (act === 'rejected') {
            leave.status = 'rejected';
            saveState();
            renderAll();
            showToast('تم رفض الطلب');
            return;
          }
          // نوع الموافقة بيختاره المدير: Vacation (خصم من الـ 21) أو راحة (بدون خصم)
          const kind = leaveAction.dataset.leaveKind === 'dayoff' ? LEAVE_DAYOFF : LEAVE_ANNUAL;
          const emp = getEmp(leave.empId);
          if (kind === LEAVE_ANNUAL && emp) {
            const b = balanceOf(emp);
            const d = daysInYear(leave, emp);
            if (b.started && b.known && d > b.remaining) {
              const go = confirm('الطلب ' + d + ' يوم، والمتبقي لـ' + emp.name + ' ' + b.remaining + ' يوم بس.\\nتحب توافق برضه؟');
              if (!go) return;
            }
          }
          leave.status = 'approved';
          leave.type = kind;
          // الحضور مش بيتلمس هنا: المدير بيسجله كل يوم بنفسه، والطلب مش بيسجل غياب ولا إجازة لوحده
          saveState();
          renderAll();
          showToast(kind === LEAVE_ANNUAL ? 'اتوافق — Vacation، هيتخصم من الـ 21' : 'اتوافق — راحة، من غير خصم');""",
    'leave: approve writes no attendance')

rep("""      Notification.requestPermission().then(function (p) {
        showToast(p === 'granted' ? 'التنبيهات اتفعّلت على الموبايل' : 'التنبيهات متقفلة من إعدادات المتصفح');
      }).catch(function () { showToast('التنبيهات مش متاحة'); });""",
"""      Notification.requestPermission().then(function (p) {
        if (p !== 'granted') { showToast('التنبيهات متقفلة من إعدادات المتصفح'); return; }
        syncPushSub().then(function (ok) {
          showToast(ok ? 'إشعارات المدير اتفعّلت على الموبايل ده' : 'الإشعارات اتفتحت بس مش متسجلة — جرّب تاني');
        });
      }).catch(function () { showToast('التنبيهات مش متاحة'); });""",
    'notify: manager subscribes too')

rep("        return { id: 'leave:' + l.id, kind: 'leave', leave: l, txt: 'طلب إجازة من ' + (emp ? emp.name : 'موظف') + ' — من ' + l.from + ' لـ ' + l.to };",
    "        return { id: 'leave:' + l.id, kind: 'leave', leave: l, txt: 'طلب إجازة من ' + (emp ? emp.name : 'موظف') + ' — من ' + l.from + ' لـ ' + l.to + ' · ' + leaveTypeLabel(l.type) };",
    'leave: alert shows who and days')

# تقرير الحضور جوه التطبيق: ورقة A4 عرضية واحدة بنفس تصميم التقرير المعتمد
from patch_report import patch_report as _patch_report
_patch_report(rep)
from patch_follow import patch_follow as _patch_follow
_patch_follow(rep)
from patch_overview import patch_overview as _patch_overview
_patch_overview(rep)
from patch_att_geo import patch_att_geo as _patch_att_geo
_patch_att_geo(rep)
from patch_emp_week import patch_emp_week as _patch_emp_week
_patch_emp_week(rep)

os.makedirs(os.path.join(ROOT, 'new'), exist_ok=True)
NEWDIR = os.path.join(ROOT, 'new')
APP_FILE = 'app-%s.html' % BUILD_ID

# التطبيق في ملف باسم البيلد: الرابط ده جديد كل نشر، فالكاش (المتصفح أو CDN) مستحيل يقدم نسخة قديمة
open(os.path.join(NEWDIR, APP_FILE), 'w', encoding='utf-8').write(out)
open(os.path.join(NEWDIR, 'version.txt'), 'w', encoding='utf-8').write(BUILD_ID + '\n')
open(os.path.join(NEWDIR, 'current.txt'), 'w', encoding='utf-8').write(BUILD_ID + '\n')

# لودر صغير ثابت: بيقرا current.txt بطلب مش متكرر، وبعدين يحوّل على ملف البيلد الجديد
LOADER = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<title>\u062f\u0641\u062a\u0631 \u0627\u0644\u0641\u0631\u064a\u0642</title>
<style>html,body{margin:0;height:100%;background:#f1f5f9;color:#334155;font-family:system-ui,-apple-system,sans-serif}
#wrap{display:flex;align-items:center;justify-content:center;height:100%;font-size:14px;font-weight:700}
a{color:#4f46e5}</style>
</head>
<body>
<div id="wrap">\u0628\u0646\u0641\u062a\u062d \u0627\u0644\u062a\u0637\u0628\u064a\u0642\u2026 <a href="__APP__">\u0627\u0636\u063a\u0637 \u0647\u0646\u0627</a></div>
<script>
(function () {
  var FALLBACK = '__APP__';
  var done = false;
  function go(name) {
    if (done) return;
    done = true;
    location.replace(name);
  }
  var timer = setTimeout(function () { go(FALLBACK); }, 2500);
  try {
    fetch('current.txt?t=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.text() : ''; })
      .then(function (t) {
        clearTimeout(timer);
        var v = (t || '').trim();
        if (/^\\d{8}-\\d{6}$/.test(v)) go('app-' + v + '.html');
        else go(FALLBACK);
      })
      .catch(function () { clearTimeout(timer); go(FALLBACK); });
  } catch (e) { clearTimeout(timer); go(FALLBACK); }
})();
</script>
</body>
</html>
""".replace('__APP__', APP_FILE)
open(os.path.join(NEWDIR, 'index.html'), 'w', encoding='utf-8').write(LOADER)

# المسارات القديمة بتحوّل على البيت الجديد
REDIRECT_TO_NEW = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<title>\u062f\u0641\u062a\u0631 \u0627\u0644\u0641\u0631\u064a\u0642</title>
<script>location.replace('../new/');</script>
</head>
<body style="font-family:system-ui,sans-serif;background:#f1f5f9;color:#334155;display:flex;align-items:center;justify-content:center;height:100vh;margin:0">
<p>\u0627\u0644\u062a\u0637\u0628\u064a\u0642 \u0627\u062a\u0646\u0642\u0644: <a href="../new/">\u0627\u0636\u063a\u0637 \u0647\u0646\u0627</a></p>
</body>
</html>
"""
open(os.path.join(ROOT, 'app', 'index.html'), 'w', encoding='utf-8').write(REDIRECT_TO_NEW)
open(os.path.join(ROOT, 'app', 'version.txt'), 'w', encoding='utf-8').write(BUILD_ID + '\n')
open(os.path.join(ROOT, 'version.txt'), 'w', encoding='utf-8').write(BUILD_ID + '\n')

ROOT_REDIRECT = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<title>\u062f\u0641\u062a\u0631 \u0627\u0644\u0641\u0631\u064a\u0642</title>
<script>location.replace('./new/' + location.search);</script>
</head>
<body style="font-family:system-ui,sans-serif;background:#f1f5f9;color:#334155;display:flex;align-items:center;justify-content:center;height:100vh;margin:0">
<p>\u0628\u0646\u0641\u062a\u062d \u0627\u0644\u062a\u0637\u0628\u064a\u0642\u2026 <a href="./new/">\u0627\u0636\u063a\u0637 \u0647\u0646\u0627</a></p>
</body>
</html>
"""
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(ROOT_REDIRECT)
open(os.path.join(ROOT, 'root_redirect.html'), 'w', encoding='utf-8').write(ROOT_REDIRECT)

# نسيب آخر 5 نسخ بس عشان الريبو ميكبرش
old = sorted(glob.glob(os.path.join(NEWDIR, 'app-*.html')))
for f in old[:-5]:
    os.remove(f)

print('written', len(out), 'chars; build', BUILD_ID)
