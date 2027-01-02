# -*- coding: utf-8 -*-
"""متابعة الجدول: مين وصله ومين فتح ومين لسه — تاب للمدير."""

FOLLOW_CSS = """<style id="follow-tab">
#followList .fw-pill{ padding:1px 8px; border-radius:9999px; font-size:10px; font-weight:800; border-width:1px; border-style:solid; white-space:nowrap; }
#followList .fw-on{ background:#E8F3EC; color:#1E6B44; border-color:#BFE0CC; }
#followList .fw-off{ background:#F1F5F9; color:#475569; border-color:#E2E8F0; }
#followList .fw-yes{ background:#E8F3EC; color:#1E6B44; border-color:#BFE0CC; }
#followList .fw-no{ background:#FDF3E7; color:#8A5A12; border-color:#F3DDBB; }
</style>
"""

FOLLOW_NAV_BTN = """<button type="button" data-tab="follow" class="tab-btn manager-only hidden px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1">
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide w-4 h-4"><path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"></path><circle cx="12" cy="12" r="3"></circle></svg>
          المتابعة
        </button>
        """

FOLLOW_SECTION = """    <!-- FOLLOW TAB: مين وصله ومين فتح الجدول -->
    <section id="tab-follow" class="tab-panel hidden fade-in space-y-3">
      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex items-center justify-between gap-2">
        <button type="button" data-follow-week="-1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">\u2039</button>
        <div class="text-center min-w-0">
          <div class="text-[11px] font-bold text-slate-500">متابعة الجدول</div>
          <div id="followWeekLabel" class="font-extrabold text-slate-900 text-xs sm:text-sm truncate">\u2014</div>
          <button type="button" data-follow-week="0" class="text-[11px] font-bold text-indigo-600 hover:text-indigo-800 mt-0.5">الأسبوع الحالي</button>
        </div>
        <button type="button" data-follow-week="1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">\u203a</button>
      </div>

      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm">
        <div id="followSummary" class="text-xs font-extrabold text-slate-900">\u2014</div>
        <div class="text-[10px] font-bold text-slate-500 mt-1.5 leading-relaxed">
          اللي التطبيق يعرفه بالظبط: الإشعارات متسجّلة على السيرفر ولا لأ، والجدول اتفتح جوه التطبيق ولا لأ، وآخر مرة التطبيق اتفتح.
          وصول الإشعار نفسه للموبايل مش بنقدر نتأكد منه.
        </div>
      </div>

      <div id="followList" class="bg-white rounded-2xl border border-slate-200 p-2 shadow-sm space-y-1.5"></div>
    </section>

    """

