"""Midnight 1 Jan run: the owner's reset, in his order.

Usage:
  python3 midnight.py preview     # read-only: what is there now, what the run touches, what it leaves
  python3 midnight.py rehearse    # runs the whole sequence on a throwaway copy, verifies, then deletes the copy
  python3 midnight.py run         # MUTATING on the live team. Only after main relays the owner's go.

Order: export -> snapshot -> remove Kirollos + Ehab -> delete their code rows ->
shared team code off -> reset December data -> verify.
"""
import json
import os
import sys
from datetime import datetime

import remove_leavers as rl

TEAM = 'room-service'
LEAVERS = rl.LEAVERS
EXPORT_DIR = '/workspace/exports'

CLEAR_TABLES = ['app_notes', 'app_logins', 'presence', 'app_swaps', 'app_day_locks',
                'auth_throttle', 'auth_device_throttle']


def reset_state_sql(team, keep_leaves=None):
    """Zeroes every employee's December data and every leave, keeps the roster and the profile fields.
    keep_leaves: leave ids to spare (the owner may decide to keep an already-approved one)."""
    keep = list(keep_leaves or [])
    if keep:
        leaves = ("coalesce((select jsonb_agg(l) from jsonb_array_elements(coalesce(data->'leaves','[]'::jsonb)) l "
                  "where l->>'id' in (" + ','.join("'" + i + "'" for i in keep) + ")), '[]'::jsonb)")
    else:
        leaves = "'[]'::jsonb"
    return """
update team_state set data = jsonb_set(
    jsonb_set(coalesce(data,'{}'::jsonb), '{leaves}', """ + leaves + """, true),
    '{employees}',
    coalesce((
      select jsonb_agg(
               (e.v - 'att' - 'attSrc' - 'attAt')
               || jsonb_build_object(
                    'att',       '{}'::jsonb,
                    'attSrc',    '{}'::jsonb,
                    'attAt',     '{}'::jsonb,
                    'carry',     0,
                    'ent',       21,
                    'status',    'none',
                    'statusDate','',
                    'checkIn',   '—')
               order by (e.v->>'ord')::int nulls last)
      from jsonb_array_elements(coalesce(data->'employees','[]'::jsonb)) e(v)
    ), '[]'::jsonb),
    true),
  updated_at = now()
where team_id = '%s'
returning jsonb_array_length(data->'employees') n
""" % team


def fingerprint(team):
    rows = rl.q("""
    select (select md5(coalesce(data::text,'')) from team_state where team_id='%s') state_md5,
           (select jsonb_array_length(coalesce(data->'employees','[]'::jsonb)) from team_state where team_id='%s') emps,
           (select coalesce(jsonb_array_length(data->'leaves'),0) from team_state where team_id='%s') leaves,
           (select count(*) from emp_codes where team_id='%s') codes,
           (select count(*) from app_logins where team_id='%s') logins,
           (select count(*) from presence where team_id='%s') presence,
           (select count(*) from app_swaps where team_id='%s') swaps,
           (select public._staff_on('%s')) staff_on
    """ % ((team,) * 8))
    return rows[0] if isinstance(rows, list) and rows else rows


def dump_extra(team):
    """Things the in-app snapshot does not cover (it stores state + notes + locks only)."""
    out = {}
    for name, sql in [
        ('swaps', "select to_jsonb(s) v from app_swaps s where team_id='%s'"),
        ('logins', "select to_jsonb(l) v from app_logins l where team_id='%s'"),
        ('presence', "select to_jsonb(p) v from presence p where team_id='%s'"),
    ]:
        rows = rl.q(sql % team)
        out[name] = [r['v'] for r in rows] if isinstance(rows, list) else rows
    return out


def do_export_full(tag):
    """The leavers' record (as briefed) plus a copy of the tables the reset clears."""
    os.makedirs(EXPORT_DIR, exist_ok=True)
    path, csv_path = rl.do_export(tag=tag)
    with open(path, encoding='utf-8') as f:
        payload = json.load(f)
    payload['pre_reset_tables'] = dump_extra(TEAM)
    payload['pre_reset_fingerprint'] = fingerprint(TEAM)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    return path, csv_path


def clear_tables(team, dry=False):
    out = {}
    for t in CLEAR_TABLES:
        sql = "delete from %s where team_id='%s'" % (t, team)
        if dry:
            out[t] = 'dry'
        else:
            out[t] = rl.q(sql, write=True)
    return out


