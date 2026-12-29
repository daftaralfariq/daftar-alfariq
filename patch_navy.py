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
