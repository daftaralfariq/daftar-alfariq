# -*- coding: utf-8 -*-
"""نظرة عامة: أرقام النهارده بس — مين فتح التطبيق النهارده ومين لسه، بدل رقم الأسبوع."""

OVERVIEW_OLD_LABEL = """            <span class="text-[10px] font-bold text-slate-500">دخلوا النهارده</span>"""
OVERVIEW_NEW_LABEL = """            <span class="text-[10px] font-bold text-slate-500">فتحوا التطبيق النهارده</span>"""

OVERVIEW_OLD_BTN = """          <button type="button" id="loginBtn" class="mt-1 w-full flex items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-2.5 py-1.5">
            <span class="text-[11px] font-extrabold text-indigo-800">دخلوا الأسبوع ده: <span id="loginWeekLine">— من —</span></span>
            <span class="text-[10px] font-bold text-indigo-700 underline">اعرف مين</span>
          </button>"""
OVERVIEW_NEW_BTN = """          <button type="button" id="loginBtn" class="mt-1 w-full flex items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-2.5 py-1.5">
            <span class="text-[11px] font-extrabold text-indigo-800">لسه ما فتحوش النهارده: <span id="loginNotTodayLine">— من —</span></span>
            <span class="text-[10px] font-bold text-indigo-700 underline">اعرف مين</span>
          </button>"""

OVERVIEW_OLD_JS = """      document.getElementById('loginTodayLine').textContent = loginRows('today').length + ' من ' + total;
      document.getElementById('loginWeekLine').textContent = loginRows('week').length + ' من ' + total;"""
OVERVIEW_NEW_JS = """      // النهارده بس — الأسبوع مش رقم بيوصف حاجة النهارده
      const todayRows = loginRows('today').filter(function (r) { return r.id !== 'manager'; });
      const todayN = todayRows.length;
      const lt = document.getElementById('loginTodayLine');
      if (lt) lt.textContent = todayN + ' من ' + total;
      const ntl = document.getElementById('loginNotTodayLine');
      if (ntl) ntl.textContent = Math.max(0, total - todayN) + ' من ' + total;"""


def patch_overview(rep):
    rep(OVERVIEW_OLD_LABEL, OVERVIEW_NEW_LABEL, 'overview: today label')
    rep(OVERVIEW_OLD_BTN, OVERVIEW_NEW_BTN, 'overview: not-opened-today line')
    rep(OVERVIEW_OLD_JS, OVERVIEW_NEW_JS, 'overview: today-only counts')
