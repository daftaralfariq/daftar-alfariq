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
    print(label, json.dumps(q(sql), ensure_ascii=False)[:500])


show('BEFORE', "select count(*) n from emp_codes where team_id='room-service'")
show('DELETE_M7', "delete from emp_codes where team_id='room-service' and emp_id='m7' returning emp_id")
show('AFTER', "select count(*) n, count(distinct code_plain) d from emp_codes where team_id='room-service'")
show('M7_HAS_CODE', "select exists(select 1 from emp_codes where team_id='room-service' and emp_id='m7') has")
show('TEAM_CODES_UNTOUCHED', "select team_id, created_at, length(manager_hash) mgr_len, length(staff_hash) staff_len from team_codes where team_id='room-service'")
show('NO_CLASH_WITH_TEAM_CODES', (
    "select count(*) clashes from emp_codes c join team_codes t on t.team_id=c.team_id "
    "where c.team_id='room-service' and (extensions.crypt(c.code_plain, t.manager_hash)=t.manager_hash "
    "or extensions.crypt(c.code_plain, t.staff_hash)=t.staff_hash)"))
show('EACH_RESOLVES', "select count(*) wrong from emp_codes where team_id='room-service' and public._emp_for('room-service', code_plain) <> emp_id")
show('EMPLOYEES', "select e->>'id' id, e->>'name' name, coalesce((select code_len::text from emp_codes c where c.team_id='room-service' and c.emp_id=e->>'id'),'-') code_len from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service' order by 1")
