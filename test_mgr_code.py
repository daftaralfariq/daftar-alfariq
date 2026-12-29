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
    print(label, json.dumps(q(sql), ensure_ascii=False)[:400])


show('SETUP', "select public.app_setup('zz-mc','5555','9999') r")
show('COPY', "insert into team_state(team_id,data,updated_at) select 'zz-mc',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data returning 1")
show('COPY_EMP_CODES', "insert into emp_codes(team_id,emp_id,code_hash,disabled,code_len,code_plain,updated_at) select 'zz-mc',emp_id,code_hash,disabled,code_len,code_plain,now() from emp_codes where team_id='room-service' on conflict (team_id,emp_id) do update set code_hash=excluded.code_hash returning count(*)")
show('OLD_WORKS', "select public._role_for('zz-mc','9999',null) r")
show('EMPLOYEE_CANNOT', "select public.app_manager_code_set('zz-mc',(select code_plain from emp_codes where team_id='zz-mc' and emp_id='m1'),'7777',null) r")
show('SET_NEW', "select public.app_manager_code_set('zz-mc','9999','4242',null) r")
show('OLD_NOW', "select public._role_for('zz-mc','9999',null) r")
show('NEW_NOW', "select public._role_for('zz-mc','4242',null) r")
show('NEW_AGAIN', "select public.app_manager_code_set('zz-mc','4242','3131',null) r")
show('EQ_STAFF', "select public.app_manager_code_set('zz-mc','3131','5555',null) r")
show('EQ_EMPLOYEE', "select public.app_manager_code_set('zz-mc','3131',(select code_plain from emp_codes where team_id='zz-mc' and emp_id='m2'),null) r")
show('TOO_SHORT', "select public.app_manager_code_set('zz-mc','3131','123',null) r")
show('FINAL', "select public._role_for('zz-mc','3131',null) r, public._role_for('zz-mc','4242',null) old_r")
