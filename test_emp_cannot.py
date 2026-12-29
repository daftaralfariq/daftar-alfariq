import json, urllib.request

tok = open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'


def q(sql):
    req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'')().decode()[:300]


def show(label, sql):
    print(label, json.dumps(q(sql), ensure_ascii=False)[:600])


# 1) which functions can write to emp_codes at all?
show('WRITERS', """
select p.proname
from pg_proc p join pg_namespace n on n.oid = p.pronamespace
where n.nspname='public' and p.prosrc ~* '(insert|update|delete)[^;]*(emp_codes|team_codes)'
order by 1
""")

# 2) an employee session tries to change his own code on the LIVE team
show('EMP_SELF_CHANGE', """
with me as (select code_plain, emp_id from emp_codes where team_id='room-service' and emp_id='m1')
select public.app_emp_code('room-service', (select code_plain from me), 'm1', '1111', false, null) r
""")
show('EMP_CODE_STILL_SAME', """
select (public._emp_for('room-service',(select code_plain from emp_codes where team_id='room-service' and emp_id='m1')) = 'm1') still_works,
       (select count(*) from emp_codes where team_id='room-service' and code_plain='1111') leaked
""")

# 3) an employee tries the other code-related RPCs
show('EMP_SHARED_CODE', "select public.app_shared_code('room-service',(select code_plain from emp_codes where team_id='room-service' and emp_id='m1'), false, null) r")
show('EMP_MANAGER_CODE', "select public.app_manager_code_set('room-service',(select code_plain from emp_codes where team_id='room-service' and emp_id='m1'), '1234', null) r")
show('EMP_PATCH_META', "select public.app_patch('room-service',(select code_plain from emp_codes where team_id='room-service' and emp_id='m1'), '{\"meta\":{\"staffCodeOn\":false}}'::jsonb) r")
show('EMP_READ_CODES', "select public.app_emp_codes_read('room-service',(select code_plain from emp_codes where team_id='room-service' and emp_id='m1'), null) r")

# 4) after all of that, the live team is untouched
show('LIVE_UNTOUCHED', "select count(*) n, count(distinct code_plain) d, bool_and(code_len=4) all4 from emp_codes where team_id='room-service'")
show('MANAGER_CODE_ROW', "select created_at, length(manager_hash) mgr_len from team_codes where team_id='room-service'")
