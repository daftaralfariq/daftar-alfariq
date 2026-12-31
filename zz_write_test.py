import json, urllib.request
RW='https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok=open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
URL='https://fwsyhjtuippyvfoyvxen.supabase.co'
KEY=None
def q(sql):
    req=urllib.request.Request(RW,data=json.dumps({'query':sql}).encode(),headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: return json.load(urllib.request.urlopen(req,timeout=90))
    except Exception as e: return 'ERR '+str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:300]
def rpc(fn, body, anon):
    req=urllib.request.Request(URL+'/rest/v1/rpc/'+fn,data=json.dumps(body).encode(),
        headers={'apikey':anon,'Authorization':'Bearer '+anon,'Content-Type':'application/json'})
    try:
        r=urllib.request.urlopen(req,timeout=30); return r.status, json.load(r)
    except Exception as e:
        return 'ERR', str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:200]
# anon key from the live app
import re
html=open('/workspace/daftar-alfariq/new/app-20261230-092501.html',encoding='utf-8').read()
m=re.search(r"SUPABASE_KEY\s*=\s*'([^']+)'", html); anon=m.group(1)
u=re.search(r"SUPABASE_URL\s*=\s*'([^']+)'", html); URL=u.group(1)
print('url', URL, 'key len', len(anon))
T='zz-wtest'
print(q("select public.app_setup('%s','5555','9999') r"%T))
print(q("insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data"%T))
print('before:', q("select jsonb_array_length(data->'employees') n, updated_at from team_state where team_id='%s'"%T))
# 1) 4-arg with p_device, delete m4 + rename m14
patch={'employees_deleted':['m4'],'employees':[{'id':'m14','name':'Walid Hafez'}]}
print('patch 4-arg:', rpc('app_patch', {'p_team':T,'p_code':'9999','p_patch':patch,'p_device':'zztestdev'}, anon))
print('after:', q("select jsonb_array_length(data->'employees') n, (select e.v->>'name' from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='%s' and e.v->>'id'='m14') m14 from team_state where team_id='%s'"%(T,T)))
# 2) 3-arg (old build shape)
print('patch 3-arg:', rpc('app_patch', {'p_team':T,'p_code':'9999','p_patch':{'employees_deleted':['m6']}}, anon))
print('after 3-arg:', q("select jsonb_array_length(data->'employees') n from team_state where team_id='%s'"%T))
# 3) old app_get 3-arg
print('app_get 3-arg:', rpc('app_get', {'p_team':T,'p_code':'9999'}, anon)[0])
print('app_get 4-arg:', rpc('app_get', {'p_team':T,'p_code':'9999','p_emp':None,'p_device':'zztestdev'}, anon)[0])
print('app_login_log:', rpc('app_login_log', {'p_team':T,'p_code':'9999','p_emp':'manager','p_device':'zztestdev'}, anon))
print('photo_set empty:', rpc('app_photo_set', {'p_team':T,'p_code':'9999','p_emp':'m4','p_data':''}, anon))
print('purge:', q("delete from team_state where team_id like 'zz-%%' returning team_id"), q("delete from team_codes where team_id like 'zz-%%' returning team_id"), q("delete from app_logins where team_id like 'zz-%%' returning team_id"))
