import json, urllib.request

tok = open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'


def q(sql):
    req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'')().decode()[:400]


def show(label, sql):
    print(label, json.dumps(q(sql), ensure_ascii=False)[:700])


show('CLASH_TEAM', "select (extensions.crypt('4200', manager_hash)=manager_hash) mgr, (extensions.crypt('4200', staff_hash)=staff_hash) staff from team_codes where team_id='room-service'")
show('CLASH_EMP', "select count(*) n from emp_codes where team_id='room-service' and code_hash = extensions.crypt('4200', code_hash)")
show('NEXT_ORD', "select coalesce(max((e->>'ord')::int),0) mx, count(*) n from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service'")

add = """
with t as (select data from team_state where team_id='room-service'),
     mx as (select coalesce(max((e->>'ord')::int),0)+1 ord from team_state t2, jsonb_array_elements(t2.data->'employees') e where t2.team_id='room-service'),
     ne as (
       select jsonb_build_object(
         'id','m14','name','Karim','role','روم سيرفيس','dept','','phone','',
         'status','','statusDate','','checkIn','—','rate',0,'ent',21,'carry',null,
         'att','{}'::jsonb,'attSrc','{}'::jsonb,'weeks','{}'::jsonb,
         'schedule',jsonb_build_array('none','none','none','none','none','none','none'),
         'codeTemp', true, 'ord', (select ord from mx)
       ) e
     )
update team_state
   set data = jsonb_set(data, '{employees}', (data->'employees') || (select jsonb_build_array(e) from ne), true),
       updated_at = now()
 where team_id='room-service'
 returning jsonb_array_length(data->'employees') n
"""
show('ADD_EMPLOYEE', add)

code = """
insert into emp_codes(team_id, emp_id, code_hash, disabled, code_len, code_plain, updated_at)
values ('room-service','m14', extensions.crypt('4200', extensions.gen_salt('bf')), false, 4, '4200', now())
on conflict (team_id, emp_id) do update set code_hash=excluded.code_hash, disabled=false, code_len=4, code_plain='4200', updated_at=now()
returning emp_id
"""
show('SET_CODE', code)

show('CHECK_EMPLOYEE', "select e->>'id' id, e->>'name' name, e->>'ord' ord, e->>'status' status, e->>'checkIn' cin, e->'codeTemp' tmp from team_state t, jsonb_array_elements(t.data->'employees') e where t.team_id='room-service' and e->>'id'='m14'")
show('CHECK_CODE', "select emp_id, code_plain, code_len, disabled from emp_codes where team_id='room-service' and emp_id='m14'")
show('RESOLVES', "select public._emp_for('room-service','4200') who")
show('COUNTS', "select jsonb_array_length(data->'employees') emps from team_state where team_id='room-service'")
show('OTHERS', "select count(*) n, count(distinct code_plain) d, bool_and(code_len=4) all4 from emp_codes where team_id='room-service'")