def verify(team, label=''):
    print('--- verify', label)
    print('team size      :', rl.q("select jsonb_array_length(data->'employees') n from team_state where team_id='%s'" % team))
    print('leaves         :', rl.q("select jsonb_array_length(coalesce(data->'leaves','[]'::jsonb)) n from team_state where team_id='%s'" % team))
    print('attendance     :', rl.q("select count(*) marks from team_state t, jsonb_array_elements(t.data->'employees') e(v), jsonb_object_keys(coalesce(e.v->'att','{}')) k where t.team_id='%s'" % team))
    print('statuses       :', rl.q("select e.v->>'status' st, count(*) n from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='%s' group by 1" % team))
    print('balances       :', rl.q("select e.v->'ent' ent, e.v->'carry' carry, count(*) n from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='%s' group by 1,2" % team))
    print('roster kept    :', rl.q("select count(*) emps_with_weeks from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='%s' and e.v ? 'weeks'" % team))
    print('table counts   :', {t: rl.q("select count(*) n from %s where team_id='%s'" % (t, team)) for t in CLEAR_TABLES})
    print('shared code on :', rl.staff_code_on() if team == TEAM else rl.q("select public._staff_on('%s') as staff_on" % team))
    print('codes rows     :', rl.q("select count(*) n from emp_codes where team_id='%s'" % team))
    names = rl.working_codes() if team == TEAM else None
    if names is None:
        rows = rl.q("""select e.v->>'name' name from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e(v)
                       where t.team_id='%s' and exists (select 1 from emp_codes c where c.team_id='%s' and c.emp_id=e.v->>'id' and c.disabled=false)
                       order by (e.v->>'ord')::int nulls last""" % (team, team))
        names = [r['name'] for r in rows] if isinstance(rows, list) else rows
    print('working personal codes (%s):' % (len(names) if isinstance(names, list) else '?'), names)


def do_preview():
    print('=== now')
    verify(TEAM)
    print('\n=== the run would, in this order')
    print('1. export: Kirollos + Ehab December record, plus a copy of swaps/logins/presence to the same file')
    print('2. snapshot: app_backup_snapshot(%s)' % TEAM)
    print('3. remove', [n for _, n in LEAVERS], 'from the employee list')
    print('4. delete their rows in emp_codes')
    print('5. set meta.staffCodeOn = false (shared team code off)')
    print('6. reset:')
    print('   - every employee: att = {}, attSrc = {}, status = none, statusDate empty, checkIn —')
    print('   - carry = 0 and ent = 21 for everyone (no carry-over, no deductions)')
    print('   - data.leaves = []')
    print('   - delete rows in:', ', '.join(CLEAR_TABLES))
    print('   kept as-is: the employee list (minus the two), names, ord, role, dept, phone, rate,')
    print('               weeks (الجدول), schedule, codeTemp, personal codes, manager code, photos, backups')


