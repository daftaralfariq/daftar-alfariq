"""Throwaway-team test: does turning the shared staff code off actually lock it out,
while personal codes and the manager code keep working?  Purges every zz-% row at the end."""
import json, urllib.request

RW = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
tok = open('/workspace/daftar-alfariq/.sb_pat_rw').read().strip()


def q(sql):
    req = urllib.request.Request(RW, data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=90))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'')().decode()[:400]


def show(label, sql):
    print(label, json.dumps(q(sql), ensure_ascii=False)[:260])


T = 'zz-shareoff'
STAFF, MGR, EMPCODE = '5555', '9999', '4242'   # app_setup(team, staff, manager)
print('--- setup')
show('SETUP', "select public.app_setup('%s','%s','%s') r" % (T, STAFF, MGR))
show('COPY_STATE', "insert into team_state(team_id,data,updated_at) select '%s',data,now() from team_state where team_id='room-service' on conflict (team_id) do update set data=excluded.data" % T)
show('CLEAR_META', "update team_state set data = data - 'meta' where team_id='%s'" % T)
show('PERSONAL', "select public.app_emp_code('%s','%s','m1','%s',false) r" % (T, MGR, EMPCODE))

print('--- shared ON (baseline)')
show('staff_role', "select (public.app_get('%s','%s',null)->>'role') role" % (T, STAFF))
show('personal_role', "select (public.app_get('%s','%s',null)->>'role') role" % (T, EMPCODE))
show('manager_role', "select (public.app_get('%s','%s',null)->>'role') role" % (T, MGR))

print('--- turn shared OFF through the app RPC')
show('off', "select public.app_shared_code('%s','%s',false) r" % (T, MGR))
show('flag', "select public._staff_on('%s') as staff_on" % T)
show('staff_after', "select public.app_get('%s','%s',null) r" % (T, STAFF))
show('personal_after', "select (public.app_get('%s','%s',null)->>'role') role" % (T, EMPCODE))
show('manager_after', "select (public.app_get('%s','%s',null)->>'role') role" % (T, MGR))
show('patch_shared_after', "select public.app_patch('%s','%s','{}'::jsonb) r" % (T, STAFF))
show('att_shared_after', "select public.app_att_geo('%s','%s','m1','2027-01-01',null) r" % (T, STAFF))

print('--- purge')
for s in ["delete from team_state where team_id like 'zz-%%' returning team_id",
          "delete from emp_codes where team_id like 'zz-%%' returning team_id",
          "delete from team_codes where team_id like 'zz-%%' returning team_id"]:
    show('purge', s)
show('left_state', "select count(*) n from team_state where team_id like 'zz-%%'")
show('left_codes', "select count(*) n from emp_codes where team_id like 'zz-%%'")
show('real_team', "select public._staff_on('room-service') as staff_on, jsonb_array_length(data->'employees') n from team_state where team_id='room-service'")
