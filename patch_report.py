# -*- coding: utf-8 -*-
"""التقرير جوه التطبيق: ورقة A4 عرضية واحدة بنفس تصميم الـ PDF المعتمد، لأي أسبوع."""

REPORT_CSS = """<style id="report-print">
/* ===== تقرير الحضور: ورقة A4 عرضية واحدة — نفس تصميم التقرير المعتمد ===== */
@font-face{ font-family:'Carlito'; src:url('carlito-r.woff2') format('woff2'); font-weight:400; font-style:normal; font-display:swap; }
@font-face{ font-family:'Carlito'; src:url('carlito-b.woff2') format('woff2'); font-weight:700; font-style:normal; font-display:swap; }

#reportStage{ overflow:hidden; -webkit-overflow-scrolling:touch; direction:ltr; }
#reportStage.zoomed{ overflow:auto !important; }
#reportScaler{ transform-origin: top left; width:281mm; }
.rp-sheet{
  width:281mm; background:#fff; color:#111111; box-sizing:border-box;
  font-family:'Carlito', Calibri, 'Segoe UI', Arial, sans-serif;
  direction:ltr; text-align:center; padding:0 0 2mm;
  -webkit-print-color-adjust:exact; print-color-adjust:exact;
}
.rp-sheet *{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.rp-sheet .rp-title{ font-size:17pt; font-weight:700; line-height:1.1; padding-top:1mm; }
.rp-sheet .rp-sub{ font-size:10pt; color:#4A4A4A; line-height:1.25; }
.rp-sheet .rp-rule{ border-top:0.9pt solid #DFE5EA; margin:2.2mm 0 0; }
.rp-sheet .rp-sec{ margin-top:2.4mm; }
.rp-sheet .rp-bar{ font-size:10pt; font-weight:700; height:5.6mm; line-height:5.6mm; padding:0; border:0.6pt solid #DFE5EA; border-bottom:none; }
.rp-sheet table.rp-tbl{ width:100%; border-collapse:collapse; table-layout:fixed; }
.rp-sheet .rp-tbl tbody tr{ height:auto !important; }
.rp-sheet .rp-tbl th, .rp-sheet .rp-tbl td{ border:0.5pt solid #DFE5EA; padding:0; line-height:1.05; }
.rp-sheet .rp-tbl th{ font-size:8.6pt !important; font-weight:700; height:8.1mm; }
.rp-sheet .rp-tbl th .wd{ font-size:7.9pt !important; }
.rp-sheet .rp-tbl td{ font-size:9pt !important; font-weight:700; height:6.5mm; }
.rp-sheet .rp-tbl td.idc{ font-size:8.6pt !important; }
.rp-sheet .rp-tbl td.l, .rp-sheet .rp-tbl th.l{ text-align:left; padding-left:1.8mm; }

#reportPrintHost{ display:none; }
@media print{
  @page{ size:A4 landscape; margin:8mm; }
  html, body{ background:#fff !important; margin:0 !important; padding:0 !important; }
  body.rp-printing > *{ display:none !important; }
  body.rp-printing #reportPrintHost{ display:block !important; }
  #reportPrintHost .rp-sheet{ width:auto; padding:0; }
}
</style>
"""

REPORT_NAV_BTN = """<button type="button" data-tab="report" class="tab-btn manager-only hidden px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1">
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide w-4 h-4"><path d="M6 9V2h12v7"></path><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path><rect width="12" height="8" x="6" y="14" rx="1"></rect></svg>
          التقرير
        </button>
        """

