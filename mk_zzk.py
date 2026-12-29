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
    print(label, json.dumps(q(sql), ensure_ascii=False)[:400])


show('SETUP', "select public.app_setup('zz-k','5555','9999') r")
show('COPY_STATE', "insert into team_state(team_id,data,updated_at) select 'zz-k',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data")
show('COPY_CODES', "insert into emp_codes(team_id,emp_id,code_hash,disabled,code_len,code_plain,updated_at) select 'zz-k',emp_id,code_hash,disabled,code_len,code_plain,now() from emp_codes where team_id='room-service' on conflict (team_id,emp_id) do update set code_hash=excluded.code_hash, code_plain=excluded.code_plain")
show('COUNT', "select jsonb_array_length(data->'employees') n from team_state where team_id='zz-k'")
