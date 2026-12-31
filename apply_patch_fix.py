"""Restore the device-aware app_patch on the live database, keeping today's body and rules."""
import json, urllib.request
RW='https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok=open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()
def q(sql, label=''):
    req=urllib.request.Request(RW,data=json.dumps({'query':sql}).encode(),headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
    try:
        r=json.load(urllib.request.urlopen(req,timeout=90)); print(label,'OK', json.dumps(r)[:200]); return r
    except Exception as e:
        print(label,'ERR', str(e), getattr(e,'read',lambda:b'')().decode()[:400]); return None

src=q("select pg_get_functiondef(p.oid) d from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and p.proname='app_patch'")[0]['d']
assert 'p_device' not in src
fixed=(src
 .replace('FUNCTION public.app_patch(p_team text, p_code text, p_patch jsonb)',
          'FUNCTION public.app_patch(p_team text, p_code text, p_patch jsonb, p_device text default null)')
 .replace('r := public._role_for(p_team, p_code);','r := public._role_for(p_team, p_code, p_device);')
 .replace("return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;",
          "return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;"))
assert 'p_device text default null' in fixed and 'public._locked' in fixed
q(fixed, 'create 4-arg')
q("drop function if exists public.app_patch(text, text, jsonb)", 'drop 3-arg')
q("grant execute on function public.app_patch(text, text, jsonb, text) to anon", 'grant')
print('--- signatures now')
q("select pg_get_function_identity_arguments(p.oid) args, p.proargnames names, p.pronargdefaults nd from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and p.proname='app_patch'", 'sigs')
