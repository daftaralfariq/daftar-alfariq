import json, re, urllib.request
RW='https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok=open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
html=open('/workspace/daftar-alfariq/new/app-20261230-092501.html',encoding='utf-8').read()
ANON=re.search(r"SUPABASE_KEY\s*=\s*'([^']+)'", html).group(1)
URL=re.search(r"SUPABASE_URL\s*=\s*'([^']+)'", html).group(1)
def q(sql):
    req=urllib.request.Request(RW,data=json.dumps({'query':sql}).encode(),headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: return json.load(urllib.request.urlopen(req,timeout=90))
    except Exception as e: return 'ERR '+str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:300]
def rpc(fn, body):
    req=urllib.request.Request(URL+'/rest/v1/rpc/'+fn,data=json.dumps(body).encode(),
        headers={'apikey':ANON,'Authorization':'Bearer '+ANON,'Content-Type':'application/json'})
    try:
        r=urllib.request.urlopen(req,timeout=30); return r.status, json.load(r)
    except Exception as e:
        return 'ERR', str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:160]
T='zz-verify'
print(q("select public.app_setup('%s','5555','9999') r"%T))
print(q("insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data"%T))
print(q("select public.app_emp_code('%s','9999','m1','4242',false) r"%T))
print('before:', q("select jsonb_array_length(data->'employees') n from team_state where team_id='%s'"%T))
p={'employees_deleted':['m4'],'employees':[{'id':'m14','name':'Walid Hafez'}]}
print('manager 4-arg:', rpc('app_patch', {'p_team':T,'p_code':'9999','p_patch':p,'p_device':'zzv1'}))
print('manager 3-arg (old build):', rpc('app_patch', {'p_team':T,'p_code':'9999','p_patch':{'employees':[{'id':'m14','name':'Karim'}]}}))
print('staff code:', rpc('app_patch', {'p_team':T,'p_code':'5555','p_patch':p,'p_device':'zzv1'}))
print('personal code:', rpc('app_patch', {'p_team':T,'p_code':'4242','p_patch':p,'p_device':'zzv1'}))
print('wrong code:', rpc('app_patch', {'p_team':T,'p_code':'0000','p_patch':p,'p_device':'zzv1'}))
print('after:', q("select jsonb_array_length(data->'employees') n, (select e.v->>'name' from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='%s' and e.v->>'id'='m14') m14 from team_state where team_id='%s'"%(T,T)))
print('purge:', q("delete from team_state where team_id like 'zz-%%' returning team_id"), q("delete from team_codes where team_id like 'zz-%%' returning team_id"), q("delete from emp_codes where team_id like 'zz-%%' returning team_id"), q("delete from app_logins where team_id like 'zz-%%' returning team_id"))
print('real team:', q("select updated_at, jsonb_array_length(data->'employees') n, data->'meta' meta from team_state where team_id='room-service'"))
print('walid anywhere:', q("select count(*) n from team_state where team_id='room-service' and data::text ilike '%وليد%'"))
print('names:', q("select e.v->>'name' nm from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='room-service' order by (e.v->>'ord')::int"))
