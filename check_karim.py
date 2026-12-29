import json, urllib.request

tok = open('/workspace/daftar-alfariq/.sb_pat').read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only'


def q(sql):
    req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=40))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'')().decode()[:300]


def show(label, sql):
    print(label, json.dumps(q(sql), ensure_ascii=False)[:1500])


show('EMPLOYEES', """
select e->>'id' id, e->>'name' name, e->>'role' role, e->>'dept' dept,
       coalesce(c.code_plain,'-') code, coalesce(c.code_len,0) len
from team_state t
join jsonb_array_elements(t.data->'employees') e on true
left join emp_codes c on c.team_id=t.team_id and c.emp_id=e->>'id'
where t.team_id='room-service'
order by e->>'id'
""")
show('COUNT', "select jsonb_array_length(data->'employees') n from team_state where team_id='room-service'")
show('CODES_ROWS', "select emp_id, code_plain, code_len, disabled from emp_codes where team_id='room-service' order by emp_id")
show('KIROLLOS_ANYWHERE', "select count(*) n from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service' and e->>'name' ilike '%ki%'")
show('KARIM_ANYWHERE', "select count(*) n from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service' and e->>'name' ilike '%karim%'")
show('0756_TAKEN', "select count(*) n from emp_codes where team_id='room-service' and code_plain='0756'")
show('UPDATED_AT', "select updated_at from team_state where team_id='room-service'")
