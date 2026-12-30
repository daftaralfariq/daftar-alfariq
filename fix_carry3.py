b = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()

# 1) a visible note inside the leave card, independent of the hidden balance box
old1 = '''rep("""        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>""",
"""        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>
        <div id="mySwapsList" class="mt-2 space-y-1.5 text-xs"></div>""", 'swap: employee list slot')'''
new1 = '''rep("""        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>""",
"""        <div id="myCarryNote" class="hidden mt-2 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[10px] font-extrabold text-amber-800 leading-relaxed">رصيد الإجازة لسه مش متحمّل — الأرقام مش نهائية.</div>
        <div id="myLeavesList" class="mt-3 space-y-1.5 text-xs"></div>
        <div id="mySwapsList" class="mt-2 space-y-1.5 text-xs"></div>""", 'swap: employee list slot')'''
assert old1 in b
b = b.replace(old1, new1)

# 2) toggle it in renderMyLeave
old2 = '''      if (carryNotLoaded(emp)) {
        balEl.innerHTML = balEl.textContent + ' ' + carryPillHTML();
        detEl.textContent = detEl.textContent + ' · الرصيد لسه مش متحمّل — الرقم مش نهائي.';
      }'''
new2 = '''      const carryNote = document.getElementById('myCarryNote');
      if (carryNote) carryNote.classList.toggle('hidden', !carryNotLoaded(emp));
      if (carryNotLoaded(emp)) {
        balEl.innerHTML = balEl.textContent + ' ' + carryPillHTML();
        detEl.textContent = detEl.textContent + ' · الرصيد لسه مش متحمّل — الرقم مش نهائي.';
      }'''
assert old2 in b
b = b.replace(old2, new2)
open('/workspace/daftar-alfariq/build.py', 'w', encoding='utf-8').write(b)

p = open('/workspace/daftar-alfariq/patch_carry.py', encoding='utf-8').read()
p = p.replace('''      if (carryNotLoaded(emp)) {
        balEl.innerHTML = balEl.textContent + ' ' + carryPillHTML();''', new2 + '''

      if (carryNotLoaded(emp)) {
        balEl.innerHTML = balEl.textContent + ' ' + carryPillHTML();''', 1)
open('/workspace/daftar-alfariq/patch_carry.py', 'w', encoding='utf-8').write(p)
print('patched')
