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


show('EXISTING_CODES', "select emp_id, code_len, disabled from emp_codes where team_id='room-service' order by emp_id")
show('EMPLOYEES', "select e->>'id' id, e->>'name' name from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service' order by 1")
# collision check of each candidate code against the team codes (no code is revealed)
codes = ['0220', '0222', '0221', '0815', '0203', '0455', '0855', '0852', '0756', '1159', '1241', '0764', '0860']
rows = ", ".join("('%s')" % c for c in codes)
sql = ("with cand(code) as (values %s) "
       "select c.code, "
       "(select extensions.crypt(c.code, tc.manager_hash) = tc.manager_hash from team_codes tc where tc.team_id='room-service') mgr_match, "
       "(select extensions.crypt(c.code, tc.staff_hash) = tc.staff_hash from team_codes tc where tc.team_id='room-service') staff_match "
       "from cand c order by c.code") % rows
show('TEAM_CODE_CLASH', sql)