FOLLOW_JS = r"""    // ====== متابعة الجدول: مين وصله ومين فتح ومين لسه ======
    let schedViewSent = {};

    // الموظف بيسجّل فتح الجدول — سطر واحد لكل موظف في كل أسبوع
    function schedViewLog() {
      try {
        if (sessionRole === 'manager' || !sessionCode) return;
        const me = (sessionRole === 'emp') ? sessionEmp : ((typeof geoWhoId === 'function') ? geoWhoId() : null);
        if (!me || !getEmp(me)) return;
        const wk = weekStartForRender();
        const key = me + '|' + wk;
        if (schedViewSent[key]) return;
        schedViewSent[key] = 1;
        apiRpc('app_sched_view', { p_team: TEAM_ID, p_code: sessionCode, p_emp: me, p_week: wk }).catch(function () {});
      } catch (e) {}
    }

    function followClock(ts) {
      if (!ts) return '';
      try {
        const d = new Date(ts);
        const now = new Date();
        const hm = d.toLocaleTimeString('ar-EG', { hour: '2-digit', minute: '2-digit' });
        if (d.toDateString() === now.toDateString()) return 'النهارده ' + hm;
        const y = new Date(now.getTime() - 86400000);
        if (d.toDateString() === y.toDateString()) return 'امبارح ' + hm;
        return d.toLocaleDateString('ar-EG', { day: 'numeric', month: 'short' }) + ' ' + hm;
      } catch (e) { return ''; }
    }

    function followHM(ts) {
      if (!ts) return '';
      try { return new Date(ts).toLocaleTimeString('ar-EG', { hour: '2-digit', minute: '2-digit' }); } catch (e) { return ''; }
    }

    function renderFollow() {
      const box = document.getElementById('followList');
      if (!box) return;
      const wk = weekStartForRender();
      const lbl = document.getElementById('followWeekLabel');
      if (lbl) {
        const a = new Date(wk + 'T00:00:00');
        const b = new Date(a.getTime());
        b.setDate(b.getDate() + 6);
        const fmt = function (d) { return d.toLocaleDateString('ar-EG', { day: 'numeric', month: 'long' }); };
        lbl.textContent = fmt(a) + ' \u2014 ' + fmt(b) + ' ' + b.getFullYear();
      }
      box.innerHTML = '<div class="text-[11px] font-bold text-slate-500 px-2 py-3">بيتحمّل\u2026</div>';
      apiRpc('app_sched_reach', { p_team: TEAM_ID, p_code: sessionCode, p_week: wk }).then(function (res) {
        if (!res || !res.ok) {
          box.innerHTML = '<div class="text-[11px] font-bold text-slate-500 px-2 py-3 leading-relaxed">مش قادر أجيب البيانات دلوقتي. اقفل وافتح التطبيق تاني.</div>';
          return;
        }
        const rows = res.rows || [];
        const pub = res.published_at ? new Date(res.published_at) : null;
        const isOpened = function (r) { return !!r.view_last && (!pub || new Date(r.view_last) >= pub); };
        const opened = rows.filter(isOpened);
        const notifOn = rows.filter(function (r) { return r.notif; });
        const sum = document.getElementById('followSummary');
        if (sum) {
          sum.textContent = opened.length + ' من ' + rows.length + ' فتحوا الجدول'
            + ' · ' + notifOn.length + ' عندهم إشعارات'
            + (pub ? ' · آخر نشر ' + followClock(res.published_at) : ' · الأسبوع ده مااتنشرش من التطبيق');
        }
        box.innerHTML = rows.map(function (r) {
          const op = isOpened(r);
          const tail = op
            ? 'فتح الجدول ' + followClock(r.view_last) + (r.view_opens > 1 ? ' \u00b7 ' + r.view_opens + ' مرات' : '')
            : 'لسه ما فتحش الجدول';
          const inOut = (r.in_at || r.out_at)
            ? ((r.in_at ? 'دخل ' + followClock(r.in_at) : '') + (r.out_at ? ' \u00b7 خرج ' + followClock(r.out_at) : ''))
            : 'مفيش دخول/خروج مسجل النهارده';
          const recv = r.recv_at ? 'الإشعار اتعرض على جهازه ' + followClock(r.recv_at) : 'مفيش تأكيد إن الإشعار اتعرض';
          const attLbl = r.att === 'present' ? 'حاضر' : (r.att === 'off' ? 'راحة' : (r.att === 'leave' ? 'إجازة' : (r.att || '')));
          const attSrc = r.att_src === 'geo' ? 'بالموقع' : (r.att_src === 'geo-late' ? 'بالموقع (متأخر)' : 'بالإيد');
          const attLine = r.att
            ? ('الحضور النهارده: ' + attLbl + ' · ' + attSrc + (r.att_at ? ' · ' + followHM(r.att_at) : ''))
            : 'مفيش علامة حضور النهارده';
          const geoLine = r.in_at ? ('فتح من الفندق ' + followHM(r.in_at)) : 'مفيش فتح من الموقع النهارده';
          return '<div class="flex items-center justify-between gap-2 rounded-xl border border-slate-200 px-3 py-2">'
            + '<div class="min-w-0">'
            + '<div class="font-extrabold text-[12px] text-slate-900 truncate">' + rpEsc(r.name || r.id) + '</div>'
            + '<div class="text-[10px] font-bold text-slate-500 mt-0.5">' + tail + '</div>'
            + '<div class="text-[10px] font-bold text-slate-500">' + inOut + '</div>'
            + '<div class="text-[10px] font-bold ' + (r.att_src === 'geo' || r.att_src === 'geo-late' ? 'text-sky-700' : 'text-slate-500') + '">' + attLine + '</div>'
            + '<div class="text-[10px] font-bold ' + (r.in_at ? 'text-emerald-700' : 'text-slate-400') + '">' + geoLine + '</div>'
            + '<div class="text-[10px] font-bold text-slate-400">آخر فتح للتطبيق: ' + (r.last_open ? followClock(r.last_open) : 'مفيش سجل') + '</div>'
            + '<div class="text-[10px] font-bold text-slate-400">' + recv + '</div>'
            + '</div>'
            + '<div class="flex flex-col items-end gap-1 shrink-0">'
            + '<span class="fw-pill ' + (r.notif ? 'fw-on' : 'fw-off') + '">' + (r.notif ? 'إشعارات مفعّلة' : 'مفيش إشعارات') + '</span>'
            + '<span class="fw-pill ' + (op ? 'fw-yes' : 'fw-no') + '">' + (op ? 'فتح' : 'لسه') + '</span>'
            + '</div></div>';
        }).join('');
      }).catch(function () {
        box.innerHTML = '<div class="text-[11px] font-bold text-slate-500 px-2 py-3">مفيش نت — جرّب تاني.</div>';
      });
    }

    (function () {
      document.querySelectorAll('[data-follow-week]').forEach(function (b) {
        b.addEventListener('click', function () { shiftWeek(Number(b.dataset.followWeek)); renderFollow(); });
      });
    })();

"""


