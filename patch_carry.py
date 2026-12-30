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
