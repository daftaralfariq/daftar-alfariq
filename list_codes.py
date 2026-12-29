import json, urllib.request

tok = open('/workspace/daftar-alfariq/.sb_pat').read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only'

sql = """
select e->>'name' name,
       coalesce(c.code_plain,'-') code,
       coalesce(c.code_len,0) len,
       coalesce(c.disabled,false) disabled
from team_state t
join jsonb_array_elements(t.data->'employees') e on true
left join emp_codes c on c.team_id = t.team_id and c.emp_id = e->>'id'
where t.team_id = 'room-service'
order by e->>'id'
"""
req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                             headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
rows = json.load(urllib.request.urlopen(req, timeout=40))
print(json.dumps(rows, ensure_ascii=False, indent=0))