def patch_follow(rep):
    rep('</head>', FOLLOW_CSS + '</head>', 'follow: css')
    rep('<button type="button" data-tab="leaves" class="tab-btn px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1">',
        FOLLOW_NAV_BTN + '<button type="button" data-tab="leaves" class="tab-btn px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1">',
        'follow: nav button')
    rep('    <!-- LEAVES TAB -->', FOLLOW_SECTION + '<!-- LEAVES TAB -->', 'follow: tab section')
    rep("""      if (tab === 'report') {
        renderReport();
      }""",
        """      if (tab === 'report') {
        renderReport();
      }
      if (tab === 'follow') {
        renderFollow();
      }
      if (tab === 'schedule') {
        schedViewLog();
      }""", 'follow: setTab hook')
    rep('    function setTab(tab) {', FOLLOW_JS + '    function setTab(tab) {', 'follow: js')
    # وقت النشر بيتسجل مع إشعار «جدول جديد»
    rep("""              apiRpc('app_push_enqueue', { p_team: TEAM_ID, p_code: sessionCode, p_kind: 'schedule', p_title: 'جدول جديد', p_body: 'المدير نزّل جدول الشيفتات. افتح التطبيق تشوفه.' });""",
        """              apiRpc('app_push_enqueue', { p_team: TEAM_ID, p_code: sessionCode, p_kind: 'schedule', p_title: 'جدول جديد', p_body: 'المدير نزّل جدول الشيفتات. افتح التطبيق تشوفه.' });
              apiRpc('app_sched_publish', { p_team: TEAM_ID, p_code: sessionCode, p_week: weekStartForRender() }).catch(function () {});""",
        'follow: publish marker')
    # فتح الجدول بيتسجل كمان لما الموظف يغيّر الأسبوع وهو واقف على الجدول
    rep("""      renderSchedule();
      closeModal('shiftModal');""",
        """      renderSchedule();
      if (state.activeTab === 'schedule') schedViewLog();
      closeModal('shiftModal');""", 'follow: log on schedule edit render')
