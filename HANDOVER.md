# Handover — دفتر الفريق (staff app)

## Live URL and how deploys happen
- Live (canonical, 28 Dec): **https://daftaralfariq.github.io/daftar-alfariq/new/**
  - `/new/` is a tiny loader that reads `new/current.txt` with a cache-busting query and redirects to `new/app-<BUILD_ID>.html`. Because every build is a brand-new filename, a stale browser or CDN cache cannot serve an old app. build.py writes the loader, `current.txt`, `version.txt` and the versioned app file on every run, and keeps the last five app files.
  - `/app/` and the repo root now redirect to `/new/`.
  - Old (still works, redirects): https://daftaralfariq.github.io/daftar-alfariq/app/
- Host: GitHub Pages on repo `daftaralfariq/daftar-alfariq`, branch `main`, Pages source = `/` (repo root). Free tier, nothing paid, no build server.
- The repo root `index.html` and `app/index.html` are only redirects to `./new/`. The real app is `new/app-<BUILD_ID>.html`.
- **A deploy is a commit to `main`.** Pages rebuilds in about a minute and the new build is live. There is no other deploy path (Netlify was abandoned: its free credit ran out).
- A private repo has no GitHub Pages on the free plan, so keep this repo public. (Learned the hard way: flipping it private 404s the site until it is made public again and Pages is re-enabled.)

## Changing the app
1. `src/app-gemini.html` is the original app. `build.py` takes it and applies ~200 labelled replacements, each one asserting it matched exactly once, then writes `app/index.html` + the version files. A broken assumption fails the build instead of shipping a half-patched page.
2. Edit `src/app-gemini.html` for markup changes, or add a `rep(...)` block in `build.py` for behavioural patches (that is how every feature since 26 Dec was added; the file is one long, commented, ordered patch list).
3. `python3 build.py` (Python 3 stdlib only, no packages).
4. Commit `build.py`, `src/`, everything under `new/`, the redirects and `version.txt`, then push to `main`.

## Build / version mechanism
- `BUILD_ID` is a timestamp `YYYYMMDD-HHMM` written to `app/version.txt` and `version.txt`.
- The page fetches `version.txt` on load, on tab focus, and every 30 minutes; if it differs from the running build it reloads once with `?v=<id>`. This is what beats the 10-minute HTML cache on GitHub Pages, which had been leaving his phone on an old build.
- The build id is shown in the manager banner and on the login card, so you can always tell which build a phone is running.

## Supabase
- Project ref `fwsyhjtuippyvfoyvxen`, URL `https://fwsyhjtuippyvfoyvxen.supabase.co`, free tier.
- The **publishable (anon) key is public**: it is served inside the page and also sits in `build.py`. Every table has RLS on and is revoked from `anon`; all reads and writes go through `security definer` RPCs.
- Tables that matter:
  - `team_codes(team_id, manager_hash, staff_hash)` — bcrypt hashes of the two shared codes.
  - `team_state(team_id, data jsonb)` — one row per team: `employees[]`, `leaves[]`, `meta`. This is the whole app state.
  - `team_photos(team_id, emp_id, data)` — base64 photos, shrunk on the phone before upload.
  - `emp_codes(team_id, emp_id, code_hash, disabled)` — one bcrypt code per employee.
