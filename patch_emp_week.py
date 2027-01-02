# -*- coding: utf-8 -*-
"""الموظف بيشوف أحدث أسبوع منشور بس — مفيش أسهم ولا أسابيع قديمة. المدير زي ما هو."""

NAV_OLD = """      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex items-center justify-between gap-2">
        <button type="button" data-week-nav="-1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">\u2039</button>"""

NAV_NEW = """      <div id="weekNavCard" class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex items-center justify-between gap-2">
        <button type="button" data-week-nav="-1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">\u2039</button>"""

WS_OLD = """    function weekStartForRender() {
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
    }"""

WS_NEW = """    // أحدث أسبوع فيه شيفتات فعلاً — ده اللي الموظف بيشوفه، وبيتغيّر لوحده أول ما جدول جديد ينزل
    function newestWeekStart() {
      let best = '';
      const list = (state.teamSchedule && state.teamSchedule.length) ? state.teamSchedule : (state.employees || []);
      list.forEach(function (e) {
        const w = (e && e.weeks) ? e.weeks : {};
        Object.keys(w).forEach(function (k) {
          const arr = w[k] || [];
          const has = arr.some(function (c) { return String(c == null ? '' : c).trim() !== ''; });
          if (has && String(k) > best) best = String(k);
        });
      });
      return best || currentWeekStart();
    }

    function isManagerView() { return sessionRole === 'manager'; }

    function weekStartForRender() {
      if (sessionRole && sessionRole !== 'manager') return newestWeekStart();
      if (!rosterWeekStart) rosterWeekStart = currentWeekStart();
      return rosterWeekStart;
    }

    function shiftWeek(delta) {
      if (sessionRole && sessionRole !== 'manager') { renderSchedule(); return; }
      if (delta === 0) { rosterWeekStart = currentWeekStart(); }
      else {
        const d = new Date(weekStartForRender() + 'T00:00:00');
        d.setDate(d.getDate() + 7 * delta);
        rosterWeekStart = isoOfDate(d);
      }
      renderSchedule();
    }"""

NAV_TOGGLE_OLD = """      const label = document.getElementById('scheduleWeekLabel');"""
NAV_TOGGLE_NEW = """      const navCard = document.getElementById('weekNavCard');
      if (navCard) navCard.classList.toggle('hidden', !isManagerView());
      const label = document.getElementById('scheduleWeekLabel');"""


def patch_emp_week(rep):
    rep(NAV_OLD, NAV_NEW, 'emp-week: nav card id')
    rep(WS_OLD, WS_NEW, 'emp-week: newest week for employees')
    rep(NAV_TOGGLE_OLD, NAV_TOGGLE_NEW, 'emp-week: hide nav for employees')
