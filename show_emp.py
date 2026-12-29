import json, urllib.request

tok = open('/workspace/daftar-alfariq/.sb_pat').read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only'

sql = """
select e
from team_state t, jsonb_array_elements(t.data->'employees') e
where t.team_id='room-service' and e->>'id' in ('m13')
"""
req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                             headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
rows = json.load(urllib.request.urlopen(req, timeout=40))
print(json.dumps(rows[0]['e'], ensure_ascii=False, indent=1)[:2500])
