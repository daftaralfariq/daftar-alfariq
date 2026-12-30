"""Export + removal for employees leaving the live team.

Usage:
  python3 remove_leavers.py export            # read-only: write the December record to /workspace/exports/
  python3 remove_leavers.py verify            # read-only: current state of both men and the team
  python3 remove_leavers.py remove            # MUTATING: snapshot, then remove both + their code rows,
                                              # then turn the shared team code off (owner's order, 30 Dec)
  python3 remove_leavers.py remove --dry-run  # show exactly what would change, change nothing

Nothing here is run automatically: 'remove' only acts when called.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime

TEAM = 'room-service'
LEAVERS = [('m4', 'Kirollos Emad'), ('m6', 'Ehab Ahmed')]
EXPORT_DIR = '/workspace/exports'
RO = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only'
RW = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'


def q(sql, write=False):
    tok = open('/workspace/daftar-alfariq/.sb_pat' + ('_rw' if write else '')).read().strip()
    req = urllib.request.Request(RW if write else RO,
                                 data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok,
                                          'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=90))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'')().decode()[:400]


def ids():
    return ','.join("'%s'" % i for i, _ in LEAVERS)


def snapshot_rows():
    sql = """
    select e.v as emp
    from team_state t, jsonb_array_elements(t.data->'employees') e(v)
    where t.team_id='%s' and e.v->>'id' in (%s)
    order by e.v->>'ord'
    """ % (TEAM, ids())
    rows = q(sql)
    if isinstance(rows, str):
        raise SystemExit(rows)
    return [r['emp'] for r in rows]


def leaves_for():
    sql = "select jsonb_array_elements(data->'leaves') l from team_state where team_id='%s'" % TEAM
    rows = q(sql)
    out = []
    if isinstance(rows, str):
        return out
    for r in rows:
        l = r['l']
        if l.get('empId') in [i for i, _ in LEAVERS]:
            out.append(l)
    return out


def notes_for():
    sql = "select emp_id, body, created_at, read_at from app_notes where team_id='%s' and emp_id in (%s) order by created_at" % (TEAM, ids())
    rows = q(sql)
    return rows if isinstance(rows, list) else []


def codes_for():
    sql = "select emp_id, code_plain, code_len, disabled from emp_codes where team_id='%s' and emp_id in (%s)" % (TEAM, ids())
    rows = q(sql)
    return rows if isinstance(rows, list) else []


def working_codes():
    """Employees who can still get in with their own code (names only - never print a code)."""
    sql = """
    select e.v->>'name' as name, e.v->>'ord' as ord
    from team_state t,
         jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e(v)
    where t.team_id='%s'
      and exists (select 1 from emp_codes c
                  where c.team_id='%s' and c.emp_id = e.v->>'id'
                    and c.disabled = false and c.code_hash is not null)
    order by (e.v->>'ord')::int nulls last, e.v->>'name'
    """ % (TEAM, TEAM)
    rows = q(sql)
    return [r['name'] for r in rows] if isinstance(rows, list) else []


def employees_without_code():
    with_code = set(working_codes())
    rows = q("select e.v->>'name' as name from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e(v) where t.team_id='%s' order by (e.v->>'ord')::int nulls last" % TEAM)
    names = [r['name'] for r in rows] if isinstance(rows, list) else []
    return [n for n in names if n not in with_code]


def staff_code_on():
    rows = q("select public._staff_on('%s') as staff_on" % TEAM)
    return rows[0]['staff_on'] if isinstance(rows, list) and rows else None


def team_count():
    rows = q("select jsonb_array_length(data->'employees') n from team_state where team_id='%s'" % TEAM)
    return rows[0]['n'] if isinstance(rows, list) and rows else None


def do_export(tag=''):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    emps = snapshot_rows()
    payload = {
        'exported_at': datetime.now().isoformat(),
        'team': TEAM,
        'purpose': 'record kept before removing the two employees on 1 Jan',
        'employees': emps,
        'leaves': leaves_for(),
        'notes': notes_for(),
        'codes': [{'emp_id': c['emp_id'], 'code_len': c['code_len'], 'disabled': c['disabled']} for c in codes_for()],
    }
    path = os.path.join(EXPORT_DIR, 'leavers-dec-record-%s%s.json' % (tag, stamp))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    # readable summary too
    lines = ['Employee,id,date,status,source']
    for e in emps:
        att = e.get('att') or {}
        src = e.get('attSrc') or {}
        for d in sorted(att):
            if d.startswith('2026-12'):
                lines.append('%s,%s,%s,%s,%s' % (e.get('name'), e.get('id'), d, att[d], src.get(d, '')))
    csv_path = path.replace('.json', '.csv')
    with open(csv_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    return path, csv_path


def do_verify():
    print('team size:', team_count())
    for emp_id, name in LEAVERS:
        present = q("select count(*) n from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='%s' and e->>'id'='%s'" % (TEAM, emp_id))
        code = q("select coalesce(code_plain,'-') c, coalesce(code_len,0) l from emp_codes where team_id='%s' and emp_id='%s'" % (TEAM, emp_id))
        print(emp_id, name, 'in team:', present[0]['n'] if isinstance(present, list) else present,
              'code row:', code)
    print('codes total:', q("select count(*) n from emp_codes where team_id='%s'" % TEAM))
    print('shared team code on:', staff_code_on())
    print('working personal codes (%d):' % len(working_codes()))
    for n in working_codes():
        print('   -', n)
    no_code = employees_without_code()
    print('no working personal code:', no_code if no_code else 'none')


def do_remove(dry):
    print('--- step 1: export')
    path, csv_path = do_export(tag='final-')
    print('export:', path)
    print('csv   :', csv_path)

    print('--- step 2: snapshot')
    if dry:
        print('(dry run) would call app_backup_snapshot')
    else:
        print(q("select public.app_backup_snapshot('%s') id" % TEAM, write=True))

    print('--- step 3: remove employees')
    sql = ("update team_state set data = jsonb_set(data,'{employees}',"
           " public._drop_ids(data->'employees', '%s'::jsonb), true), updated_at = now() "
           "where team_id='%s' returning jsonb_array_length(data->'employees') n"
           % (json.dumps([i for i, _ in LEAVERS]), TEAM))
    if dry:
        print('(dry run) would drop:', [i for i, _ in LEAVERS])
    else:
        print(q(sql, write=True))

    print('--- step 4: delete their code rows')
    sql2 = "delete from emp_codes where team_id='%s' and emp_id in (%s) returning emp_id" % (TEAM, ids())
    if dry:
        print('(dry run) would delete code rows for', [i for i, _ in LEAVERS])
    else:
        print(q(sql2, write=True))

    print('--- step 5: turn the shared team code off')
    sql3 = ("update team_state set data = jsonb_set(coalesce(data,'{}'::jsonb),'{meta}',"
            " coalesce(data->'meta','{}'::jsonb) || jsonb_build_object('staffCodeOn', false), true),"
            " updated_at = now() where team_id='%s' returning public._staff_on('%s') as staff_on" % (TEAM, TEAM))
    if dry:
        print('(dry run) would set meta.staffCodeOn = false')
    else:
        print(q(sql3, write=True))

    print('--- step 6: verify')
    do_verify()


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'verify'
    if cmd == 'export':
        print(do_export())
    elif cmd == 'verify':
        do_verify()
    elif cmd == 'remove':
        do_remove('--dry-run' in sys.argv)
    else:
        raise SystemExit('unknown command ' + cmd)
