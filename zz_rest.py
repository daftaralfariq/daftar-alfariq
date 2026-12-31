import json, urllib.request
RW='https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok=open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
def q(sql):
    req=urllib.request.Request(RW,data=json.dumps({'query':sql}).encode(),headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try: return json.load(urllib.request.urlopen(req,timeout=90))
    except Exception as e: return 'ERR '+str(e)+' '+getattr(e,'read',lambda:b'')().decode()[:300]
T='zz-rest'
print(q("select public.app_setup('%s','5555','9999') r"%T))
print(q("insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data"%T))
print(q("select public.app_emp_code('%s','9999','m1','4242',false) r"%T))
# seed recorded rest days: m1 two in Jan 2027, m5 five in Jan 2027 (to show the month cap)
seed = """update team_state set data = jsonb_set(data,'{employees}',(
  select jsonb_agg(case e.v->>'id'
    when 'm1' then jsonb_set(e.v,'{att}', coalesce(e.v->'att','{}'::jsonb) || '{"2027-01-02":"off","2027-01-05":"off"}'::jsonb)
    when 'm5' then jsonb_set(e.v,'{att}', coalesce(e.v->'att','{}'::jsonb) || '{"2027-01-02":"off","2027-01-03":"off","2027-01-04":"off","2027-01-05":"off","2027-01-06":"off"}'::jsonb)
    else e.v end order by (e.v->>'ord')::int nulls last)
  from jsonb_array_elements(data->'employees') e(v)), true), updated_at=now() where team_id='%s'""" % T
print(q(seed))
print(q("select e.v->>'name' nm, e.v->'att' att from team_state t, jsonb_array_elements(t.data->'employees') e(v) where t.team_id='%s' and e.v->>'id' in ('m1','m5')"%T))
