"""Rehearse the device-aware app_patch under a throwaway name, then drop it and purge the test team."""
import json, re, urllib.request
RW='https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok=open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
html=open('/workspace/daftar-alfariq/new/app-20261230-092501.html',encoding='utf-8').read()
ANON=re.search(r"SUPABASE_KEY\s*=\s*'([^']+)'", html).group(1)
URL=re.search(r"SUPABASE_URL\s*=\s*'([^']+)'", html).group(1)

def q(sql):
    req=urllib.request.Request(RW,data=json.dumps({'query':sql}).encode(),headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: return json.load(urllib.request.urlopen(req,timeout=90))
    except Exception as e: return 'ERR '+str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:400]

def rpc(fn, body):
    req=urllib.request.Request(URL+'/rest/v1/rpc/'+fn,data=json.dumps(body).encode(),
        headers={'apikey':ANON,'Authorization':'Bearer '+ANON,'Content-Type':'application/json'})
    try:
        r=urllib.request.urlopen(req,timeout=30); return r.status, json.load(r)
    except Exception as e:
        return 'ERR', str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:160]

src = q("select pg_get_functiondef(p.oid) d from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and p.proname='app_patch'")[0]['d']
fixed = (src
    .replace('FUNCTION public.app_patch(p_team text, p_code text, p_patch jsonb)',
             'FUNCTION public.app_patch_zz(p_team text, p_code text, p_patch jsonb, p_device text default null)')
    .replace('r := public._role_for(p_team, p_code);',
             'r := public._role_for(p_team, p_code, p_device);')
    .replace("return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;",
             "return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;"))
assert 'app_patch_zz' in fixed and 'p_device' in fixed and 'public._locked' in fixed
print('--- create rehearsal function')
print(q(fixed))

T='zz-patch'
print(q("select public.app_setup('%s','5555','9999') r"%T))
print(q("insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data"%T))
print(q("insert into emp_codes(team_id,emp_id,code_hash,disabled,code_len,updated_at) select '%s',emp_id,code_hash,disabled,code_len,now() from emp_codes where team_id='room-service' and emp_id='m1' on conflict (team_id,emp_id) do update set code_hash=excluded.code_hash"%T))
print(q("select public.app_emp_code('%s','9999','m1','4242',false) r"%T))
print('before:', q("select jsonb_array_length(data->'employees') n from team_state where team_id='%s'"%T))

patch={'employees_deleted':['m4'],'employees':[{'id':'m14','name':'Walid Hafez'}]}
print('manager 4-arg :', rpc('app_patch_zz', {'p_team':T,'p_code':'9999','p_patch':patch,'p_device':'zzdev1'}))
print('manager 3-arg :', rpc('app_patch_zz', {'p_team':T,'p_code':'9999','p_patch':{'employees':[{'id':'m14','name':'Karim'}]}}))
print('staff code    :', rpc('app_patch_zz', {'p_team':T,'p_code':'5555','p_patch':patch,'p_device':'zzdev1'}))
print('personal code :', rpc('app_patch_zz', {'p_team':T,'p_code':'4242','p_patch':patch,'p_device':'zzdev1'}))
print('wrong code    :', rpc('app_patch_zz', {'p_team':T,'p_code':'0000','p_patch':patch,'p_device':'zzdev1'}))
print('after:', q("select jsonb_array_length(data->'employees') n, (select e.v->>'name' from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='%s' and e.v->>'id'='m14') m14 from team_state where team_id='%s'"%(T,T)))
print('--- drop rehearsal function and purge')
print(q("drop function if exists public.app_patch_zz(text,text,jsonb,text)"))
print(q("delete from team_state where team_id like 'zz-%%' returning team_id"))
print(q("delete from team_codes where team_id like 'zz-%%' returning team_id"))
print(q("delete from emp_codes where team_id like 'zz-%%' returning team_id"))
print(q("delete from app_logins where team_id like 'zz-%%' returning team_id"))
print('zz left:', q("select count(*) n from team_state where team_id like 'zz-%%'"))
print('real team:', q("select updated_at, jsonb_array_length(data->'employees') n from team_state where team_id='room-service'"))