REPORT_SECTION = """    <!-- REPORT TAB: تقرير الحضور المطبوع -->
    <section id="tab-report" class="tab-panel hidden fade-in space-y-3">
      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex items-center justify-between gap-2">
        <button type="button" data-report-week="-1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">\u2039</button>
        <div class="text-center min-w-0">
          <div class="text-[11px] font-bold text-slate-500">تقرير الأسبوع</div>
          <div id="reportWeekLabel" class="font-extrabold text-slate-900 text-xs sm:text-sm truncate">\u2014</div>
          <button type="button" data-report-week="0" class="text-[11px] font-bold text-indigo-600 hover:text-indigo-800 mt-0.5">الأسبوع الحالي</button>
        </div>
        <button type="button" data-report-week="1" class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 font-extrabold text-sm">\u203a</button>
      </div>

      <div class="bg-white rounded-2xl border border-slate-200 p-3 shadow-sm flex flex-wrap items-center gap-2">
        <button id="reportPrintBtn" type="button" class="px-4 py-2.5 rounded-xl bg-[#2E90D1] hover:bg-[#1F76B0] text-white text-xs font-extrabold inline-flex items-center gap-1.5">
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide w-4 h-4"><path d="M6 9V2h12v7"></path><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path><rect width="12" height="8" x="6" y="14" rx="1"></rect></svg>
          طباعة / حفظ PDF
        </button>
        <button id="reportZoomBtn" type="button" class="px-3 py-2.5 rounded-xl border border-slate-200 bg-white text-slate-600 text-xs font-extrabold">تكبير</button>
        <span class="text-[11px] font-bold text-slate-500">ورقة واحدة A4 عرضي — نفس تصميم التقرير المطبوع.</span>
      </div>

      <div id="reportStage" class="rounded-2xl border border-slate-200 p-2">
        <div id="reportScaler"><div id="reportSheet" class="rp-sheet"></div></div>
      </div>
    </section>

    """

