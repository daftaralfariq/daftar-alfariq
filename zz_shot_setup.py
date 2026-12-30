"""Build a throwaway team in the POST-RESET state and take a personal code, for a visual check."""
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

import midnight as M
T = 'zz-shot'
print(q("select public.app_setup('%s','5555','9999') r" % T))
print(q("insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='%s' on conflict (team_id) do update set data=excluded.data" % (T, M.TEAM)))
print(q("insert into emp_codes(team_id,emp_id,code_hash,disabled,code_len,code_plain,updated_at) select '%s',emp_id,code_hash,disabled,code_len,code_plain,now() from emp_codes where team_id='%s' on conflict (team_id,emp_id) do update set code_hash=excluded.code_hash, disabled=excluded.disabled, code_len=excluded.code_len" % (T, M.TEAM)))
# same midnight sequence, on the copy
print(q("update team_state set data = jsonb_set(data,'{employees}', public._drop_ids(data->'employees','%s'::jsonb), true), updated_at=now() where team_id='%s'" % (json.dumps([i for i,_ in M.LEAVERS]), T)))
print(q("delete from emp_codes where team_id='%s' and emp_id in ('m4','m6')" % T))
print(q("update team_state set data = jsonb_set(coalesce(data,'{}'::jsonb),'{meta}', coalesce(data->'meta','{}'::jsonb) || jsonb_build_object('staffCodeOn', false), true), updated_at=now() where team_id='%s'" % T))
print(q(M.reset_state_sql(T)))
for t in M.CLEAR_TABLES:
    q("delete from %s where team_id='%s'" % (t, T))
print(q("select public.app_emp_code('%s','9999','m1','4242',false) r" % T))
print(q("select jsonb_array_length(data->'employees') n, jsonb_array_length(coalesce(data->'leaves','[]')) l from team_state where team_id='%s'" % T))
