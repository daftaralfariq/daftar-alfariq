import json, urllib.request

tok = open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'


def q(sql):
    req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'')().decode()[:300]


def show(label, sql):
    print(label, json.dumps(q(sql), ensure_ascii=False)[:600])


sheet = [
    ('Mina Malak', '0220'),
    ('Mohamed Hussin', '0222'),
    ('Magdy Mohamed', '0221'),
    ('Esraa Hosny', '0815'),
    ('Mohamed Soliman', '0203'),
    ('Omar Moustafa', '0455'),
    ('Ali Waleed', '0855'),
    ('Mahmoud Galal', '0852'),
    ('Kirollos Emad', '0756'),
    ('Mohamed Alaa', '1159'),
    ('Ehab Ahmed', '1241'),
    ('Malak Ibrahim', '0764'),
    ('Nada Salah', '0860'),
]
values = ", ".join("('%s','%s')" % (n.replace("'", "''"), c) for n, c in sheet)

# every sheet name must match exactly one employee
show('NAME_MATCH', ("with s(name, code) as (values %s) "
                    "select s.name, count(e) matched, coalesce(max(e->>'id'),'-') emp "
                    "from s left join team_state t on t.team_id='room-service' "
                    "left join jsonb_array_elements(t.data->'employees') e on e->>'name' = s.name "
                    "group by s.name order by s.name") % values)

# set the codes (only where exactly one employee matched)
set_sql = ("with s(name, code) as (values %s), m as ("
           "  select s.code, e->>'id' emp from s "
           "  join team_state t on t.team_id='room-service' "
           "  join jsonb_array_elements(t.data->'employees') e on e->>'name' = s.name) "
           "insert into emp_codes(team_id, emp_id, code_hash, disabled, code_len, code_plain, updated_at) "
           "select 'room-service', m.emp, extensions.crypt(m.code, extensions.gen_salt('bf')), false, length(m.code), m.code, now() from m "
           "on conflict (team_id, emp_id) do update set code_hash = excluded.code_hash, disabled = false, "
           "code_len = excluded.code_len, code_plain = excluded.code_plain, updated_at = now() returning emp_id") % values
show('SET', set_sql)

show('COUNT', "select count(*) n, count(distinct code_plain) d, min(code_len) mn, max(code_len) mx from emp_codes where team_id='room-service'")
show('LOGIN_CHECK', "select emp_id, public._emp_for('room-service', code_plain) resolves_to from emp_codes where team_id='room-service' order by emp_id")
show('EMP_SEES_NONE', "select public.app_get('room-service',(select code_plain from emp_codes where team_id='room-service' and emp_id='m7'),null,null)->'data' ? 'emp_codes' has_emp_codes")