REPORT_JS = r"""    // ====== تقرير الحضور: نفس ورقة التقرير المعتمدة، لأي أسبوع ======
    // ترتيب الأقسام وأسماء الموظفين زي تقريره بالظبط. أي حد جديد بيدخل بالقسم اللي في بياناته،
    // ولو مفيش قسم بندخل بالشيفت الغالب عليه في الأسبوع.
    const RP_SECTIONS = [
      { name: 'Morning Shift',   fill: '#E8F1F8', ids: ['m1', 'm2', 'm14'] },
      { name: 'Mini Bar',        fill: '#F8F1E4', ids: ['m5', 'm9'] },
      { name: 'Afternoon Shift', fill: '#EAF3EA', ids: ['m7', 'm8', 'm3'] },
      { name: 'Butler',          fill: '#F2EEF8', ids: ['m10', 'm11'] },
      { name: 'Night Shift',     fill: '#E9EBEF', ids: ['m12', 'm13'] }
    ];
    const RP_DEPT = { 'الصبح': 0, 'ميني بار': 1, 'أفترنون': 2, 'باتلر': 3, 'نايت': 4 };
    const RP_EN_DAY = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
    const RP_EN_MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];

    function rpEsc(s) {
      return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function rpMix(hex, towards, k) {
      const h = String(hex).replace('#', ''), t = String(towards).replace('#', '');
      let out = '#';
      for (let i = 0; i < 6; i += 2) {
        const a = parseInt(h.substr(i, 2), 16), b = parseInt(t.substr(i, 2), 16);
        out += ('0' + Math.round(a * (1 - k) + b * k).toString(16)).slice(-2);
      }
      return out.toUpperCase();
    }

    // لون كل كود: عيلة M أخضر (و M-B تركواز)، A أزرق، N أسود، حروف البتلر بنفسجي، OFF أحمر
    function rpCodeColor(code) {
      const t = String(code || '').replace(/\s+/g, '').toUpperCase();
      if (!t) return '#111111';
      if (t === 'OFF') return '#B23A2E';
      if (t === 'V') return '#5D4037';
      if (t === 'THE' || t === 'END') return '#424242';
      if (t.indexOf('M-B') === 0) return '#00695C';
      if (t.charAt(0) === 'M') return '#1B5E20';
      if (t.charAt(0) === 'A') return '#0D47A1';
      if (t.charAt(0) === 'N') return '#212121';
      return '#4A148C';            // B-A, B-M, B-M5, 12-08 PM
    }

    function rpFamilySection(code) {
      const t = String(code || '').replace(/\s+/g, '').toUpperCase();
      if (!t || t === 'OFF' || t === 'V') return -1;
      if (t.indexOf('M-') === 0) return 1;
      if (t.indexOf('M') === 0) return 0;
      if (t.indexOf('A') === 0) return 2;
      if (t.indexOf('N') === 0) return 4;
      if (t.indexOf('B') === 0) return 3;
      return -1;
    }

    function rpSectionOf(emp) {
      for (let i = 0; i < RP_SECTIONS.length; i++) {
        if (RP_SECTIONS[i].ids.indexOf(emp.id) >= 0) return i;
      }
      const d = String(emp.dept || '').trim();
      if (Object.prototype.hasOwnProperty.call(RP_DEPT, d)) return RP_DEPT[d];
      const counts = [0, 0, 0, 0, 0];
      const arr = (emp.weeks && emp.weeks[weekStartForRender()]) || [];
      arr.forEach(function (c) { const s = rpFamilySection(c); if (s >= 0) counts[s]++; });
      let best = 0;
      for (let j = 1; j < 5; j++) { if (counts[j] > counts[best]) best = j; }
      return best;
    }

    function rpDMY(iso) {
      const p = String(iso).split('-');
      return p[2] + '/' + p[1] + '/' + p[0];
    }

    function renderReport() {
      const sheet = document.getElementById('reportSheet');
      if (!sheet) return;
      const start = weekStartForRender();
      const dates = weekDates(start);
      const lbl = document.getElementById('reportWeekLabel');
      if (lbl) {
        const a = new Date(start + 'T00:00:00');
        const b = new Date(dates[6] + 'T00:00:00');
        const fmt = function (d) { return d.toLocaleDateString('ar-EG', { day: 'numeric', month: 'long' }); };
        lbl.textContent = fmt(a) + ' \u2014 ' + fmt(b) + ' ' + b.getFullYear();
      }
      const buckets = [[], [], [], [], []];
      (state.employees || []).forEach(function (emp) { buckets[rpSectionOf(emp)].push(emp); });

      let html = '<div class="rp-title">Monthly Attendance Report</div>'
        + '<div class="rp-sub">Department: Food &amp; Beverage (Room Service)</div>'
        + '<div class="rp-sub">Period: ' + rpDMY(dates[0]) + ' - ' + rpDMY(dates[6]) + '</div>'
        + '<div class="rp-rule"></div>';

      buckets.forEach(function (list, si) {
        const sec = RP_SECTIONS[si];
        html += '<div class="rp-sec"><div class="rp-bar" style="background:' + rpMix(sec.fill, '#6E6E6E', 0.16) + '">' + sec.name + '</div>';
        html += '<table class="rp-tbl" style="background:' + sec.fill + '"><colgroup><col style="width:11.5mm"><col style="width:51mm"><col span="7"></colgroup><thead><tr>';
        html += '<th>ID</th><th class="l">Employee Name</th>';
        dates.forEach(function (d) {
          const dt = new Date(d + 'T00:00:00');
          html += '<th>' + ('0' + dt.getDate()).slice(-2) + '-' + RP_EN_MON[dt.getMonth()] + '<br><span class="wd">' + RP_EN_DAY[dt.getDay()] + '</span></th>';
        });
        html += '</tr></thead><tbody>';
        list.forEach(function (emp, ri) {
          const codes = rosterOf(emp, start) || [];
          html += '<tr><td class="idc">#' + (ri + 1) + '</td><td class="l">' + rpEsc(emp.name) + '</td>';
          for (let i = 0; i < 7; i++) {
            const c = codes[i] || '';
            html += '<td style="color:' + rpCodeColor(c) + '">' + rpEsc(c) + '</td>';
          }
          html += '</tr>';
        });
        html += '</tbody></table></div>';
      });
      sheet.innerHTML = html;
      fitReport();
    }

    function fitReport() {
      const stage = document.getElementById('reportStage');
      const sc = document.getElementById('reportScaler');
      const sheet = document.getElementById('reportSheet');
      if (!stage || !sc || !sheet) return;
      if (stage.classList.contains('zoomed')) { sc.style.transform = 'none'; sc.style.height = 'auto'; return; }
      const avail = Math.max(220, stage.clientWidth - 16);
      const w = sheet.offsetWidth || 1062;
      const k = Math.min(1, avail / w);
      sc.style.transform = 'scale(' + k.toFixed(4) + ')';
      sc.style.height = Math.round(sheet.offsetHeight * k) + 'px';
    }

    function toggleReportZoom() {
      const stage = document.getElementById('reportStage');
      if (!stage) return;
      stage.classList.toggle('zoomed');
      const b = document.getElementById('reportZoomBtn');
      if (b) b.textContent = stage.classList.contains('zoomed') ? 'تصغير' : 'تكبير';
      fitReport();
    }

    function printReport() {
      const sheet = document.getElementById('reportSheet');
      if (!sheet) return;
      let host = document.getElementById('reportPrintHost');
      if (!host) { host = document.createElement('div'); host.id = 'reportPrintHost'; document.body.appendChild(host); }
      host.innerHTML = '';
      const clone = sheet.cloneNode(true);
      clone.removeAttribute('id');
      clone.style.transform = 'none';
      // شبكة أمان: لو المحتوى طلع أطول من ورقة A4 عرضي، نصغّره لحد ما يدخل في ورقة واحدة
      const avail = 194 * 96 / 25.4;
      const sh = sheet.offsetHeight || 0;
      clone.style.zoom = (sh > avail) ? (avail / sh).toFixed(4) : '';
      host.appendChild(clone);
      document.body.classList.add('rp-printing');
      const done = function () {
        document.body.classList.remove('rp-printing');
        host.innerHTML = '';
        window.removeEventListener('afterprint', done);
      };
      window.addEventListener('afterprint', done);
      setTimeout(function () { window.print(); setTimeout(done, 2000); }, 80);
    }

    (function () {
      const pb = document.getElementById('reportPrintBtn');
      if (pb) pb.addEventListener('click', printReport);
      const zb = document.getElementById('reportZoomBtn');
      if (zb) zb.addEventListener('click', toggleReportZoom);
      document.querySelectorAll('[data-report-week]').forEach(function (b) {
        b.addEventListener('click', function () { shiftWeek(Number(b.dataset.reportWeek)); renderReport(); });
      });
      window.addEventListener('resize', function () { if (state.activeTab === 'report') fitReport(); });
      // أي تعديل في الجدول لازم يظهر في التقرير على طول
      const _rs = renderSchedule;
      renderSchedule = function () {
        _rs.apply(null, arguments);
        if (state.activeTab === 'report') { try { renderReport(); } catch (e) {} }
      };
    })();

"""


def patch_report(rep):
    rep('</head>', REPORT_CSS + '</head>', 'report: css')
    rep('<button type="button" data-tab="leaves" class="tab-btn px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1">',
        REPORT_NAV_BTN + '<button type="button" data-tab="leaves" class="tab-btn px-2.5 sm:px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-bold text-slate-600 hover:bg-slate-100 transition inline-flex items-center gap-1">',
        'report: nav button')
    rep('    <!-- LEAVES TAB -->', REPORT_SECTION + '<!-- LEAVES TAB -->', 'report: tab section')
    rep("      if (tab === 'overview') {\n        renderChart();\n      }",
        "      if (tab === 'overview') {\n        renderChart();\n      }\n      if (tab === 'report') {\n        renderReport();\n      }",
        'report: setTab hook')
    rep('    function setTab(tab) {', REPORT_JS + '    function setTab(tab) {', 'report: js')
