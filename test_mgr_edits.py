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
    print(label, json.dumps(q(sql), ensure_ascii=False)[:700])


show('SETUP', "select public.app_setup('zz-p','5555','9999') r")
show('COPY', "insert into team_state(team_id,data,updated_at) select 'zz-p',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data")
show('COPY_CODES', "insert into emp_codes(team_id,emp_id,code_hash,disabled,code_len,code_plain,updated_at) select 'zz-p',emp_id,code_hash,disabled,code_len,code_plain,now() from emp_codes where team_id='room-service' on conflict (team_id,emp_id) do update set code_hash=excluded.code_hash, code_plain=excluded.code_plain")
show('BEFORE', "select count(*) n, count(distinct code_plain) d from emp_codes where team_id='zz-p'")
show('MGR_CHANGES_M3', "select public.app_emp_code('zz-p','9999','m3','9090',false,null) r")
show('M3_NEW', "select public._emp_for('zz-p','9090') who")
show('M3_OLD_GONE', "select (public._emp_for('zz-p',(select code_plain from emp_codes where team_id='room-service' and emp_id='m3')) is null) old_dead")
show('OTHERS_OK', """
select count(*) total, sum(case when public._emp_for('zz-p', c.code_plain) = c.emp_id then 1 else 0 end) resolves
from emp_codes c where c.team_id='zz-p'
""")
show('MGR_OK', "select public._role_for('zz-p','9999',null) r")
show('STAFF_OK', "select public._role_for('zz-p','5555',null) r")
show('EMP_OWN_ONLY', "select jsonb_array_length(public.app_get('zz-p','9090',null,null)->'data'->'employees') n, (public.app_get('zz-p','9090',null,null)->'data') ? 'emp_codes' has_codes")
