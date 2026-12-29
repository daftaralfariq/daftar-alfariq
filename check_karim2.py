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
    print(label, json.dumps(q(sql), ensure_ascii=False)[:900])


show('KARIM_ARABIC', "select e->>'id' id, e->>'name' name from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service' and (e->>'name' ilike '%كريم%' or e->>'name' ilike '%karim%')")
show('IDS', "select string_agg(e->>'id', ',' order by e->>'id') ids from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service'")
show('STATE_WRITE_CAIRO', "select updated_at, updated_at at time zone 'Africa/Cairo' cairo from team_state where team_id='room-service'")
show('CODES_WRITES', "select emp_id, updated_at at time zone 'Africa/Cairo' cairo, code_plain from emp_codes where team_id='room-service' order by updated_at desc limit 3")
show('ANY_LOGS_TODAY', "select count(*) n, max(at) last_login from app_logins where team_id='room-service' and at > now() - interval '6 hours'")
show('DELETED_COLUMN', "select data ? 'employees_deleted' has_del from team_state where team_id='room-service'")
