import json, urllib.request
RW='https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok=open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
def q(sql):
    req=urllib.request.Request(RW,data=json.dumps({'query':sql}).encode(),headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: return json.load(urllib.request.urlopen(req,timeout=90))
    except Exception as e: return 'ERR '+str(e)
for t in ['app_notes','app_logins','presence','app_swaps','app_day_locks','auth_throttle','auth_device_throttle','emp_codes','team_codes','team_photos','app_backups','team_state']:
    q("delete from %s where team_id like 'zz-%%'" % t)
print('zz left:', q("select (select count(*) from team_state where team_id like 'zz-%%') st, (select count(*) from emp_codes where team_id like 'zz-%%') ec"))
print('real:', q("select jsonb_array_length(data->'employees') n, updated_at from team_state where team_id='room-service'"))