def do_rehearse():
    T = 'zz-midnight'
    print('=== real team before'); print(fingerprint(TEAM))
    print('--- build throwaway copy')
    print(rl.q("select public.app_setup('%s','5555','9999') r" % T, write=True))
    print(rl.q("insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='%s' on conflict (team_id) do update set data=excluded.data" % (T, TEAM), write=True))
    print(rl.q("insert into emp_codes(team_id,emp_id,code_hash,disabled,code_len,code_plain,updated_at) select '%s',emp_id,code_hash,disabled,code_len,code_plain,now() from emp_codes where team_id='%s' on conflict (team_id,emp_id) do update set code_hash=excluded.code_hash, code_plain=excluded.code_plain, disabled=excluded.disabled, code_len=excluded.code_len" % (T, TEAM), write=True))
    print('swaps', rl.q("insert into app_swaps(team_id,day,from_emp,to_emp,from_code,to_code,status,created_at,agreed_at,decided_at,decided_by) select '%s',day,from_emp,to_emp,from_code,to_code,status,created_at,agreed_at,decided_at,decided_by from app_swaps where team_id='%s'" % (T, TEAM), write=True))
    print('logins', rl.q("insert into app_logins(team_id,emp_id,device_id,at) select '%s',emp_id,device_id,at from app_logins where team_id='%s'" % (T, TEAM), write=True))
    print('presence', rl.q("insert into presence(team_id,emp_id,inside,at) select '%s',emp_id,inside,at from presence where team_id='%s'" % (T, TEAM), write=True))
    print('locks', rl.q("insert into app_day_locks(team_id,day,locked_at,locked_by,reopened_at,reopened_by) select '%s',day,locked_at,locked_by,reopened_at,reopened_by from app_day_locks where team_id='%s'" % (T, TEAM), write=True))
    print('notes', rl.q("insert into app_notes(team_id,emp_id,body,created_at,read_at) select '%s',emp_id,body,created_at,read_at from app_notes where team_id='%s'" % (T, TEAM), write=True))

    print('\n=== copy before'); verify(T, 'copy before')
    print('--- run the sequence on the copy')
    print(rl.q("select public.app_backup_snapshot('%s') id" % T, write=True))
    print(rl.q("update team_state set data = jsonb_set(data,'{employees}', public._drop_ids(data->'employees','%s'::jsonb), true), updated_at=now() where team_id='%s' returning jsonb_array_length(data->'employees') n" % (json.dumps([i for i, _ in LEAVERS]), T), write=True))
    print(rl.q("delete from emp_codes where team_id='%s' and emp_id in (%s) returning emp_id" % (T, ','.join("'%s'" % i for i, _ in LEAVERS)), write=True))
    print(rl.q("update team_state set data = jsonb_set(coalesce(data,'{}'::jsonb),'{meta}', coalesce(data->'meta','{}'::jsonb) || jsonb_build_object('staffCodeOn', false), true), updated_at=now() where team_id='%s'" % T, write=True))
    print(rl.q(reset_state_sql(T), write=True))
    print(clear_tables(T))
    print('\n=== copy after'); verify(T, 'copy after')

    print('\n--- purge the copy')
    for t in ['app_notes', 'app_logins', 'presence', 'app_swaps', 'app_day_locks', 'auth_throttle', 'auth_device_throttle', 'emp_codes', 'team_codes', 'team_photos', 'app_backups', 'team_state']:
        print(t, rl.q("delete from %s where team_id like 'zz-%%' returning team_id" % t, write=True))
    print('left:', rl.q("select (select count(*) from team_state where team_id like 'zz-%%') st, (select count(*) from emp_codes where team_id like 'zz-%%') ec, (select count(*) from app_backups where team_id like 'zz-%%') bk"))
    print('\n=== real team after'); print(fingerprint(TEAM))


def do_run(keep_leaves=None):
    if keep_leaves:
        print('keeping these leave requests:', keep_leaves)
    print('--- 1. export')
    path, csv_path = do_export_full('midnight-')
    print('export:', path); print('csv   :', csv_path)
    print('--- 2. snapshot')
    print(rl.q("select public.app_backup_snapshot('%s') id" % TEAM, write=True))
    print('--- 3. remove employees')
    print(rl.q("update team_state set data = jsonb_set(data,'{employees}', public._drop_ids(data->'employees','%s'::jsonb), true), updated_at=now() where team_id='%s' returning jsonb_array_length(data->'employees') n" % (json.dumps([i for i, _ in LEAVERS]), TEAM), write=True))
    print('--- 4. delete their code rows')
    print(rl.q("delete from emp_codes where team_id='%s' and emp_id in (%s) returning emp_id" % (TEAM, ','.join("'%s'" % i for i, _ in LEAVERS)), write=True))
    print('--- 5. shared team code off')
    print(rl.q("update team_state set data = jsonb_set(coalesce(data,'{}'::jsonb),'{meta}', coalesce(data->'meta','{}'::jsonb) || jsonb_build_object('staffCodeOn', false), true), updated_at=now() where team_id='%s' returning public._staff_on('%s') as staff_on" % (TEAM, TEAM), write=True))
    print('--- 6. reset December data')
    print(rl.q(reset_state_sql(TEAM, keep_leaves), write=True))
    print(clear_tables(TEAM))
    print('--- 7. verify')
    verify(TEAM)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    keep = []
    for i, a in enumerate(sys.argv):
        if a == '--keep-leaves' and i + 1 < len(sys.argv):
            keep = [x.strip() for x in sys.argv[i + 1].split(',') if x.strip()]
    {'preview': do_preview, 'rehearse': do_rehearse, 'run': lambda: do_run(keep)}[cmd]()