- Team id: `room-service` (13 employees, ids `m1`…`m13`).
- SQL, in order: `schema.sql`, `photos.sql`, `emp_codes.sql`, `geo_attendance.sql`, `auth_security.sql` (code lockout + 6-digit personal codes), `presence.sql` (inside-the-hotel heartbeat), `logins.sql` (manager entry log) — all 28 Dec. `pending_check.sql` is the monitor query.
- RPCs: `app_status`, `app_setup`, `app_get` (returns state; filters to one employee when the code is a personal code), `app_patch` (manager-only for employees/meta; forces `empId` + `pending` on a personal code's leave), `app_emp_code` (manager sets/disables/deletes a personal code), `app_shared_code` (manager switch for the shared staff code), `app_att_geo` (location check-in), `app_photos`, `app_photo_set`.
- Status keys inside `att[date]`: `present` = «شغل», `leave` = «إجازة», `off` = «راحة»; no key = «لسه». Legacy `absent`/`late` values are displayed as «لسه» and never counted as leave or work.
- Location flag: `employees[].attSrc[date] = 'geo'` (location) or `'manual'` (a human tap). The manager's row shows «من الموقع» / «بالإيد» from it. `app_att_geo` accepts only today's date in Africa/Cairo, only when the day is unmarked and not إجازة/راحة, and a personal code can only mark itself.

## What is still open
- **2026 carry-over balances per employee** — waiting on his paper sheet. Set them with «تعديل الرصيد» on the employee card (the carry field). Until set, carry reads 0.
- **Shared-code switch** — built and currently ON (الموظفين tab → «الكود المشترك للفريق»). Turn it off once every employee has a personal code.
- **Personal codes** — built; none set on his team yet. Each employee: card → «كود الموظف» → 4+ digits → save.
- Leave deduction and the owner-only work-days counter both start **1 Jan 2027**; before that the app records days but counts nothing.
- Not built, if he asks: payroll/hours worked, night-shift allowances, exporting the roster, SMS/push notifications.

## Secrets — what a new agent needs and where to get it
- To change or deploy the app: **a GitHub credential with write access to `daftaralfariq/daftar-alfariq`**. Nothing else. The app itself needs no secret to build.
- To read data outside the app (the leave monitor, ad-hoc SQL): a Supabase credential. Two options, both secrets:
  - a Supabase **personal access token** for the project owner (management API, can run SQL), or
  - a **team code** (the staff code is enough: `app_get` with the publishable key returns pending leaves).
- Neither may travel through a chat message. Collect them through the vault, or have the owner put them in the agent's environment.

## Handover to the next agent (27 Dec 2026, 23:25 — new owner agent)

- Working clone: `/workspace/daftar-alfariq` (workspace box). Local secrets, both mode 600 and gitignored, never in a chat:
  - `.sb_gh` — GitHub fine-grained PAT, contents read+write on `daftaralfariq/daftar-alfariq` only, expires 27 Mar 2027. Push with:
    `git -c credential.helper='!f() { echo username=daftaralfariq; echo password=$(cat /workspace/daftar-alfariq/.sb_gh); }; f' push origin main`
  - `.sb_pat_rw` — Supabase scoped PAT, **write** (project `room-service-team`, full access to that one project, 90 days, expires 27 Mar 2027). Use it for DDL/migrations through `POST /v1/projects/<ref>/database/query`.
  - `.sb_pat` — Supabase scoped PAT (project `room-service-team`, read-only, 90 days, expires 27 Mar 2027). Read-only SQL:
    `curl -s -X POST "https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only" -H "Authorization: Bearer $(cat .sb_pat)" -H "Content-Type: application/json" -d '{"query":"..."}'`
    (the old `instinct-setup` account token still exists until 3 Jan 2027; delete it once the new one is proven).
- Deploy verified end to end: commit `e085540` → Pages rebuilt → `app/version.txt` = `20261227-2320` and the live page carries the same BUILD_ID.
- Leave monitor no longer drives the browser: it runs `pending_check.sql` through the read-only SQL API every 30 minutes, compares ids with `reported_leaves.json`, reports new ones to the parent agent only, then commits the updated json. No trigger, so a quiet cycle costs one query.
- Layout checks before a deploy: headless Chrome is available in the workspace box, e.g.
  `google-chrome --headless=new --disable-gpu --no-sandbox --window-size=400,900 --virtual-time-budget=8000 --screenshot=/tmp/x.png "https://daftaralfariq.github.io/daftar-alfariq/app/"`, then view the PNG.

## 28 Dec 2026, 17:00 — manager sessions + lists as tables (build 20261228-165817)

- `app_login_log` accepts `p_emp='manager'` for a manager login (server side); the client logs `'manager'` from `enterApp`. `empNameOf('manager')` = «المدير (انت)» and the row carries an indigo «مدير» pill instead of a presence state.
- The manager is not a team member: `loginFlags()` filters `manager` out (so his devices don't trip the "more devices than the team" or "one device, two names" notes), and the presence list skips him.
- Presence list always renders the whole team (employees → fresh heartbeats → today's logins, sorted inside → outside → unknown), with a header row and an amber note when nobody sent a heartbeat. The login list got column headers and an explanatory row inside the table when empty.
- Verified on a throwaway `zz-mgr-test` team at 400 px via an iframe harness, then purged every `zz-%` row (team_state, team_codes, emp_codes, presence, app_logins, team_photos). Real team untouched: 13 employees, 2 leaves, `team_codes` row for `room-service` intact.
- Live check: `/new/current.txt` = 20261228-165817, `/new/app-20261228-165817.html` carries the same BUILD_ID, `/new/` = 200.

## 28 Dec 2026, 17:38 — why a colleague never showed up in the entry log (build 20261228-173533)

- Cause: with the shared team code the app logs only when a name is already remembered on that phone (`GEO_WHO_KEY`) or the person picks their name in the location card. A first-time team-code login wrote nothing, and the person also stayed out of «جوه الفندق».
- Fix: `enterApp` now, for `sessionRole === 'staff'` with no remembered name, clears a stale id and opens a one-tap «مين انت؟» modal (`whoModal` + `whoList`). Picking stores the name, logs the open and starts the location heartbeat; the modal never shows for the manager or a personal code.
- Verified on throwaway team `zz-log-test` (staff code only): fresh profile -> modal with 3 names -> pick -> `app_logins` row; row deleted, same profile reopened untouched -> new row appeared. 400 px screenshot checked.
- Live: `/new/current.txt` = 20261228-173533, live page boots with «نسخة 20261228-173533». The live page hard-codes the real team, so behavioural tests use the identical build file plus a live smoke test.
- Note: `app_login_log` dedupes the same name from the same device within 10 minutes, so a quick second open adds no row.
- Real data untouched after cleanup: 1 team (room-service), 13 employees, 1 `team_codes` row; `app_logins` holds only the manager's own 17:29 login.

## 28 Dec 2026, 23:20 — old links and old builds can no longer fail silently (build 20261228-231750)

- `/` and `/app/` serve a tiny page that `location.replace`s to `../new/` with a visible Arabic link as fallback; both were confirmed in a real browser to land on the current build.
- New `versionGuard()` in `enterApp`: fetches `current.txt` with `cache:'no-store'` and compares it to `BUILD_ID`. A mismatch shows a fixed amber bar («النسخة دي قديمة — مش هتسجل على النسخة الحالية. افتح النسخة الجديدة» + link) and `location.replace('./')` after 6 s. This closes the tab-left-open and old `app-<build>.html` in history cases, where the page looked normal but ran old code.
- Verified locally against the identical build file with a throwaway team: mismatched `current.txt` -> bar appears and the page jumps; matching -> no bar (check for the rendered `id="oldBuildBar"` element, not the string, which also appears in the script).
- Live: `current.txt` = 20261228-231750; `/`, `/app/`, `/new/` all end on BUILD_ID 20261228-231750 in headless Chrome.
- Builds older than 231750 do not carry the guard themselves; they are protected the next time they load `/new/` or an old path.

## 28 Dec 2026, 23:50 — permissions, naming, alerts, monthly report (builds 234054 / 234245 / 234623)

- **Permissions (server-enforced, `rbac.sql`)**: `app_get` now returns, for the shared staff code, only the caller's own employee record (with his `att`), his own leaves, and `team_schedule` (id/name/role/dept/schedule for the weekly roster). No presence, no logins, no `emp_codes`. Staff must send `p_emp` (the name they picked) or they get no employee data. `app_patch` is manager-only for employees/leaves/meta; the 4-arg overload that allowed staff to edit leaves was dropped. Employee leave requests go through `app_leave_request(p_team,p_code,p_emp,p_type,p_from,p_to,p_reason,p_device)` which forces his own id and status `pending`.
- **Naming**: the location state word is «مفيش نبضة» (was «مجهول»), so an identified person never reads as unknown. The «مين انت؟» picker has no skip: a team-code login must name itself. Manager rows carry «المدير (انت)» + a «مدير» badge.
- **Employee screen**: tabs are attendance + schedule only; his own balance/requests card with «طلب إجازة»; manager cards hidden and the data behind them no longer sent.
- **Alerts (`alerts_check.sql`, every 10 minutes)**: pending leave requests + shift started 15 min ago with no mark. The client shows a «تنبيهات» card on the manager overview plus a count on the leaves tab, and can raise a browser notification while open. Alerts start 1 Jan 2027.
- **The roster lives in `employees[].weeks[<weekStartSunday>]`** (codes M/A/N/M7-7/N7-7/M-B/B-A/B-M/B-M5/M-B7/12-08 PM/V/OFF/THE/END), NOT in the flat `schedule` field. `alerts_check.sql` reads `weeks` and maps start times: M 9:00, A 13:00, N 21:00, M7-7 7:00, N7-7 19:00, 12-08 PM 12:00; V/OFF and the B-*/THE/END codes produce no alert until the owner confirms their times.
- **Monthly report**: manager overview → «تقرير الشهر» → month picker, per-employee شغل/إجازة/راحة/مسجّل counts from attendance only, team total, saved as a PNG via canvas.
- **Still to build**: (3) shift swap (employee requests → colleague agrees → manager approves; roster shows the swap, attendance still decides the day) and (4) offline tolerance (mark saved on the phone, sent when the network returns, keeping the original time and tagged as recorded late).

## 29 Dec 2026, 01:32 — notes, day lock, offline marks, weekly backups

- **Notes to one employee** (`notes.sql`): `app_notes` + `app_note_send` (manager only) / `app_notes_list` (employee sees only his own) / `app_note_read` (addressee only). UI: «ملاحظة» on each employee card; the employee gets a card at the top of his attendance screen with «من المدير», the date and «تم الاطلاع»; the manager sees «اتقريت HH:MM».
- **Day confirmation** (`locks.sql`): `app_day_locks` + `app_day_confirm` / `app_day_reopen` (manager only, reopen time recorded). `app_att_geo` (both overloads), `app_patch` (attendance and leave changes) and `app_leave_request` refuse anything touching a confirmed day. `app_get` returns `day_locks` to the manager. UI: green bar with «فتح اليوم» on the attendance screen; the monthly report footnote lists the month's confirmed days.
- **Offline marks** (`offline.sql`): `app_att_geo_at(p_at)` accepts a date within the last 3 days, tags `attSrc='geo-late'` when the mark is more than 10 minutes old, stores `attAt[date]`, and does not touch `status`/`statusDate` for a past day. Client keeps a queue in localStorage (`att_queue_v1`), flushes on open, on `online`, and on each 3-minute heartbeat; the attendance screen shows «من الموقع — اتسجل متأخر».
- **Weekly backups** (`backups.sql`): `app_backups` + `app_backup_snapshot` (pg_cron job `daftar-weekly-backup`, Sunday 00:00 UTC = 02:00 Cairo, keeps 8) + `app_backup_now/list/get/restore` (manager only). Restore takes a safety snapshot first, then restores team_state, notes and day locks; codes are not copied. UI: overview → «نسخة احتياطية» (take, download CSV, restore).
- Restore proven on `zz-bk`: reopen a lock, change attendance, delete an employee → restore → all three reverted identically.
- **Still to build**: shift swap (employee asks → colleague agrees → manager approves; the roster shows it, attendance still decides the day), the missing check-out alert, and an edit log.

## 30 Dec 2026, 09:25 — علامة «لسه مش متحمّل» على رصيد الإجازة (build 20261230-092501)

- **المشكلة**: المرحّل من 2026 لسه مش متحمّل، فكل رصيد بيقرأ 21 من غير ما حد يعرف إنه مش نهائي.
- **الحل**: علامة صغيرة «لسه مش متحمّل» (ذهبي) في: كارت الموظف في «الموظفين» تحت الرصيد، كارت الموظف في شاشته، وسطر في «طلباتك» («رصيد الإجازة لسه مش متحمّل — الأرقام مش نهائية»).
- **بتظهر إمتى**: طول ما `carry` مش متسجل (null/فاضي) للموظف. أول ما يتحمّل أي رقم (حتى صفر) بتختفي لوحدها — مش محتاجة أي إعداد.
- **مفيش أي تغيير في الأرقام ولا في الحساب ولا في أي قفل**: العلامة عرض بس. اتأكد: بعد تحميل مرحّل 5 لموظف تجريبي، الرصيد بقى 26 والعلامة اختفت.
- ملاحظة للكود: `carryOf` في البناء الحالي بيرجّع 0 لما المرحّل مش متسجل، فعلامة «مش متحمّل» بتقرأ السجل الخام (`emp.carry`) مش `carryOf`.

## 30 Dec 2026, 00:03 — Karim اتضاف بكود مؤقت (build 20261230-000307)

- **م14 «Karim»**: اتضاف في آخر القايمة (ord 13)، روم سيرفيس، من غير حضور ولا جدول ولا رصيد مسجل، وحالته «لسه».
- **الكود**: 4200 مؤقت (رقم ورقته لسه ماوصلش). علامة `codeTemp: true` على السجل، والكارت بيعرض «كود شخصي: 4200 · مؤقت»، ومودال الكود بيقول إنه مؤقت.
- **مفيش تعارض**: 4200 مش مستخدم لموظف تاني، ومش كود المدير ولا كود الفريق.
- **الفريق بقى 14**، و13 كود كلهم 4 أرقام ومختلفين. Kirollos (0756) وEhab (1241) زي ما هما، مفيش حذف.
- **ملاحظة**: الكود المؤقت لازم يتغيّر لما رقم ورقة كريم ييجي — من «الموظفين» ← «كود الموظف».

## 29 Dec 2026, 17:35 — تغيير كود المدير من جوه الجلسة (build 20261229-173555)

- **السؤال**: «بيبان فين الكود ليا؟» — كود المدير مش بيتعرض في أي مكان، ومفيش طريقة لقراءته (هاش bcrypt بس).
- **الحل** (`manager_code.sql` + كارت «كود المدير» في تاب «الموظفين»): اللي داخل بكود المدير يقدر يحط كود جديد
  (مرتين)، والقديم بيتمسح بالاستبدال. الجلسة الحالية بتكمل بالكود الجديد (localStorage بيتحدّث).
- **ممنوعات**: كود الفريق (`dup_team`)، كود أي موظف (`dup_emp` + اسم الموظف)، أقل من 4 أرقام، حروف.
- **مين يقدر**: جلسة مدير بس — أي كود موظف بيرجع `forbidden`.
- **لو نسي الكود وهو بره خالص**: التطبيق مش بيقدر يساعده (مفيش دخول = مفيش تغيير)؛ الطريق الوحيد إعادة تعيين من السيرفر بكود مؤقت.
- اتأكد على `zz-mc`: القديم بيقف، الجديد بيدخل، الموظف مرفوض، التكرار مع كود موظف مرفوض، والباقي شغال زي ما هو.

## 29 Dec 2026, 16:31 — أكواد الموظفين من ورقة صاحب العمل + المدير بيقراها (build 20261229-163117)

- **القاعدة**: الكود = رقم الموظف في ورقة صاحب العمل، بأصفار قدامه لحد 4 أرقام (220 ← 0220، 815 ← 0815، و1159/1241 زي ما هما).
- **اللي اتحط على الفريق الحقيقي**: 13 كود، كلهم 4 أرقام، ومفيش كود متكرر (اتأكد: `count(distinct code_plain)=13`)، ومفيش كود بيساوي كود المدير ولا كود الفريق (اتأكد بمقارنة الهاش من غير ما نعرف الكود).
- **الأسماء**: الـ13 اسم في الورقة طابقوا 13 موظف بالظبط، و«Kieolos Emad» في الورقة = Kirollos Emad في التطبيق.
- **القراءة للمدير**: `codes_show.sql` — عمود `code_plain` + RPC `app_emp_codes_read` (مدير بس، وبيرجع forbidden لأي حد تاني). الواجهة بتعرض «كود شخصي: 0220» في كارت كل موظف في «الموظفين»، وكذلك جوه مودال «كود الموظف».
- **الموظف مش بيشوف أكواد**: `app_get` للموظف مالهاش أي `emp_codes`، والـRPC بيرفض غير المدير.
- **مقايضة معروفة**: عشان المدير يقدر يقرا الكود، الكود بقى متخزن مقروء في الداتابيز (الهاش هو اللي بيتحقق منه الدخول). ده مقصود بطلب صاحب العمل، والبديل كان إني مقدرش أوريه الكود تاني.
- **الموظف الـ14 (Karim)**: يتضاف من «الموظفين» ← «إضافة موظف»، وبعدها كوده = رقمه بأصفار قدامه لحد 4.

## 29 Dec 2026, 16:28 — الكود الشخصي 4 أرقام (build 20261229-162824)

- **قرار صاحب العمل**: «لكل موظف 4» — الكود الشخصي بقى 4 أرقام بدل 6.
- **السيرفر** (`codes4.sql`): `app_emp_code` بقى يقبل 4 إلى 12 رقم (أرقام بس)، ويرفض التكرار:
  `dup_emp` لو الكود مستخدم لموظف تاني (وبيرجّع مين)، و`dup_team` لو الكود هو كود المدير أو كود الفريق
  (ده كان هيدي الموظف صلاحيات المدير لأن `_role_for` بيجرّب أكواد الفريق الأول).
- **الحماية زي ما هي**: bcrypt، قفل الجهاز بعد 10 محاولات غلط في 10 دقايق، كود الفريق ورا السويتش.
- **الواجهة**: المودال بيقبل 4 أرقام (maxlength 12)، رسايل واضحة للتكرار، وبانر «كود شخصي شغال».
- **الكود مش بيتعرض**: الداتابيز فيها هاش بس (bcrypt) + طول الكود. مفيش أي طريقة تقرأ كود قديم.
  المدير بيكتب الكود بنفسه في «الموظفين» وبيحتفظ بقايمته عنده، والتطبيق بيقول له لو الكود متكرر.
- اتأكد على فريق تجريبي `zz-c4`: 4 أرقام بتتحفظ، التكرار مرفوض، الدخول بكود 4 أرقام بيوري سجل صاحبه بس،
  و10 محاولات غلط بتقفل الجهاز لوحده من غير ما تأثر على الأجهزة التانية.

## 29 Dec 2026, 14:17 — الألوان: كحلي + ذهبي دافي (build 20261229-141730)

- **القرار**: صاحب العمل شاف معاينتين واختار الكحلي: «الأزرق أحلى». النبيتي (burgundy) اترفض: «مش حلوة» ومش منشور.
- **الطبقة**: `<style id="palette-navy">` بتتحقن قبل `</head>` من `patch_navy.py` في آخر build.py — مفيش أي تغيير في الماركب أو الجافاسكريبت أو الأرقام.
- **الألوان**: أبيض للصفحة، كحلي `#16324F` للتاب النشط والأزرار الأساسية، ذهبي `#B08D3F` للانتظار والتنبيه بس، نص `#1F2933`، وحدود `#E1E7ED`.
- **الحالات**: شغل أخضر `#2C6B4F`، إجازة أزرق مطفّي `#2F5D7C`، راحة/لسه ذهبي مطفي، رفض `#9B3B47`.
- اتأكد على 400 px: نظرة عامة المدير، شاشة الموظف، وقايمة الموظفين (شغل / لسه / إجازة) — كلها مقروءة والثلاث حالات متفرقة باللون.
- الفرق الوحيد بين البناء السابق والبناء ده هو بلوك الستايل (اتأكد بمقارنة الملفين بعد شيل البلوك ورقم البناء: متطابقين).

## 29 Dec 2026, 13:47 — shift swap (built, NOT live yet)

- **Server** (`swaps.sql`): `app_swaps` table + `app_swap_look` / `app_swap_request` / `app_swap_answer` / `app_swap_decide` / `app_swaps_list`, plus helpers `_roster_code`, `_roster_swap`, `_emp_name`, `_emp_has_code`.
- **Flow**: employee asks a colleague for one day (today .. +60) → colleague agrees → manager approves → `app_swap_decide` swaps the two codes in `employees[].weeks[weekStart][dow]` in one transaction. Attendance is untouched; a confirmed day (day lock) refuses both the request and the approval.
- **Refused cases**: past day, > 60 days, no roster cell for either side, same shift on both sides, a `V` (annual leave) on either side, an already-open swap on that day for either person, locked day.
- **Who can do what**: request = the employee himself (personal code, or staff code + name); agree = the colleague only (or the manager); approve/reject = manager only. Employee sees only swaps he is part of.
- **Colleague without a personal code**: the request still records, but the app tells the employee it goes straight to the manager, and the manager's card says «الزميل ملوش كود».
- **UI**: «تبديل شيفت» next to «طلب إجازة» on the employee's requests card, with the swap list (status + موافق/لأ buttons for the colleague); the manager sees open swaps in «محتاج مراجعتك» with اعتمد / ارفض, and the roster updates after approval.
- Tested on `zz-look` (real RPCs, real roster write, permission refusals, locked day). Real team untouched: 13 employees, weeks and 2 leaves unchanged, zero swap rows.
- **Live**: build 20261229-135719 (pushed 29 Dec 13:57).

## 29 Dec 2026, 12:30 — design pass: simpler overview, minimal employee screen (build 20261229-123011)

- **Manager overview**: the weekly shift chart is removed (owner's call) together with the chart.js CDN. The four KPI tiles are compact (icon + 10 px label, one number, one thin sub-line) and keep every number: total, شغل النهارده + %, إجازات اليوم + راحة النهارده, طلبات إجازة معلقة. The presence and login counters are one card with two rows, each still opening its own list. تقرير الشهر / نسخة احتياطية / تنبيهات الموبايل are one thin text row. The «محتاج مراجعتك» box appears only when there is something to review.
- **Employees sheet**: the overview name list is gone; one row «الموظفين — N موظف» opens `teamModal` (same pattern as the presence list) with everyone's status and a link to the attendance screen. `renderOverviewLists` now fills `#teamList`.
- **Employee screen** (role `emp` and the shared-code session): one card with his name, status today, وقت الحضور and his leave balance; then his manager notes, then «طلباتك» with «طلب إجازة» and his own requests, then «حضورك من الموقع». Hidden for employees: the day stepper and date picker (`#attDayNav`), the search/department/status filters (`#attFilterCard`), the attendance table (`#attTableCard`), the «تحديث الحالة» column, and the manager explainer box. The weekly roster tab is unchanged and still visible to employees.
- The employee banner no longer says he can see the team's status; it says he sees his own attendance, balance and requests.
- Server-side rules are untouched: an employee session still receives only his own record.
- Verified at 400 px on a throwaway copy of the team (`zz-look`), with before/after screenshots sent to the owner for approval; approved («تمام») before publishing.

## 31 Dec 2026, 12:32 — manager saves were failing (fixed, server only)

- **Symptom**: the owner's edits never persisted. He removed two employees and they came back; he renamed one and the old name stayed.
- **Cause**: the app adds `p_device` to every RPC call (device lock, `auth_security.sql`). But a later migration — `rbac.sql` line 190 — ran `drop function if exists public.app_patch(text, text, jsonb, text)` and re-created only the three-argument `app_patch`. So every manager save returned PostgREST 404 "no such function". `apiRpc` throws on a non-200, `pushChanges` shows «مفيش نت — التعديل لسه ما اتحفظش على السيرفر», and the 10-second `refreshFromServer` puts the server copy back on screen. Reads were fine (`app_get` kept `p_device`), which is why the app looked half-working.
- **Fix (server, no app build, no data change)**: `app_patch(p_team, p_code, p_patch, p_device default null)` with the body and rules that were live (day locks, manager-only), `_role_for(p_team, p_code, p_device)` and the `locked` / `bad_code` split. The default keeps an older cached app (3-arg call) working. Grants moved to the 4-arg signature.
- **Durability**: `schema.sql`, `emp_codes.sql`, `rbac.sql`, `locks.sql` now all define the device-aware signature and grant it, and the dropping line in `rbac.sql` is gone. Re-applying any of them can no longer re-break the app.
- Verified on a throwaway team: manager save ok (4-arg and 3-arg), shared code forbidden, personal code forbidden, wrong code refused. Real team untouched by the test.
- **Side effect on the owner's device**: the first successful save carried his pending removal, so the two employees left the list at 12:32 on 31 Dec, ahead of the midnight job. Their December record was already exported on 30 Dec (`/workspace/exports/leavers-dec-record-final-20261230-172848.json`) and is in the 28 Dec app backup. Their personal code rows were deleted at 12:33 on the owner's instruction.

## 31 Dec 2026, 15:50 — وقت الحضور التلقائي كان بيتسجل فاضي (fixed, server only)

- **Symptom**: anyone whose attendance came from location («من الموقع») showed «—» in the وقت الحضور column. The owner's own mark (manual) had a time; the one employee who clocked in from the site did not.
- **Cause**: `app_att_geo` and `app_att_geo_at` wrote `att[date]`, `attSrc[date]` and `status`, but never `checkIn` — the field the table and the employee card print. Only the manual buttons set it (client-side). `attAt[date]` was written by `app_att_geo_at` only, and the app never reads it.
- **Fix (server, no app build, no reload)**: both geo functions now write `attAt[date]` (the exact instant) and `checkIn` (Cairo wall clock, the same «03:46 م» format the app produces) through a new helper `_cairo_clock(timestamptz)`. `app_att_geo_at` uses the stored `p_at` for both, so a mark queued offline keeps its original time and stays tagged «اتسجل متأخر»; `checkIn` is only touched when the date is today.
- **Durability**: `geo_attendance.sql`, `auth_security.sql`, `locks.sql` (both overloads) and `offline.sql` carry the new bodies plus `_cairo_clock`.
- Verified on a throwaway team `zz-att`: online geo → checkIn 03:49 م and attAt set; a mark sent with a 40-minute-old `p_at` → checkIn 03:09 م, src `geo-late`. Real team untouched; every `zz-%` row purged.
- **Still open**: `emp.checkIn` is one value per employee, not per date, so the time column shows today's time while the manager browses another day. Fixing that needs an app build (read `attAt[attDate]` when present).

## 31 Dec 2026, 15:53 — وقت الحضور بقى لكل يوم لوحده (build 20261231-155318)

- **Symptom**: flipping to an older date in الحضور showed today's time, because `emp.checkIn` is one string per employee, not per date.
- **Fix (app)**: new helpers `clockFromISO` / `attClockOf(emp, date)` / `setAttClock`. The وقت الحضور cell reads `attAt[attDate]` (exact instant, Cairo 12-hour format matching the app's «03:46 م»), falls back to `emp.checkIn` only for today, and shows «—» otherwise. The employee card uses the same helper for today.
- **Writing the time**: tapping a status, «تحضير الكل», and the location functions all store `attAt[date]`; clearing a status or approving a leave deletes it for that date.
- **Limit**: marks made before 15:50 today have no `attAt`, so those dates show «—». December is wiped at midnight, so from 1 Jan every mark carries its own time.
- **Limit**: the وقت الحضور column is `hidden md:table-cell` — it does not appear on phone widths. Not changed (layout decision for the owner).
- **Midnight**: `midnight.py` now strips `attAt` too, so no December times survive the reset.
- Verified on `zz-time` (a copy of the team with two different sets of times injected): 31 Dec showed 01:37/02:37/03:37/04:37 م, 30 Dec showed 07:12/08:12/09:12/10:12 ص, no JS errors. Real team untouched, `zz-%` purged.

## 31 Dec 2026, 16:00 — عمود وقت الحضور على الموبايل + جدول ١ يناير (build 20261231-160031)

- **Column**: `وقت الحضور` lost its `hidden md:table-cell` (header and cell), so it shows at phone width. It stays manager-only because the attendance table itself is only rendered for the manager. The time and its ص/م suffix are joined with a non-breaking space so «03:46 م» never breaks over two lines (legacy `checkIn` values included).
- **1 Jan roster** (week key `2026-12-27`, index 5 = Friday 1 Jan), written straight to `team_state` (no push, no announcement): M = Mohamed Hussin, Magdy Mohamed, Walid Hafez, Nada Salah; A = Esraa Hosny, Omar Moustafa, Malak Ibrahim; N = Mohamed Soliman, Mohamed Alaa; V = Mahmoud Galal (approved leave 1-4 Jan); OFF = Ali Waleed. The manager's own cell was left untouched. Walid had no `weeks` at all, so a week was created for him with 1 Jan = M.
- Source: the owner's 1 Jan poster, plus his two additions (Nada → Morning, Malak → Evening). Poster says «Amr Mostafa»; the employee is «Omar Moustafa» and was treated as the same person. Magdy is normally M-B (minibar) but the poster lists him under Morning, so plain M was used. Both flagged to the owner.

## 1 Jan 2027, 00:06 — midnight reset ran (live)

- Ran once at 00:06 after confirming it had not run (2 leaves, 25 marks, 1 day lock, 2 swaps, shared code on). Took 27s; the armed wake was deleted afterwards so it could not fire again.
- Result verified against the live database: `meta.staffCodeOn = false`; all 12 employees have empty `att` / `attSrc` / `attAt`, `checkIn` «—», status `none`, `ent` 21, `carry` 0; leaves 0; `app_day_locks`, `app_notes`, `app_logins`, `presence`, `app_swaps`, `auth_throttle`, `auth_device_throttle` all 0; 12 employees (Kirollos and Ehab were already removed on 31 Dec at 12:32, so the removal step removed nobody); 11 personal codes, none disabled; the 1 Jan column of `weeks['2026-12-27']` untouched.
- Export at midnight was empty (`/workspace/exports/leavers-dec-record-midnight-20270101-000617.json`); the real leaver record is `leavers-dec-record-final-20261230-172848.json`.
- Known consequence: Mahmoud Galal's approved leave 1-4 Jan was deleted with the other leave requests, so only 1 Jan still shows V (it is in the roster itself). Re-enter the leave if it should be tracked.

## 1 Jan 2027, 03:05 — تنبيه الإشعارات للموظفين في الشغل (build 20270101-030523)

- **What**: the old dismissible install card is replaced by a loud amber prompt at the top of the page, for staff only, shown on every open until notifications are actually on.
- **Gate** (`notifyCardNeeded`): role is not manager; the session has an employee id; NOT (Notification.permission === 'granted' AND `pushSubOk`); and `notifyInside !== false`.
- **`notifyInside`** is set from `geoMaybe`: `true` inside `GEO_RADIUS`, `false` outside, `null` when location is denied/unsupported/pending (so the prompt still shows when we cannot rule the hotel in or out). `notifyGate(v)` re-renders the card.
- **No dismissal for staff**: the إغلاق and مش دلوقتي buttons are gone (their listeners are null-guarded), and the old `installCardV1` localStorage dismissal is no longer read.
- **Does not block anything**: it sits in the page flow at the top, not as an overlay. Attendance/geo marking still runs underneath (verified: the geo line recorded «شغل» with the prompt on screen).
- **When it goes away**: as soon as permission is granted AND the subscription is saved (`pushSubOk = true` from `syncPushSub`), the card hides itself without a reload. Granted-but-not-subscribed (the iPhone case) keeps it visible, with the install steps.
- Verified on `zz-notify` at 430 px: employee inside → shown (302 px tall); employee outside → hidden; manager → hidden; granted+subscribed → `notifyCardNeeded()` false and the card hidden; granted without a subscription → still needed. No JS errors. Real team untouched; `zz-%` purged.
- **Web limits (unchanged)**: the permission dialog only opens from a tap; iOS needs the app on the Home Screen (16.4+) first; a person who once tapped «لا تسمح» must re-enable it in the browser's site settings — the app cannot re-prompt.

## 1 Jan 2027, 03:49 — design pass على التطبيق كله (build 20270101-034808)

- **Scope**: look only. One injected block, `<style id="design-pass">`, placed right after `<style id="palette-navy">` in `build.py`. No behaviour, data, label or roster change. Outside that block the only edit is two `<head>` lines.
- **Tokens (`:root`)**: ink `#1F2933` / `#4E5B68` / `#8B96A1`, lines `#E1E7ED` / `#EDF1F5`, navy `#16324F`, gold `#B08D3F`, radii 14 / 10 px, two shadows. Every `rounded-*`, `shadow-*` and `border-slate-200` utility now resolves to them, so radius and elevation are the same everywhere.
- **Typography**: body `line-height:1.62`; `text-[10px]` → 11 px, `text-[11px]` → 12 px, `.text-sm` 0.9 rem, `.text-2xl` 1.55 rem; `tabular-nums` on `td`/`th`/bold so the attendance times line up in the column.
- **Glassmorphism**: all `backdrop-filter` neutralised (16 blur utilities, all in the header); `header.sticky` is now solid white with a 1 px hairline.
- **Icons**: tab SVGs normalised to 18 px / stroke 1.9. The set itself was not redrawn.
- **Touch + a11y**: `input`/`select`/`textarea` min-height 44 px; `[data-set-status]` min-height 32 px with 10 px side padding; `.tab-btn` min-height 38 px; `:focus-visible` 2 px navy ring, 2 px offset.
- **Motion**: 120 ms transitions, `button:active` scale .985, `prefers-reduced-motion` zeroes transitions and animations. There are no keyframes in the app.
- **Table**: `tbody tr` min-height 54 px; `#attTableCard` carries the single quiet shadow.
- **Head**: `preconnect` to `https://fwsyhjtuippyvfoyvxen.supabase.co` (saves a DNS+TLS round trip before the first data call) and `<meta name="theme-color" content="#16324F">`.
- **Size**: 310,587 → 313,336 chars (+2.7 KB). No new library, no new font, no image added.
- **Deliberately not changed**: gradients (the only `gradient` strings in the file are unused Tailwind variables — nothing is painted), generic templates (there are none), the roster layout, the Arabic-first labels, and every flow. The conversion-rate point is skipped: a 12-person staff app has no funnel to convert.
- Verified on `zz-design` (a copy of the team) at 430 px: attendance screen and employee card before/after; the notification prompt still appears for a staff member inside the hotel; personal-code login and the manager code both work; no JS errors. Real team untouched (12 employees, 11 codes, the 1 Jan column and Mahmoud's V on 1 Jan intact); all `zz-%` rows purged.

## 1 Jan 2027, 12:41 — الموافقة بنوعين + إشعار المدير بكل طلب (build 20270101-124121)

- **قرار صاحب العمل (1 يناير، 12:39)**: «التطبيق يقولي الطلب وصل، وأنا أقرر إجازة ولا راحة»، والحضور بيسجله هو كل يوم بنفسه. الراوستر خطة بس، ومفيش أي رقم بيتحسب منه.
- **مفيش كتابة حضور عند الموافقة**: البلوك اللي كان بيكتب «إجازة» في حضور النهارده اتشال بالكامل. الموافقة بتغيّر الطلب وبس.
- **اختيار النوع**: زرارين واضحين في كارت الطلب — «موافقة · Vacation (يخصم من الـ 21)» و«موافقة · راحة (بدون خصم)» — واللي يختاره هو اللي بيتسجل في `leave.type`، مش نوع الطلب الأصلي. `LEAVE_DAYOFF = 'راحة'`. تحذير تجاوز الرصيد بقى بيظهر على اختيار Vacation بس، والكارت بيقول النتيجتين قبل ما يدوس.
- **إشعار الطلب**: `app_leave_request` بقى بيعمل `_push_queue` لـ `emp_id='manager'` بعنوان «طلب إجازة جديد» ونص «الاسم — من … لـ …». في التطبيق: الكارت في «محتاج مراجعتك» + بادج على تاب طلبات الإجازات، والنص بيقول الموظف والأيام ونوع الطلب.
- **اشتراك المدير**: زرار «تنبيهات الموبايل» عند المدير بقى بينادي `syncPushSub()` بعد الإذن، فاشتراكه بيتسجل بـ `emp_id='manager'`. قبل كده كان بيطلب الإذن ومش بيحفظ. لحد ما يدوسه مرة، الإشعار داخل التطبيق هو اللي بيوصله.
- **مش عملت pre-fill**: أيام الطلب المعتمد مش بتتحول لحضور ولا بتتكتب لوحدها. لو طلب pre-fill في المستقبل: تشيب «طلب معتمد» جنب الموظف، مش علامة حضور.
- **اتجرب على `zz-approve`**: طلب معلّق لـ m1، الموافقة بـ«راحة» → `status=approved`, `type=راحة`, والحضور زي ما هو؛ صف `push_queue` اتعمل باسم المدير؛ صفر أخطاء JS. الـ `zz-%` اتمسح من كل الجداول (بما فيها push) والفريق الحقيقي زي ما هو: 12 موظف، 12 علامة (9 شغل + 3 راحة)، 0 طلبات، 11 كود.

## 2 Jan 2027, 06:32 — ألوان صاحب العمل: أزرق فاتح + أسود + أحمر + أخضر (build 20270102-063249)

- **كلامه**: «أزرق فاتح اللون الأساسي، والكتابة سودا وحمرا، وأصغر شوية، وأخضر جوه التطبيق موزّع على الأقسام». ده تعديل ألوان وخط بس — مفيش أي تغيير في السلوك ولا البيانات ولا المحتوى ولا ترتيب الشاشات.
- **الأزرق الفاتح أساسي** بدل الكحلي: `--lb #2E90D1` (غامق للهوفر `#1F76B0`، تنتات `#E8F3FB` / `#D3E9F8`). كل `bg-indigo-*` و`text-indigo-*` و`border-indigo-*` والتاب النشط وأزرار الإجراء الأساسية، و`theme-color` في الهيد بقى `#2E90D1`.
- **الكتابة سودا**: body `#0B0B0B`، و`text-slate-900…300` اتحوّلوا لدرجات رمادي غامق مقروءة (`#0B0B0B` → `#9A9A9A`).
- **الأحمر للتأكيد**: `#C62828` — عدّاد الطلبات المعلّقة، تاريخ النهارده، «متأخر»، «غايب»، كارت «طلبات إجازة تحتاج مراجعة». مش مستخدم على أي حاجة مش تنبيه فعلاً.
- **الأخضر بيفصل الأقسام**: خط أخضر تحت الهيدر، شريط أخضر تحت التاب النشط، خط أخضر فوق محتوى كل قسم، وعناوين الكروت جوه الأقسام خضرا (`#1E6B44`). الأخضر كمان لـ«حاضر» وزرار الموافقة و«تحضير الكل» — فبقى موجود في كل قسم.
- **الأخضر/الأزرق في الراوستر**: أكواد الشيفت بقت ضمن نفس الأربعة ألوان: M أخضر، A وB أزرق، N أسود، OFF رمادي، V أحمر فاتح — والمفتاح فوق الجدول بقى مطابق للخلايا (قبل كده كان فيه تيل وموف مش من الألوان).
- **الخط أصغر خطوة**: `text-xs` 11.4px، `text-sm` 13.1px، `text-[10px]` 9.5px، `text-[11px]` 10.5px، `td/th` 0.8rem. **أهداف اللمس زي ما هي**: `.tab-btn` 38px، `[data-set-status]` 32px، `input/select/textarea` 44px.
- **البلوك**: `<style id="palette-lightblue">` بعد `<style id="design-pass">` في `build.py` — آخر بلوك في الهيد، فبيكسب. بلوك الكحلي القديم سايبه مكانه ومش بيتأثر (البلوك الجديد بيغطيه).
- **اتأكدت**: جولة على الخمس تابات بـ computed styles — صفر عنصر فيه الكحلي `#16324F` أو الذهبي `#B08D3F`، وصفر أخطاء JS، والتاب النشط `rgb(46,144,209)`، وحد القسم `rgb(46,139,87)`. اتجرب على `zz-color` (نسخة من الفريق) على 430px، والـ`zz-%` اتمسح بالكامل والفريق الحقيقي زي ما هو (12 موظف، 0 طلبات).

## 2 Jan 2027, 08:49 — «جدول جديد» مايتبعتش إلا لو المدير عدّل خانة (build 20270102-084910)

- **المشكلة (2 يناير 08:44)**: الفريق كله استلم إشعارين «جدول جديد» ومفيش جدول جديد. السبب إن التطبيق كان بيقرر «الجدول اتغيّر» بمقارنة الأسابيع في الحفظة الجاية مع آخر نسخة شافها، فأي حفظة بتحمل أسابيع مش متزامنة (مثلاً بعد ما أكتب الجدول من قاعدة البيانات) كانت بتطلع إشعار.
- **الإصلاح 1 — علم بدل مقارنة**: `rosterEdited` بيتحرّك في `applyShiftCode` بس، ولما الخانة تتغيّر فعلاً (نفس الكود مش تغيير). الإشعار بيتبعت لو `rosterEdited` و`patch.employees` موجودين، وبعدين العلم بيترجع. كمان نافذة كتم 60 ثانية: تعديلين ورا بعض = إشعار واحد مش اتنين.
- **الإصلاح 2 — الباتش بقى فرق مش نسخة كاملة**: `computePatch` بيبعت الموظف بمفاتيح اللي اتغيّرت بس (`delta`)، فحفظ الحضور مايبعتش `weeks` خالص. ومعاه على السيرفر `_merge_by_id` بقى `v || e` (دمج) بدل الاستبدال، فالمفاتيح اللي مش في الباتش بتفضل زي ما هي في السيرفر.
- **اللي ده بيمنعه**: لو كتبت الجدول من قاعدة البيانات والتطبيق مفتوح عند المدير، حفظه للحضور مكانش بيمسح الأسابيع الجديدة (قبل كده كان بيرجّعها للنسخة القديمة اللي في التطبيق)، ومكانش بيطلع إشعار.
- **التحقق على `zz-fix`** (نسخة من الفريق، كود مدير 9999):
  1. التطبيق محمّل، ثم كتبت `m10` السبت = `N` من قاعدة البيانات مباشرة، وبعدها بدقايق دوست حفظ حضور من التطبيق (اللي لسه متأخر) → **صفر إشعارات**، والسيرفر فضل `N` (الحضور اتغيّر والجدول مااتمسحش).
  2. تعديل جدول حقيقي من التطبيق (فتحت الخانة واخترت M) → **إشعار واحد بالظبط**.
  3. حفظ حضور تاني بعده → **لسه إشعار واحد**. صفر أخطاء JS.
- **ملاحظة**: الحماية دي بتشتغل مع البيلد الجديد. جهاز لسه على بيلد قديم (ماعملش reload) لسه بيبعت نسخة كاملة، فممكن يرجّع الجدول لو كتبته من قاعدة البيانات قبل ما يـreload.
- `zz-fix` اتمسح بالكامل، والفريق الحقيقي زي ما هو.

## 2 Jan 2027, 12:14 — تقرير الحضور جوه التطبيق: ورقة A4 عرضية واحدة (build 20270102-121450)

- **الطلب**: «ده اللي هنرفعه على الابلكيشن» — نفس تصميم التقرير اللي اعتمده (خلفيات الأقسام زي ما هي + لون لكل كود) يبقى هو شاشة التقرير/الطباعة جوه التطبيق: ورقة واحدة A4 عرضي من الموبايل، ولأي أسبوع.
- **تاب جديد «التقرير»** (مدير بس — `manager-only`): فيه نفس أزرار الأسابيع (‹ › والأسبوع الحالي) وبيشارك نفس `rosterWeekStart` بتاع تاب الجدول، فأي أسبوع تختاره في الجدول هو اللي يطبع.
- **الورقة**: عرض 281mm، نفس التقرير بالظبط — العنوان والسطرين، خمسة أقسام بترتيب وأسماء تقريره، عمود ID + Employee Name مكرر في كل قسم، 7 أيام (`dd-MMM` + اسم اليوم)، تنت لكل قسم زي ما اعتمده، والكود بلونه: M غامق أخضر `#1B5E20`، M-B تركواز `#00695C`، A أزرق `#0D47A1`، N أسود `#212121`، حروف البتلر بنفسجي `#4A148C`، OFF أحمر `#B23A2E`، V بني `#5D4037`. الألوان بالعيلة: `M7-7` و`M8-7` أخضر، `M-B7` تركواز، `N7-7` أسود — أكواد التطبيق اللي مش في تقريره بتقع في عيلتها.
- **قسم كل موظف**: `RP_SECTIONS` بأيديهات تقريره (m1,m2,m14 صبح / m5,m9 ميني بار / m7,m8,m3 أفترنون / m10,m11 باتلر / m12,m13 نايت). أي موظف جديد: قسمه من `dept`، ولو مفيش، من الشيفت الغالب عليه في الأسبوع. **فرق مقصود**: التطبيق فيه Ali Waleed قسمه «الصبح» وMahmoud Galal «أفترنون»، وتقريره بيحطهم أفترنون وميني بار — التقرير بيمشي على تقريره، وبيانات الموظفين مااتغيرتش.
- **الطباعة ورقة واحدة**: `@page{size:A4 landscape; margin:8mm}` + `print-color-adjust:exact` (من غيرها المتصفح مابيطبعش الخلفيات)، والزرار بياخد نسخة من الورقة في `#reportPrintHost` على `body` وبيطبعها لوحدها (الهيدر والتابات مخفيين)، وبعدها بينضف. شبكة أمان: لو المحتوى طلع أطول من 194mm، النسخة بتتصغّر بـ`zoom` لحد ما تدخل في ورقة واحدة.
- **على الشاشة**: الورقة بتتصغّر لتناسب عرض الموبايل، وزرار «تكبير/تصغير» بيعرضها 1:1 بالسكرول.
- **الخط**: Carlito (نفس خط الـPDF) كـ woff2 مقطوع — `new/carlito-r.woff2` 28KB و`new/carlito-b.woff2` 30KB — عشان يطلع على الموبايل بنفس شكل الطبعة.
- **مشكلتين اتصلحوا أثناء الشغل**: (1) قواعد التطبيق العامة `tbody tr{height:54px}` و`td,th{font-size:.8rem !important}` كانت بتضرب الورقة (كل صف 14mm) — اتغلبت بـ`height:auto !important` وحجم خط `!important` على الورقة بس. (2) الكلون كان بيفقد `#reportSheet` فكان بيرجع RTL وأعمدة معكوسة — كل ستايل الورقة بقى على كلاس `.rp-sheet`.
- **التحقق على `zz-report`** (نسخة من الفريق، كود مدير 9999): التاب بيظهر للمدير ومخفي للموظف (`display:none`)، الأسبوع الحالي 27/12–02/01 والأسبوع اللي بعده 03/01–09/01، و12 صف في 5 أقسام، وكل خانة مطابقة للي في الجدول. `Page.printToPDF` (A4 عرضي، `preferCSSPageSize`) طلع **صفحة واحدة 842×595** واتعرضت بصريًا. صفر أخطاء JS. الـ`zz-report` اتمسح والفريق الحقيقي زي ما هو.

## 2 Jan 2027, 12:27 — تاب «المتابعة»: مين وصله ومين فتح ومين لسه (build 20270102-122720)

- **الطلب**: «مين اللي وصله ومين فتح ومين ما فتحش» — وبعدها اتوضّح: بالتوقيت (مين فتح، مين دخل، مين خرج)، والإشعار نفسه يوصل.
- **جداول جديدة**: `sched_views` (سطر لكل موظف/أسبوع: `first_at`, `last_at`, `opens`) و`sched_publish` (وقت نشر كل أسبوع). RLS مقفول زي الباقي.
- **دوال جديدة** (`sched_reach.sql`): `app_sched_view` (الموظف بيسجّل فتحه، بتتحقق من الكود والاسم)، `app_sched_publish` (المدير بيسجّل وقت النشر — بتتنادى مع إشعار «جدول جديد»)، `app_sched_reach` (مدير بس: لكل موظف — اشتراك إشعارات، فتح الجدول، آخر فتح للتطبيق، آخر تأكيد عرض للإشعار، دخول/خروج النهارده من `presence`).
- **التاب** (مدير بس، زي التقرير): أزرار أسابيع بتشارك نفس `rosterWeekStart`، وسطر ملخّص «X من 12 فتحوا الجدول · Y عندهم إشعارات · آخر نشر …»، وتحته سطر لكل موظف.
- **إمتى بنعدّه «فتح»**: لو الأسبوع ليه وقت نشر، لازم الفتح يكون بعده. لو مااتنشرش من التطبيق (زي ٣–٩ يناير اللي كتبتها من قاعدة البيانات) مفيش وقت نشر، فبنعدّ أي فتح، والملخّص بيقول كده.
- **الصدق في اللي بنعرفه**: مفيش أي كلمة «اتوصّل». اللي بيظهر: «إشعارات مفعّلة/مفيش إشعارات» (اشتراك على السيرفر)، «فتح/لسه» (فتح الجدول)، «آخر فتح للتطبيق»، «دخل/خرج النهارده» (presence)، و«الإشعار اتعرض على جهازه» لما الـservice worker يبعت receipt فعلي. لو مفيش receipt مكتوب «مفيش تأكيد».
- **تسجيل الفتح**: `schedViewLog()` بتتنادى مع فتح تاب الجدول (وبتتكرر مرة واحدة لكل موظف/أسبوع في الجلسة). الموظف اللي داخل بكود الفريق لازم يكون اختار اسمه، وإلا مفيش سطر — لأن مفيش مين ننسبله الفتح.
- **الإشعار**: بيتسجّل في `push_queue` لحظة التعديل، و`push_send.py` (شغال كل ٥ دقايق) بيبعته — يعني أقصى تأخير ~٥ دقايق. مفيش تأكيد إن الموبايل عرضه إلا لو الـSW بعت receipt.
- **اتجرب على `zz-follow`**: 3 سطور فتح مسجّلة، دخول/خروج، اشتراك، وreceipt — التاب عرض «٣ من ١٢ فتحوا · ٣ عندهم إشعارات · آخر نشر النهارده ١١:٤٢ ص» والسطور بالتوقيت، صفر أخطاء JS، والتاب مخفي للموظف. الـ`zz-follow` اتمسح من كل الجداول الجديدة والقديمة.

## 2 Jan 2027, 12:53 — نظرة عامة: أرقام النهارده بس (build 20270102-125313)

- **كلامه**: كارت «دخلوا الأسبوع ده: ٦ من ١٢» بيضلّله — ناس فتحت أول الأسبوع ومش النهارده، فاالرقم بيوحي إنهم موجودين. عايز النهارده.
- **التغيير**: الكارت بقى سطرين، الاتنين النهارده: «فتحوا التطبيق النهارده: X من ١٢» و«لسه ما فتحوش النهارده: Y من ١٢». رقم الأسبوع اتشال من الشاشة (لسه موجود في قايمة «اعرف مين» كسطر تاني تحت النهارده).
- **المدير مش محسوب**: عدّاد النهارده بقى بيستثني سطر `manager` من السجل، فـ«٥ من ١٢» = خمس موظفين مش خمسة + المدير.
- **الباقي زي ما هو**: «سجّلوا حضور النهارده» و«جوه الفندق دلوقتي» كانوا أصلاً بالنهارده.
- **اتأكد على `zz-ov`** (نسخة من الفريق + ٥ سطور دخول النهارده): «٥ من ١٢» و«٧ من ١٢»، الحضور ٩ من ١٢، صفر أخطاء JS، والـ`zz-ov` اتمسح.

## 2 Jan 2027, 15:25 — إصلاح: الموظف كان بيشوف الجدول كله «—» (سيرفر، من غير بيلد جديد)

- **المشكلة**: في وضع الموظف أسبوع ٣–٩ يناير طلع كله شرطات، والمدير والتقرير شايفينه كامل.
- **السبب**: `app_get` في الفرع بتاع `r in ('emp','staff')` كان بيبني `team_schedule` بـ`id, name, role, dept, schedule` — **من غير `weeks`**. والجدول في التطبيق بيقرا `emp.weeks[weekStart]`، فمكانش يلاقي حاجة ويعرض «—» لكل موظف. فرع المدير بيرجّع `employees` كاملة بالـweeks، عشان كده المدير والتقرير كانوا صح. المشكلة دي أقدم من كتابة أسبوع ٣–٩ — أي أسبوع كان هيطلع شرطات عند الموظف.
- **الإصلاح**: زوّدت `'weeks', coalesce(e->'weeks','{}'::jsonb)` في `team_schedule` جوه `app_get` (`staff_schedule_weeks.sql`). مفيش أي تغيير في التطبيق ولا بيلد جديد — التعديل على السيرفر بس، وأي جهاز بياخده في أقل من ١٠ ثواني (التطبيق بيسأل السيرفر كل ١٠ ثواني).
- **اتأكد على `zz-emp`**: دخول بكود الفريق (بعد ما فتحت `staffCodeOn` للفريق التجريبي) → `team_schedule` بقى ١٢ موظف كلهم بـ`weeks`، والجدول في وضع الموظف عرض أسبوع ٣–٩ صح: Mina Malak A A A A A A M، Mohamed Hussin M M M M M M OFF، Magdy M-B ×5 + OFF + M-B، Esraa A A OFF A A A A — مطابق للمدير والتقرير. صفر أخطاء JS.
- **ملاحظة**: كود الفريق المشترك في الفريق الحقيقي مقفول (`meta.staffCodeOn=false`)، فالموظفين بيدخلوا بأكوادهم الشخصية — وده نفس الفرع اللي اتصلح.

## 2 Jan 2027, 15:58 — مين سجّل بالموقع ومين بالإيد (build 20270102-155829)

- **الطلب**: «أنا عملت حضور بنفسي للكل بالإيد، عايز يظهر مين فتح من الموقع برضو».
- **التاب «المتابعة»**: كل سطر بقى فيه كمان: «الحضور النهارده: حاضر · بالموقع · ٠٩:٥٧ ص» أو «حاضر · بالإيد · ٠٨:٤٠ ص» أو «راحة · بالإيد» أو «مفيش علامة حضور النهارده»، وسطر «فتح من الفندق ١١:٥٧ ص» أو «مفيش فتح من الموقع النهارده».
- **مصدر الحقيقة**: `attSrc` في بيانات الموظف (`geo` / `geo-late` / `manual`) + `attAt` للوقت، و`presence` (inside) لفتح التطبيق جوه النطاق. `app_sched_reach` بقى بيرجّع `att` و`att_src` و`att_at` لنهارده بحساب القاهرة.
- **تاب الحضور** كان أصلاً بيفرّق: تحت الحالة مكتوب «من الموقع» أو «بالإيد»، والوقت في العمود اللي جنبه — مفيش تغيير هناك.
- **الصدق**: «بالموقع» بتتكتب بس لما العلامة نفسها متسجلة من الـgeo (`attSrc='geo'`)، و«فتح من الفندق» بتتكتب بس لما فيه سطر presence جوه النطاق النهارده. أي حاجة تانية «بالإيد» أو «مفيش».
- **اتأكد على `zz-src`**: نهار فيه الحالتين (m1 وm8 بالموقع، الباقي بالإيد) — السطور طلعت صح: Esraa «حاضر · بالموقع · ٠٩:٥٧ ص» + «فتح من الفندق ١١:٥٧ ص»، Ali Waleed «حاضر · بالإيد · ٠٨:٤٠ ص» + «مفيش فتح من الموقع». صفر أخطاء JS، والـ`zz-src` اتمسح.

## 2 Jan 2027, 16:10 — «فتح من الفندق» في تاب الحضور نفسه (build 20270102-161025)

- **كلامه**: «لا عايزها في الحضور مش في المتابعة» — عايز سطر فتح التطبيق من الفندق جنب كل موظف في تاب الحضور، بعد ما يسجله بالإيد.
- **التغيير**: تحت «بالإيد / من الموقع» في عمود الحالة بقى فيه سطر تاني: «من الفندق ١١:٠٨ ص» (أخضر) لما فيه presence جوه النطاق النهارده، أو «مفيش فتح» (رمادي). بيظهر لليوم الحالي بس — لو التاريخ المختار مش النهارده السطر مش بيظهر.
- **المصدر**: نفس `app_sched_reach` بتاع المتابعة (`in_at` من `presence`)، متخزّن في الكلاينت دقيقة واحدة، ومن غير أي استدعاء زيادة لكل صف.
- **مفيش تغيير في السيرفر** في الخطوة دي — الدالة كانت بترجّع `in_at` خلاص.
- **اتأكد على `zz-att`**: m1 وm8 ليهم presence النهارده → «من الفندق ١١:٠٨ ص»؛ الباقي «مفيش فتح». صفر أخطاء JS، والـ`zz-att` اتمسح.
- **ملاحظة عرض**: العمود ضيق على الموبايل، فـ«مفيش فتح» بتلتف على سطرين قصيرين — مقروءة، ولو ضايقته نختصرها لكلمة واحدة.

## 2 Jan 2027, 16:22 — إصلاح عطل: التطبيق بيفتح والضغط مايعملش حاجة (build 20270102-162200)

- **العرض**: «بيفتح ومش بيدوس حاجة» — بعد بيلد 161025 (سطر «من الفندق» في تاب الحضور).
- **السبب**: لوب لانهائي في الكود اللي كتبته. `renderAttendanceTable` بتنادي `loadGeoOpen(callback)`، والـcallback بينادي `renderAttendanceTable` تاني، و`loadGeoOpen` وهي لاقية الداتا محفوظة بتنادي الـcallback فورًا — يعني رسم → تحميل → رسم → … لحد ما الستاك يقع (RangeError). الرسم بيحصل في `renderAll` وقت الفتح، فالخطأ كان بيوقف التطبيق قبل ما يربط أي زرار — عشان كده كان بيفتح ومفيش حاجة بتتضغط.
- **الإصلاح**: `loadGeoOpen` بتنادي `then(loaded)` بـ`loaded=true` بس لما البيانات تيجي من السيرفر فعلاً؛ لو محفوظة بتنادي `false` ومفيش رسم تاني. فالرسم بيحصل مرة واحدة بعد التحميل.
- **مفيش داتا ضاعت**: العطل كان في الواجهة بس (الكود وقع قبل أي كتابة). علامات الحضور اللي اتسجلت قبل كده زي ما هي في قاعدة البيانات (آخر `attAt` ٠٦:٤٠ ص لليوم).
- **اتأكد على `zz-fix2`**: التطبيق فتح كمدير، التابات بتفتح، أزرار الحالة بتتضغط، سطور «من الفندق / مفيش فتح» ظاهرة، صفر أخطاء JS.
- **الدرس**: أي تحميل بيتنادى من جوه دالة رسم لازم يرجّع علم «اتحمّل» — وإلا الـcallback يعمل لوب.

## 2 Jan 2027, 17:48 — الموظف بيشوف أحدث أسبوع منشور بس (build 20270102-174759)

- **كلامه**: الجدول القديم بيلخبط الموظفين وممكن يكتبوا رأيهم على جدول مش بتاعهم — عايز الموظف يشوف الأسبوع الجديد بس.
- **التغيير**: `weekStartForRender()` بيرجّع للموظف `newestWeekStart()` — أكبر مفتاح أسبوع فيه شيفتات فعلية في `weeks` (مش مجرد مفتاح فاضي). أول ما ينزل جدول جديد، ده اللي يظهر لوحده من غير ما يعمل حاجة.
- **مفيش تنقّل**: كارت الأسهم بيتخفي للموظف (`#weekNavCard`)، و`shiftWeek` بترجع من غير تغيير لو مش مدير — فحتى لو اتندهت من الكود مفيش طريق لأسبوع قديم.
- **المدير زي ما هو**: كل الأسابيع والأسهم شغالة.
- **اتأكد على `zz-empw`**: الموظف شاف «٣ يناير — ٩ يناير 2027» من غير أسهم، والخلية اللي فيها شيفتات صح (A A A A A A M لـm7)، و`shiftWeek(-1)` قسرًا رجّعت نفس الأسبوع. المدير شاف ٢٧ ديسمبر ولسه بيتنقّل (رجّع ٢٠ ديسمبر). صفر أخطاء JS، والـ`zz-empw` اتمسح.
