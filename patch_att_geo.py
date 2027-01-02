# -*- coding: utf-8 -*-
"""تاب الحضور: «فتح من الفندق» جنب كل واحد — نفس سطر المتابعة، في نفس الصفحة اللي بيسجل فيها."""

ATT_OLD = """              ${vStat !== 'none' ? `<span class="block text-[9px] font-bold ${((emp.attSrc || {})[attDate] === 'geo') ? 'text-sky-600' : (((emp.attSrc || {})[attDate] === 'geo-late') ? 'text-amber-700' : 'text-slate-400')} mt-1">${((emp.attSrc || {})[attDate] === 'geo') ? 'من الموقع' : (((emp.attSrc || {})[attDate] === 'geo-late') ? 'من الموقع — اتسجل متأخر' : 'بالإيد')}</span>` : ''}"""

ATT_NEW = """              ${vStat !== 'none' ? `<span class="block text-[9px] font-bold ${((emp.attSrc || {})[attDate] === 'geo') ? 'text-sky-600' : (((emp.attSrc || {})[attDate] === 'geo-late') ? 'text-amber-700' : 'text-slate-400')} mt-1">${((emp.attSrc || {})[attDate] === 'geo') ? 'من الموقع' : (((emp.attSrc || {})[attDate] === 'geo-late') ? 'من الموقع — اتسجل متأخر' : 'بالإيد')}</span>` : ''}
              ${geoOpenLine(emp.id)}"""

GEO_JS = r"""    // ====== «فتح من الفندق» في تاب الحضور ======
    // نفس مصدر المتابعة بالظبط: presence جوه النطاق النهارده. مفيش تخمين.
    let geoOpenMap = null;      // { empId: in_at } لنهارده
    let geoOpenAt = 0;
    let geoOpenBusy = false;

    function geoOpenToday() { return (typeof cairoToday === 'function') ? cairoToday() : isoDate(); }

    // then(loaded) — loaded=true بس لما البيانات تيجي من السيرفر فعلاً.
    // (النداء بـtrue كل مرة كان بيعمل لوب: الرسم بينادي التحميل، والتحميل بينادي الرسم)
    function loadGeoOpen(then) {
      const fresh = geoOpenMap && (Date.now() - geoOpenAt < 60000);
      if (fresh) { if (then) then(false); return; }
      if (geoOpenBusy || sessionRole !== 'manager' || !sessionCode) return;
      geoOpenBusy = true;
      apiRpc('app_sched_reach', { p_team: TEAM_ID, p_code: sessionCode, p_week: weekStartForRender() }).then(function (res) {
        const map = {};
        if (res && res.ok && res.rows) res.rows.forEach(function (r) { if (r.in_at) map[r.id] = r.in_at; });
        geoOpenMap = map; geoOpenAt = Date.now(); geoOpenBusy = false;
        if (then) then(true);
      }).catch(function () { geoOpenBusy = false; geoOpenMap = {}; geoOpenAt = Date.now(); });
    }

    function geoOpenLine(empId) {
      if (sessionRole !== 'manager') return '';
      if (attDate !== geoOpenToday()) return '';
      if (!geoOpenMap) { loadGeoOpen(function (loaded) { if (loaded) { try { renderAttendanceTable(); } catch (e) {} } }); return ''; }
      const ts = geoOpenMap[empId];
      if (!ts) return '<span class="block text-[9px] font-bold text-slate-400 mt-0.5 whitespace-nowrap">مفيش فتح</span>';
      let hm = '';
      try { hm = new Date(ts).toLocaleTimeString('ar-EG', { hour: '2-digit', minute: '2-digit' }); } catch (e) { hm = ''; }
      return '<span class="block text-[9px] font-bold text-emerald-700 mt-0.5 whitespace-nowrap">من الفندق ' + hm + '</span>';
    }

"""


def patch_att_geo(rep):
    rep(ATT_OLD, ATT_NEW, 'att: hotel-open line in row')
    rep('    function renderAttendanceTable() {', GEO_JS + '    function renderAttendanceTable() {', 'att: geo helpers')
    # حمّل الخريطة مرة كل دقيقة لما الجدول يترسم
    rep("""      tbody.innerHTML = rows.map(emp => {""",
        """      loadGeoOpen(function (loaded) { if (loaded) { try { renderAttendanceTable(); } catch (e) {} } });
      tbody.innerHTML = rows.map(emp => {""", 'att: load hotel-open map')
