# دفتر الفريق — online staff app (Memo / Le Passage room service)

Live: https://daftar-alfariq.netlify.app

## Stack (all free, no card)
- **Supabase** project `room-service-team` (ref `fwsyhjtuippyvfoyvxen`, region eu-west-1, org "Room Service Team"), owner account memomalak32@gmail.com.
  - Tables `team_state` (single JSON document per team) and `team_codes` (bcrypt hashes of the two access codes). RLS on, no policies, grants revoked: anon can only call the RPCs.
  - RPCs: `app_status(team)` -> {setup}, `app_setup(team, staff_code, manager_code)`, `app_get(team, code)` -> {role, data, updated_at}, `app_patch(team, code, patch)` -> merges arrays by id; employees/employees_deleted/meta require the manager code.
  - TEAM_ID in the app = `room-service`.
  - Anon (publishable) key is embedded in index.html — that is normal and safe; it can only call the RPCs.
- **Netlify** site `daftar-alfariq` (site id `690d9115-040c-4977-95e8-4914a79218aa`), team memomalak32, Free plan.
  - Note: Netlify free sites are private by default (`sso_login: true`); it was set to `false` via API to make the link shareable.

## Files
- `original-gemini-app.html` — his app as extracted from the Gemini share link (localStorage version).
- `build.py` — turns the original into `index.html`: strips the Gemini runtime shims, adds the login/setup screen, replaces localStorage with Supabase RPC calls (diff-based patches), real schedule-based chart, demo-data reset button.
- `index.html` — the deployed build.
- `schema.sql` — the database schema/RPCs, applied via the Supabase Management API.

## Deploying a change
1. edit `build.py` (or `index.html` directly), run `python3 build.py`
2. `node --check main.js` (extract the big inline script first)
3. deploy with the Netlify API: POST /api/v1/sites/<site>/deploys with `{"files":{"index.html":"<sha1>"}}`, then PUT the file to /api/v1/deploys/<deploy>/files/index.html (Content-Type: application/octet-stream). Zip deploys of index.html land as path "/" with text/plain — do not use them.

## Known limits
- Staff mode is not per-person (shared staff code); leave requests can be filed in any name.
- No notifications.
- Supabase free project pauses after 7 days with no activity (data kept, one-click restore).
- Forgetting the manager code needs a DB reset.

## 27 Dec 00:26 update
- Real team loaded (13 people, ids m1–m13) directly into team_state: sections الصبح / ميني بار / أفترنون / باتلر / نايت, role روم سيرفيس, week empty ('none'), status 'none' ("لسه").
- Shift vocabulary changed to his sheet's: morning M, minibar M-B, evening A, night N, off. New neutral status 'none' + 'none' shift type (empty cell).
- Demo-reset button now only shows while demo ids (e1–e6) are present.
- team_codes was left empty on purpose so Memo chooses كود الفريق / كود المدير on first open.

## Second host (27 Dec 00:38) — Egypt fallback
netlify.app is unreachable from Egypt (ERR_CONNECTION_ABORTED on mobile data too), so the same index.html is also on GitHub Pages:
- https://daftaralfariq.github.io/daftar-alfariq/
- repo daftaralfariq/daftar-alfariq (public, free Pages), GitHub account daftaralfariq on memomalak32@gmail.com (password in vault).
- Deploy: PUT /repos/daftaralfariq/daftar-alfariq/contents/index.html with base64 content + branch main. Pages is already enabled from main /.
- Verified from that origin: app_status 200, app_get bad_code, manager login, real 13 employees loaded, one status write round-tripped.

Rejected routes: Firebase Hosting (needs his Google sign-in), Vercel (SMS phone verification), Cloudflare Pages (account created, token step needs email verification, *.pages.dev on the skip list), Supabase Storage (serves text/plain), Neocities (not pursued).

## Gate hardening (27 Dec 03:38)
The code screen used to depend on the Tailwind CDN for positioning, so a failed/slow CDN exposed the app shell (static manager banner + demo numbers, no data). Now:
- local CSS in the page: `body:not(.authed) > *:not(#authScreen){display:none!important}` plus #authScreen layout, so the gate works before any script runs;
- hideAuth() adds `authed`, showAuth() removes it; hideAuth is only reached through a successful app_get;
- boot() shows an explicit offline message when app_status fails, never the app.
Deployed to both GitHub Pages and Netlify.

## Leave balance (27 Dec 11:33)
- Per employee: `ent` (annual entitlement, default 21) and `carry` (carry-over, null = unknown).
- Remaining = ent + carry - approved annual days inside the current calendar year (resets 1 Jan).
- Shows on the employee card (replaced the fake "نسبة الالتزام" tile), as a column in the attendance table, and on each leave request card (pending shows "لو اتوافق").
- Manager: "تعديل الرصيد" dialog per employee; new-employee form has both fields.
- Approving over the remaining balance warns (confirm) but does not block.
- Helpers: entitlementOf / carryOf / daysInYear / leaveSummary / balanceOf / balanceCellHTML / balanceDetailText / leaveDaysLine / openBalanceModal in the inline script.
- Verified on a throwaway team ('room-service-test' + temp Netlify site, both deleted) so his codes were never touched.

