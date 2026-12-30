import json, urllib.request
RW = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok = open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
def q(sql):
    req = urllib.request.Request(RW, data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=90))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'').decode()[:300]
for t in ['app_notes','app_logins','presence','app_swaps','app_day_locks','auth_throttle','auth_device_throttle','emp_codes','team_codes','team_photos','app_backups','team_state']:
    r = q("delete from %s where team_id like 'zz-%%' returning team_id" % t)
    print(t, r if isinstance(r, str) else len(r))
print('left:', q("select (select count(*) from team_state where team_id like 'zz-%%') st, (select count(*) from emp_codes where team_id like 'zz-%%') ec, (select count(*) from app_backups where team_id like 'zz-%%') bk, (select count(*) from team_codes where team_id like 'zz-%%') tc"))
