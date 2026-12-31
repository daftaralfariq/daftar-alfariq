import json, urllib.request, sys
sys.path.insert(0,'/workspace/daftar-alfariq')
import midnight as M
RW='https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok=open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
def q(sql):
    req=urllib.request.Request(RW,data=json.dumps({'query':sql}).encode(),headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: return json.load(urllib.request.urlopen(req,timeout=90))
    except Exception as e: return 'ERR '+str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:300]
T='zz-look2'
print(q("select public.app_setup('%s','5555','9999') r"%T))
print(q("insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data"%T))
# post-reset state: no leaves, carry 0, ent 21, no attendance
print(q(M.reset_state_sql(T)))
print(q("select public.app_emp_code('%s','9999','m1','4242',false) r"%T))
print(q("select jsonb_array_length(data->'employees') n, jsonb_array_length(coalesce(data->'leaves','[]')) l from team_state where team_id='%s'"%T))