## Logout / change code (27 Dec 11:40)
- Header button "تغيير الكود" (icon-only under sm) next to تصدير: clears CODE_KEY, stops polling, resets state, showAuth with a message. No confirm dialog. Visible in both manager and employee view.
- Verified on a throwaway team/site (deleted): logout → code card + message → re-login works.

## Attendance is the source of truth for day status (27 Dec 12:50)
Memo changes days at short notice and does not go back to edit the roster, so the roster is a plan only.
- `displayStatus(emp)` reads `emp.att[isoDate()]` only (legacy `emp.status`/`emp.statusDate` still honoured for today). No roster input at all.
- Marks are stored per date: `emp.att = {"YYYY-MM-DD": "present|late|absent|leave|off"}`. Today starts clean; past days stay in the year total.
- `annualDatesUsed(emp)` = approved annual leave request dates (excluding schedule off days) union dates marked `leave` in `emp.att`, deduped by date. Only `leave` deducts; `off` and `absent` deduct nothing.
- Setting a status writes `emp.att[today]` via `setAtt()`; approving a leave request covering today also calls `setAtt(emp,'leave')`. Mark-all-present skips leave/off.
- Attendance screen: banner with today's date and the rule; status filter includes راحة/لسه; five status buttons per row; warning toast when leave takes the balance negative (never blocks).
- Roster keeps V (annual leave) as a plan label with zero effect on status or balance.
- Verified at 400 px on a throwaway team: roster V ignored, leave = exactly -1, off/absent = 0 deduction with correct absent count, past-date leave counts in the year without changing today, all survives reload.

## Hosting status (27 Dec 12:50)
- Netlify now refuses new deploys: "Account credit usage exceeded - new deploys are blocked until credits are added". The netlify.app mirror is frozen at an older build and cannot be updated. Do not rely on it.
- GitHub Pages (github.io) is the live, updatable link and works on his mobile data in Egypt.
- Temporary verification sites are made on a temp public repo with Pages enabled, then set private (the PAT has no delete_repo scope) and their team rows deleted from Supabase.

## No leave counting before 1 Jan 2027 (27 Dec 13:20)
His timeline: the app is attendance only until 31 Dec 2026; the 21-day year starts 1 Jan 2027.
- `LEAVE_COUNT_START = '2027-01-01'`; `leavesCounted()` compares local `isoDate()` with it.
- `yearStartMs()` is floored at 1 Jan 2027, so `daysInYear()` returns 0 for any 2026 range and counts only the 2027 days of a request that spans the new year.
- `annualDatesUsed()` only takes `emp.att` days on/after 1 Jan 2027 in the current year.
- `carryOf()` returns 0 for null/empty: the opening carry-over starts at zero and can be set later per person without touching recorded days. `balanceOf()` returns `started` and `known: true`.
- Before the start date the UI shows "يبدأ 1 يناير / <base> يوم · مفيش خصم قبل كده" instead of a remaining number, the attendance banner carries a red note that nothing is deducted yet, marking إجازة toasts "مفيش خصم قبل 1 يناير 2027", leave cards read "مفيش خصم قبل 1 يناير 2027", and the over-balance confirm is skipped.
- Verified with a faked clock (5 Jan 2027): a 2026 leave mark does not count, a 2027 leave mark deducts exactly one, راحة and غايب deduct nothing, a 30 Dec - 2 Jan request counts 2 days, December-only counts 0. Verified today: marking إجازة changes nothing, approving a 29-31 Dec request needs no confirm and moves no balance.

## Manual employee ordering (27 Dec 14:15)
He asked to change the order of the employee list.
- Each employee carries `ord`; `applyOrder()` assigns `ord` by current index for anyone without one (so the default order is exactly the order he has now) and sorts `state.employees` by it. Called on login and on every server refresh, before `takeSnapshot()` so a plain load creates no patch.
- `moveEmp(id, dir)` swaps `ord` with the neighbour, re-sorts, then sets `serverSnapshot.employees = []` before `saveState()` so ALL employees' `ord` is pushed. Without that only the two swapped ones were sent and everyone else got a fresh number on reload, which scrambled the order.
- Card gets a two-button arrow group (chevron up/down) before تعديل / تعديل الرصيد / حذف, manager only, first card's up and last card's down disabled. Fits one line at 400 px.
- New employees get `ord` = max+1 via `applyOrder()` after the add form saves.
- Order follows everywhere the list is drawn (cards, attendance table, roster, leave dropdown) because the array itself is sorted.
- Verified at 400 px on a 4-person throwaway team: moved two people, server held ords for all four, reload restored the exact order, employee-code session saw the same order with no arrows.

