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


tables = ['team_state', 'team_codes', 'emp_codes', 'presence', 'app_logins', 'app_notes',
          'app_day_locks', 'app_backups', 'auth_throttle', 'auth_device_throttle', 'app_swaps']
for t in tables:
    col = 'team_id'
    print(t, q("delete from public.%s where %s like 'zz-%%'" % (t, col)))
print('remaining teams', q("select team_id, jsonb_array_length(data->'employees') n from team_state order by 1"))
print('remaining swaps', q("select team_id, count(*) from app_swaps group by 1"))
print('real weeks', q("select e->>'id' id, e->'weeks'->'2026-12-27' wk from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service' and e->>'id' in ('m1','m2') order by 1"))
print('real leaves', q("select jsonb_array_length(data->'leaves') lv, jsonb_array_length(data->'employees') n from team_state where team_id='room-service'"))
