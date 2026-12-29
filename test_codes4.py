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


T = "'zz-c4'"
show('SETUP', f"select public.app_setup({T},'5555','9999') r")
show('COPY_EMPS', f"update team_state set data = jsonb_set(data,'{{employees}}',(select data->'employees' from team_state where team_id='room-service')) where team_id={T} returning 1")
show('MGRCODE', f"select public._role_for({T},'9999',null) r")
show('SET_M1_4DIGIT', f"select public.app_emp_code({T},'9999','m1','1234',false,null) r")
show('SET_M2_SAME', f"select public.app_emp_code({T},'9999','m2','1234',false,null) r")
show('SET_M2_OTHER', f"select public.app_emp_code({T},'9999','m2','2468',false,null) r")
show('SET_M3_EQ_MGR', f"select public.app_emp_code({T},'9999','m3','9999',false,null) r")
show('SET_M3_EQ_STAFF', f"select public.app_emp_code({T},'9999','m3','5555',false,null) r")
show('SET_M3_SHORT', f"select public.app_emp_code({T},'9999','m3','123',false,null) r")
show('SET_M3_LETTERS', f"select public.app_emp_code({T},'9999','m3','12a4',false,null) r")
show('LOGIN_M1', f"select public._role_for({T},'1234',null) role, public._emp_for({T},'1234') emp")
show('GET_M1', f"select public.app_get({T},'1234',null,null)->>'emp_id' emp, jsonb_array_length(public.app_get({T},'1234',null,null)->'data'->'employees') n")
show('GET_M1_ASK_M2', f"select public.app_get({T},'1234',null,'m2')->>'emp_id' emp, jsonb_array_length(public.app_get({T},'1234',null,'m2')->'data'->'employees') n")
# lockout: 10 wrong attempts on one device
for i in range(10):
    q(f"select public._role_for({T},'0000','dev-c4')")
show('AFTER_10_WRONG', f"select public._role_for({T},'1234','dev-c4') r, public._locked({T},'dev-c4') locked")
show('OTHER_DEVICE_OK', f"select public._role_for({T},'1234','dev-other') r")
show('STILL_EMP_ON_OTHER_DEVICE', f"select public._role_for({T},'1234',null) r")
