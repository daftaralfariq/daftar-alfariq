import json, urllib.request

tok = open('/workspace/daftar-alfariq/.sb_pat').read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only'

sql = """
with t as (select data from team_state where team_id='room-service'),
     e as (select v from t, jsonb_array_elements(t.data->'employees') v)
select e.v->>'id' id, e.v->>'name' name, (e.v->>'ord')::int ord,
       coalesce(c.code_plain,'-') code, coalesce(c.code_len,0) len,
       coalesce(c.disabled,false) dis, coalesce(e.v->>'codeTemp','') tmp
from e left join emp_codes c on c.team_id='room-service' and c.emp_id = e.v->>'id'
order by 3
"""
req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                             headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
rows = json.load(urllib.request.urlopen(req, timeout=40))
for r in rows:
    print(r['ord'], r['id'], r['name'], '|', r['code'], 'len', r['len'], 'disabled', r['dis'], 'temp' if r['tmp'] else '')
print('count', len(rows), 'codes', sum(1 for r in rows if r['code'] != '-'))