## Employee photos (27 Dec 14:35)
He asked whether he could add a photo; main read it as one photo per employee on their card.
- Table `public.team_photos(team_id, emp_id, data text, updated_at)` (photos.sql), RLS on with no policies, reached only through two security-definer RPCs: `app_photos(p_team,p_code)` (any valid code) and `app_photo_set(p_team,p_code,p_emp,p_data)` (manager only, `data:image/` only, rejects over 400000 chars; empty data deletes the row).
- Photos are NOT in team_state, so the 30s poll never carries them. They load once per session via `loadPhotos()`.
- `shrinkImage(file, 320)` draws to a canvas, JPEG q0.75, steps quality down to 0.35 until the data URL is under 60,000 chars. A 1.9 MB 1600x1200 noise image came out at 16 KB; the gradient test at 3.9 KB.
- `avatarHTML(emp, idx, size, radius, text)` shows the photo with object-cover, else the initials circle. Used on the employee card and the attendance row.
- Edit modal has a photo block: preview, اختيار صورة (file input, accept image/*), مسح الصورة. The upload fires on حفظ so a cancelled edit changes nothing. Deleting an employee removes their photo.
- Free tier (supabase.com/pricing, checked 27 Dec): 500 MB database, 5 GB egress, 1 GB file storage, $0. Photos live in the database, currently 11 MB used; 13 photos at the 60 KB cap = 0.78 MB, about 0.15% of the free database.

## Weekly roster loaded + week navigation (27 Dec 18:30)
His 27 Dec 2026 - 2 Jan 2027 rota image is loaded as the current week.
- Week model: `emp.weeks['<sunday ISO>'] = [7 codes]`, Sunday-first to match his rota (the old grid ran Sat-Fri). Helpers: rosterWeekStart, shiftWeek, weekDates, codeAt/setCodeAt, rosterCodeCls, rosterFamily.
- Roster tab: week bar (arrows + label + الأسبوع الحالي), header shows day name + DD/MM, today's column tinted, cells carry the literal code (M, M-B, A, N, B-A, B-M, M7-7, M-B7, N7-7, B-M5, 12-08 PM, THE, END, V, OFF). table-fixed + column widths so all 7 days fit at 400 px without sideways scrolling.
- Editing a cell opens the code picker (known codes + مسح الخانة) plus a free-text box for any other code. Nothing is normalised: the stored value is what he sees.
- The roster still drives nothing in the balance: daysInYear/annualDatesUsed exclude a day only when ATTENDANCE marks it راحة.
- Loaded rows (Sunday 27/12 -> Saturday 2/1): m1 M M M M M7-7 M OFF; m2 OFF M M M M7-7 M-B M; m3 M N N OFF M7-7 A A; m4 M M M M M7-7 M OFF; m5 M-B x4 M-B7 OFF M-B; m6 M M M M M7-7 THE END; m7 A x6 M; m8 A A A OFF A A A; m9 A x6 N; m10 B-A OFF B-M5 B-A B-A 12-08 PM OFF; m11 B-M B-M5 OFF B-M B-M V 12-08 PM; m12 N x4 N7-7 N OFF; m13 N OFF OFF N N7-7 N N.
- Verified cell by cell against the image at 400 px on a throwaway team with the same ids and codes; the real team's rows verified row by row in the database.

## Leave request card shows who is asking (27 Dec 18:30)
- Card now: photo/initials avatar, name, section · role, status badge, dates in Arabic, N يوم · type, the balance line (or the no-deduction line before 1 Jan), the reason, and موافقة / رفض. Newest first by createdAt then id, in the tab and the overview.
- Renaming an employee updates their cards immediately (the card reads the live employee record by empId); a deleted employee shows a clear not-found line.
- Root cause of the confusion: the staff leave form defaulted to the FIRST employee in the list, so a request could be filed in someone else's name. The picker now starts empty and submit is blocked until a name is chosen. One shared staff code still means the pick is self-declared.
- Pending count badge on the طلبات الإجازات tab already existed in renderKPIs; verified 2 -> 1 -> hidden.

## New leave request monitor (27 Dec 18:33)
- Wake schedule wakeschedule-01MAW5K8SHHMPAVNBZ848RYR7C, every 5 minutes, trigger = a pending request whose id is not in /workspace/daftar-alfariq/reported_leaves.json.
- SQL in pending_check.sql, PAT in .sb_pat (600, workspace only). Reported ids appended to reported_leaves.json; seeded with the one pending request main already knew about.

## Permanent home at /app/ + build visibility + auto-update (27 Dec 19:10)
- The app now lives at https://daftaralfariq.github.io/daftar-alfariq/app/ (app/index.html + app/version.txt). The old root URL serves a tiny page that redirects to ./app/ with the query string, so old links and saved shortcuts still land on the app.
- build.py writes index.html, app/index.html, app/version.txt, version.txt and root_redirect.html in one run, so both paths cannot drift.
- BUILD_ID (yyyyMMdd-HHmm at build time) shows on the code card and in the header banner next to the role notice, visible while logged in.
- Freshness: on load, on visibilitychange and every 30 min the page fetches version.txt with cache:no-store; if it differs from BUILD_ID it does location.replace('?v=<latest>') once (sessionStorage guard keyed on the target id, so no loop). Skipped while a modal is open so typing is not lost.
- No service worker and no Cache API usage anywhere (checked). GitHub Pages still sends cache-control: max-age=600 for the HTML, which is why the version check exists.
- Verified: /app/ 200 with BUILD_ID 20261227-1906, root redirects to /app/, header badge shows the id, and with app/version.txt temporarily set to a fake newer id a plain open of /app/ redirected itself to ?v=<fake> with no input; restored afterwards.

## 27 Dec 2026 — statuses reduced to three, and location attendance
- Final statuses: «شغل» / «إجازة» / «راحة», plus «لسه» for unmarked. متأخر and غايب were removed from buttons, filters, overview tiles, badges and card. Legacy `absent`/`late` values render as «لسه» and are never counted as leave.
- Work-days counter counts «شغل» marks only and starts 1 Jan 2027 (reads 0 before that, with «العد بيبدأ 1 يناير 2027» on the owner card).
- Location attendance: `GEO_LAT = 30.1217`, `GEO_LNG = 31.4005`, `GEO_RADIUS = 300` (Le Passage Cairo Hotel, Airport Road). Employee view only, one `getCurrentPosition` on open, permission answer remembered in `localStorage` (`geo_att_perm_v1`), chosen name remembered in `geo_att_who_v1`. Records «شغل» only when today is unmarked; never overwrites إجازة/راحة. `emp.attSrc[date] = 'geo'` marks location-recorded days, which the manager sees as «من الموقع» vs «بالإيد».
- 27 Dec, later: radius set to 100 m (was 300). Tag under the status badge now shows «من الموقع» / «بالإيد» for every marked day, including days set before this change (no `attSrc` = «بالإيد»). A manager's manual tap writes `attSrc[date] = 'manual'`, so overriding a location day relabels it.
- Staff cannot save `employees` (app_patch returns `forbidden` for a staff session), so location check-ins go through `public.app_att_geo(p_team, p_code, p_emp, p_date)` in `geo_attendance.sql`: any valid team code may call it, it only accepts today's date in Africa/Cairo, only writes when the day is unmarked and not leave/off, and only ever writes `present` + `attSrc = 'geo'`. Without it the location check looked like it worked but nothing persisted.

## 27 Dec 2026 — per-person staff codes
- `public.emp_codes(team_id, emp_id, code_hash, disabled)` holds one bcrypt code per employee. `_emp_for()` resolves a code to an employee; `_role_for()` now returns `manager` / `staff` (only while `meta.staffCodeOn` is not false) / `emp`.
- `app_get()` filters for role `emp`: one employee record, his own leaves, plus `team_schedule` (id/name/role/dept/schedule for the whole team so the roster still renders). Managers also get `emp_codes`.
- `app_patch()` for role `emp` forces `empId` and `status = pending` on any leave it writes, and still refuses `employees`/`meta` patches.
- `app_att_geo()` for role `emp` refuses any `p_emp` other than his own.
- Manager RPCs: `app_emp_code(team, manager_code, emp, new_code, disabled)` (null/null = delete) and `app_shared_code(team, manager_code, on)`.
- Client: `sessionEmp` from `app_get.emp_id`; employees tab hidden for personal codes; leave form and location box use the session employee with no picker; manager gets «كود الموظف» on each card and a «الكود المشترك» switch in the employees tab.

## 28 Dec 2026 — حماية الأكواد: قفل للجهاز + سقف للفريق، و6 أرقام للأكواد الشخصية
- **اللي كان:** مفيش أي rate limit ولا قفل. `_role_for`/`_emp_for` كانوا بيعملوا bcrypt compare وخلاص، و`app_emp_code` كان بيقبل 4 أرقام.
- **`auth_security.sql`** (يتطبق بعد schema/photos/emp_codes/geo_attendance) فيه كل حماية الأكواد:
  - `auth_device_throttle(team_id, device_id, fails, window_start, locked_until)`: 10 محاولات غلط في 10 دقايق = قفل 60 ثانية للجهاز ده بس.
  - `auth_throttle(team_id, fails, window_start, locked_until)`: سقف أمان للفريق كله — 50 محاولة غلط في 10 دقايق = وقفة دقيقتين للجميع.
  - أي كود صح بيصفّر عداد الجهاز بس؛ عدّاد الفريق بيصفّر بانتهاء النافذة (عشان صاحب كود سليم ميمسحش آثار محاولات غيره).
  - كل دوال الكود (`app_get`, `app_patch`, `app_emp_code`, `app_shared_code`, `app_att_geo`, `app_photos`, `app_photo_set`, و`_role_for`) بقت بتاخد `p_device` اختياري — الصفحة القديمة من غير جهاز لسه شغالة، بس من غير قفل للجهاز.
  - وقت القفل النداءات بترجع `error: 'locked'`، و`_locked(team, device)` بتقول القفل شغال ولا لأ.
- **الواجهة:** `deviceId()` بتعمل هوية في localStorage (`dev_id_v1`) و`apiRpc` بيبعتها مع أي نداء فيه `p_code`. رسالة `LOCK_MSG` (محاولات غلط كتير — استنى دقيقة وجرّب تاني) في الدخول والـ patch وحضور الموقع، والبول كل 10 ثواني بيوقف ويرجّع شاشة الدخول لو الكود بقى غلط.
- **أكواد الموظفين:** 6 أرقام على الأقل وأرقام بس (`code_short`, `code_digits`)، و`code_len` بيتسجل؛ الأكواد القديمة (4-5 أرقام) لسه شغالة وكارت المدير بيعلمها بالبرتقالي (قصير، يفضل تغييره لـ 6 أرقام).
- **التحقق (فريق تجريبي اتمسح):** جهاز A بيقفل بعد 10 غلط وكوده الصح بيترفض وقت القفل؛ جهاز B بيدخل عادي في نفس الدقيقة؛ جهاز C داخل من قبل بيكمل قراءة وكتابة؛ السقف بيشتغل عند 50 غلط وجهاز جديد بكود صح بيترفض وبعدين بيدخل لما القفل يخلص؛ وصفحة التطبيق نفسها بتولّد هوية جهاز وبتتبعت للـ RPC.
- **لسه مفتوح:** كود الفريق وكود المدير الحد الأدنى بتاعهم لسه 4 أرقام (اتظبطوا 26 ديسمبر)؛ تغييرهم يحتاج ميمو يدخل أكواد جديدة ويوزع كود الفريق تاني.

## 28 Dec 2026 — «جوه الفندق دلوقتي» + سجل الدخول
- **`presence.sql`**: جدول `presence(team_id, emp_id, inside, at)` — صف واحد لكل موظف بيتكتب فوقه كل نبضة، مفيش إحداثيات ولا مسار. RPC `app_presence(team, code, emp, inside, device)` بيتسجل من التطبيق المفتوح كل 3 دقايق، وبيتمسح أي صف أقدم من ساعتين. `app_get` للمدير بيرجّع `presence: [{id, inside, age}]` (عمر النبضة بالثواني)، والموظف مبيشوفش نبضات غيره.
- **الواجهة**: كارت في «نظرة عامة» (للمدير بس): «سجّلوا حضور النهارده X من Y» + «جوه الفندق دلوقتي X من Y» والضغط عليه بيفتح أسماء اللي جوه ووقت آخر نبضة لكل واحد. اللي آخر نبضة بتاعته أقدم من 5 دقايق بيخرج من العدد. النبضة بتقف لما التبويب يتخفي وبتشتغل تاني لما يرجع.
- **`logins.sql`**: جدول `app_logins(team_id, emp_id, device_id, at)` — سجل دخول للمدير بس. `app_login_log` بيتنادى لما حد يدخل بكود ويختار اسمه (كود شخصي = اسمه معروف، كود الفريق = بعد اختيار الاسم)، ونفس الاسم من نفس الجهاز خلال 10 دقايق مش بيتكرر. الصفوف بتتمسح بعد 30 يوم. `app_get` للمدير بيرجّع `logins: {today, week}` مجمّعة لكل موظف (عدد الدخولات، أول وآخر مرة، الأجهزة).
- **كارت «الدخول»** في «نظرة عامة»: «دخلوا النهارده X من Y» و«دخلوا الأسبوع ده X من Y» (الأسبوع من الأحد)، والضغط بيفتح قايمة بالأسماء وعدد المرات وآخر دخول وعدد الأجهزة، وفوقهم تنبيهات: أجهزة أكتر من عدد الفريق، جهاز واحد بأكتر من اسم، اسم واحد من أكتر من جهاز. للمتابعة بس — مفيش أي حجب.
- **التحقق (فريق تجريبي اتمسح):** كارت الحضور والكارت الجديد على 400 px، النبضة بتحوّل العدد من 0 لـ 1 لما الموبايل يدخل النطاق، والعدد بيرجع 0 لما النبضة تبقالها 6 دقايق، ودخول الموظف من الصفحة بيسجل صف بكود الجهاز الحقيقي، وتكرار نفس الاسم من نفس الجهاز مش بيتسجل تاني. فريق `room-service` ما اتلمسش.

## 28 Dec 2026 — «النهارده» بتوقيت القاهرة + اليوم بيتقلب لوحده
- **المشكلة:** شاشة الحضور كانت بتفضل على يوم أمس. السبب إن تاريخ اليوم كان بيتحسب مرة واحدة وقت فتح الصفحة (`todayDateLabel` و`attTodayLabel` كانوا بيتكتبوا في بلوك «Init date defaults» وخلاص)، ومفيش إعادة رسم لما التطبيق يرجع من الخلفية أو لما اليوم يتقلب — البول بيتوقف والتبويب مخفي، ولما يرجع كان بيعمل checkFreshBuild بس. وكمان `isoDate()` كانت بتاخد تاريخ الموبايل مش القاهرة، وافتراضي نموذج الإجازة كان `toISOString()` (UTC).
- **الإصلاح:** `cairoToday()` بتستخدم `Intl.DateTimeFormat` بـ `timeZone: 'Africa/Cairo'`، و`isoDate()` بقت عليها، و`todayIdx()` بتتحسب من تاريخ القاهرة، و`cairoYear()` بدل سنة الموبايل في حسابات الإجازات وأيام الشغل، و`refreshDateLabels()` بتكتب اللابلين بتوقيت القاهرة، و`maybeDayRollover()` بتتنادى من البول كل 10 ثواني ومن `visibilitychange` و`focus`: لو يوم القاهرة اتغير بتعيد الرسم وتجيب البيانات من السيرفر.
- **التحقق:** بساعة موبايل متقدمة على توقيت لوس أنجلوس والساعة متظبطة على ١:٣٠ ص بتوقيت القاهرة → الشاشة قالت 2026-12-28 و«الاثنين، ٢٨ ديسمبر ٢٠٢٦». وبساعة متظبطة على ٢٣:٥٩:٥٠ يوم ٢٨ بدون إعادة تحميل → الشاشة قلبت لوحدها على «الثلاثاء، ٢٩ ديسمبر ٢٠٢٦» و`todayIdx=3`. البيلد 20261228-1424.

## 28 Dec 2026 — «شغل النهارده» بقى رقم واحد في كل حتة
- **المشكلة:** كارت «شغل النهارده» كان بيعرض 13 و100%، والكارت اللي تحته «سجّلوا حضور النهارده 1 من 13». السبب إن `displayStatus()` كانت بتقع على الحالة القديمة `emp.status` لما مفيش علامة لليوم، وكانت بتقبلها حتى لو `statusDate` فاضي (يعني مش عارفين تاريخها). كل الموظفين عندهم `status: 'present'` قديمة من غير تاريخ، فكلهم اتحسبوا «شغل».
- **الإصلاح:** `displayStatus()` بقت تقبل الحالة القديمة بس لو `statusDate` هو تاريخ النهارده بالظبط، وضفنا `presentTodayCount()` كمصدر واحد بيقرا منه كارت الـ KPI وكارت الحضور، فمستحيل يختلفوا. ونضّفنا البيانات الحقيقية: 12 موظف كان عندهم `status: 'present'` من غير تاريخ اتحولوا لـ `'none'` (m2 عنده علامة حقيقية النهارده فاتساب).
- **التحقق:** فريق تجريبي بنفس شكل البيانات (13 موظف بحالة قديمة + واحد مسجل شغل) → KPI 1، 8%، والكارت «1 من 13»، وإجازات 0، راحة 0، وكل الأرقام متسقة على 400 px.

## 28 Dec 2026 — تعديل الحضور في أي يوم فات
- **شريط يوم** في شاشة الحضور: «‹ اليوم اللي قبله» و«اليوم اللي بعده ›» واسم اليوم والتاريخ، مع `<input type=date>` للقفز لأي يوم، وزر «النهارده» للرجوع. «اليوم اللي بعده» بيتقفل عند النهارده (مفيش تعديل لأيام جاية).
- **المتغير `attDate`** هو اليوم اللي الجدول بيعرضه: `statusOn(emp, dateStr)` للقراءة و`setAttOn(emp, status, dateStr)` للكتابة. `setAtt` بقت غلاف على `setAttOn(..., isoDate())` فكل النداءات القديمة زي ما هي.
- **العلامات على اليوم المختار**: زر الحالة بيكتب على `attDate` وبيحط `attSrc[attDate] = 'manual'`، و«تحضير الكل» بيشتغل على نفس اليوم. لو اليوم مش النهارده، رسالة تأكيد بتذكر التاريخ، ومفيش لمس لـ `checkIn` (ده بتاع النهارده).
- **تحذير واضح**: لما اليوم مش النهارده، شريط برتقالي «بتعدّل يوم ... — أي علامة بتتحفظ على اليوم ده، مش النهارده»، ولابل اليوم فوق بيوري نفس التاريخ.
- **قواعد ثابتة**: مفيش خصم ولا عد أيام شغل قبل 1 يناير 2027 (نفس `leavesCounted`/`workCountStarted`)، وحضور الموقع (`app_att_geo`) لسه بيقبل تاريخ النهارده بس وبيرفض يكتب فوق يوم فيه إجازة أو راحة، فنبضة الموقع مستحيل تلمس يوم فات.
- **لو اليوم اتقلب** والتطبيق مفتوح، `attDate` بتفضل متابعة النهارده بدل ما تقف على اليوم القديم.
- **التحقق:** فريق تجريبي على 400 px: رجوع يوم، تعليم شخص «شغل» → اتحفظ على 2026-12-27 مع «بالإيد»، وبعد إعادة تحميل اليوم الفات لسه «شغل» والنهارده «لسه»، وإجازة اليوم الفات متلمستش، وزر «النهارده» رجّع التاريخ. البيلد 20261228-1432.

## 28 Dec 2026 — قوايم «جوه النطاق» و«الدخول» بأسماء وحالة
- قايمة «جوه الفندق دلوقتي» مبقتش تبقى فاضية: بتعرض كل اللي فتحوا التطبيق النهارده + أي حد عنده نبضة، وكل اسم جنبه حالته بكلمة واحدة: «جوه» (نبضة من أقل من 5 دقايق وهو في النطاق)، «بره النطاق» (نبضة حديثة من بره)، «مجهول» (مفيش نبضة حديثة). الترتيب: جوه الأول، وبعده بره، وبعده مجهول.
- قايمة «الدخول» (النهارده/الأسبوع) بقت بنفس الشكل: الاسم + حالته + عدد المرات وآخر دخول وعدد الأجهزة.
- لو مفيش أي حد ولا أي دخول، بتظهر جملة واحدة بتشرح: السجل بيبدأ من البيلد ده، وأول ما حد يفتح التطبيق ويختار اسمه هيظهر.
- لسه للمدير بس، والتنيبهات (أجهزة أكتر من الفريق، جهاز بأكتر من اسم، اسم بأكتر من جهاز) زي ما هي.
- **التحقق:** فريق تجريبي على 400 px: 3 موظفين، واحد بره بنبضة حديثة واتنين مجهولين → القايمة عرضت التلاتة بالحالات والعدد «0 من 3»، وقايمة الدخول عرضت التلاتة بالوقت والأجهزة، ونسخة بدون أي دخول عرضت جملة الشرح. البيلد 20261228-1436.

## 28 Dec 2026 — البيت الجديد /new/ (والكاش مبقاش يعلّق الموبايل)
- **المشكلة:** GitHub Pages بيبعث HTML بـ `cache-control: max-age=600` ومفيش طريقة نغير الهيدر، فمتصفح الموبايل (أو المتصفح الداخلي) ممكن يفضل ماسك نسخة قديمة، وساعتها فحص النسخة جوه الصفحة مش بيشتغل أصلاً لأنه هو نفسه في المستند القديم.
- **الحل:** `/new/` فيه لودر صغير ثابت بيقرا `new/current.txt` بطلب `?t=<epoch>` (مش هيتلاقى في الكاش) وبعدين يحوّل على `new/app-<BUILD_ID>.html` — ملف جديد كل بيلد، فمستحيل يتقدم من الكاش. `build.py` بيكتب اللودر و`current.txt` و`version.txt` وملف البيلد، وبيعقّد آخر 5 ملفات بس.
- **المسارات القديمة:** `/app/` والجذر بقوا تحويلات على `/new/`. الرابط الرسمي بقى https://daftaralfariq.github.io/daftar-alfariq/new/
- **اتأكد:** `/new/` بيرجع 200 وبيوصل لبيلد 20261228-1442، و`current.txt` = 20261228-1442، و`/new/app-20261228-1442.html` فيه نفس البيلد، و`/app/` والجذر بيرجّعوا 200 وبتحوّل.

## 28 Dec 2026 — جلسات المدير في السجل، والقوايم بقت جدول للفريق كله

- **سجل الدخول بقى فيه المدير:** أي دخول بكود المدير بيتسجل باسم «المدير (انت)» مع شارة «مدير»، وعدد المرات والأجهزة. المدير مش عضو فريق، فصفّه مش داخل في عدّاد الحضور ولا في إشارات «جهاز واحد بأكتر من اسم» أو «أجهزة أكتر من الفريق».
- **قايمة «جوه الفندق دلوقتي» بقت الفريق كله:** كل الموظفين بيظهروا دايمًا، مرتّبين جوه النطاق ← بره النطاق ← مجهول. اللي معندوش نبضة حديثة بيظهر «مجهول» ومعاه «مفيش نبضة حديثة». لو محدش بعت نبضة النهارده، شريط أصفر بيشرح ده فوق القايمة.
- **قايمة الدخول بقت جدول:** صف عناوين («الموظف» / «الحالة · الدخول») فوق «النهارده» و«الأسبوع ده»، وصف شرح جوّه الجدول بدل جملة لوحدها لما مفيش داتا.
- **اتأكد:** فريق تجريبي 3 موظفين على 400 px: الحضور عرض التلاتة «مجهول» مع الشريط الأصفر، والسجل عرض «المدير (انت) / مدير / 6 مرة · 6 جهاز» من غير أي إشارة أجهزة غلط. البيلد **20261228-165817**، لايف على `/new/` (`current.txt` = 20261228-165817 وملف الأبلكيشن فيه نفس الـ BUILD_ID).

## 28 Dec 2026 — «مين انت؟» أول فتحة بكود الفريق (وسجل الدخول بقى مضمون)

- **المشكلة:** اللي بيدخل بكود الفريق ومش بيفتح اسمه من القايمة مكانش بيتسجل في سجل الدخول خالص، ومكانش بيبان في «جوه الفندق». السجل كان بيكتب سطر بس لما الاسم يكون متحفظ من قبل أو يكون معاه كود شخصي.
- **الحل:** أول فتحة بكود الفريق من غير اسم محفوظ، التطبيق بيسأل «مين انت؟» بقايمة أسماء، دوسة واحدة، وبيحفظ الاسم ويسجل الدخول على طول. بعد كده كل فتحة بتتسجل لوحدها من غير ما حد يلمس حاجة.
- **اتأكد:** بروفايل جديد + كود فريق تجريبي (من غير كود شخصي) → المودال ظهر بالأسماء التلاتة، وبعد اختيار اسم اتكتب سطر في `app_logins`؛ مسحت السطر وفتحت نفس البروفايل تاني من غير أي لمسة → سطر جديد اتكتب لوحده. البيلد **20261228-173533**، لايف على `/new/`، والصفحة اللايف بتفتح وبتقول «نسخة 20261228-173533».
- **ملاحظة:** نفس الاسم من نفس الموبايل خلال 10 دقايق بيتحسب مرة واحدة (ده مش خطأ).

## 28 Dec 2026 — حارس النسخة: أي صفحة قديمة تنبّه و تحوّل لوحدها

- **اللينكات القديمة** (`/daftar-alfariq/` و `/daftar-alfariq/app/`) بترجّع صفحة صغيرة بتحوّل على `/new/` فورًا، وفيها لينك عربي واضح لو التحويل ما اشتغلش. اتأكدت من برّه: التلات روابط (الجذر، `/app/`، `/new/`) بتوصل لبيلد **20261228-231750** في متصفح حقيقي.
- **الحالة الخطرة الباقية:** تاب قديم مفتوح من امبارح، أو ملف بيلد قديم في تاريخ المتصفح (بنحتفظ بآخر 5). دي كانت بتفضل شغالة عادي من غير ما حد يعرف إنها قديمة.
- **الحل:** التطبيق بقى بيسأل نفسه أول ما يفتح: بيقرا `current.txt` (من غير كاش) ويقارن بالبيلد اللي شغال. لو مختلف، شريط برتقالي فوق: «النسخة دي قديمة — مش هتسجل على النسخة الحالية. افتح النسخة الجديدة»، وبعد 6 ثواني بيحوّل لوحده على `/new/`.
- **اتأكد:** نسخة محلية من نفس البيلد + `current.txt` ببيلد تاني → الشريط ظهر وبعدها حوّل؛ و`current.txt` مطابق → مفيش شريط. سكرين شوت على 400 px.
- **ملاحظة:** البيلدات اللي قبل النهارده (173533 وأقدم) مش فيها الحارس، فموبايل واقف عليها بياخد الحماية أول ما يفتح `/new/` أو اللينك القديم. من 231750 وطالع كل بيلد بيحمي نفسه.

## 29 Dec — شكل أبسط (build 20261229-123011)

- **نظرة عامة (مدير)**: الشيفت شارت اتشال، والبلاطات بقت صغيرة (أيقونة + عنوان 10px، رقم واحد، سطر رفيع) وكل الأرقام زي ما هي. عدادات الحضور والدخول في كارت واحد بدل اتنين، والأدوات (تقرير/نسخة/تنبيهات) سطر نص واحد. صندوق «محتاج مراجعتك» بيظهر بس لما يبقى فيه حاجة.
- **قايمة الموظفين**: بقت زرار واحد «الموظفين — N موظف» بيفتح نافذة فيها الكل وحالته، بدل ما الأسماء تفضل مفرودة على النظرة العامة.
- **شاشة الموظف**: كارت واحد بحالته النهارده (الاسم، الحالة، وقت الحضور، رصيد الإجازة)، وبعده ملاحظات المدير، وطلباته، وحضوره من الموقع. اتشال منها للموظف: شريط الأيام والتاريخ، الفلاتر، جدول الحضور، وعمود «تحديث الحالة». الجدول الأسبوعي زي ما هو.
- قواعد السيرفر ما اتغيرتش: الموظف لسه بيوصله سجله هو بس.
