"""Send queued phone notifications (Web Push).

Reads public.push_queue rows that are not sent yet and pushes them to every
subscription of that team (or of one employee when the row names one), then
marks the row and prunes dead subscriptions.

Runs from a scheduled wake or by hand:
    python3 push_send.py            # send what is queued
    python3 push_send.py --test     # send a test row to one employee
"""
import json
import os
import sys
import urllib.request

from pywebpush import webpush, WebPushException

RO = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only'
RW = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query'
BASE = '/workspace/daftar-alfariq'
TEAM = os.environ.get('PUSH_TEAM', 'room-service')
VAPID_SUBJECT = 'mailto:room-service@daftaralfariq.github.io'


def secret(name):
    """VAPID keys live in a gitignored file, never in the repo."""
    p = os.path.join(BASE, name)
    return open(p).read().strip() if os.path.exists(p) else ''


VAPID_PUBLIC = secret('.vapid_pub')
VAPID_PRIVATE = secret('.vapid_priv')


def q(sql, write=False):
    tok = open(os.path.join(BASE, '.sb_pat' + ('_rw' if write else '')), ).read().strip()
    url = RW if write else RO
    req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except Exception as e:
        return 'ERR ' + str(e) + ' ' + getattr(e, 'read', lambda: b'')().decode()[:300]


def receipt_url(team):
    pub = ''
    try:
        pub = open(os.path.join(BASE, '.sb_pub')).read().strip()
    except Exception:
        pass
    return 'https://fwsyhjtuippyvfoyvxen.supabase.co/rest/v1/rpc/app_push_receipt?apikey=' + pub


def send_all(team=TEAM):
    pending = q("select id, emp_id, kind, title, body from push_queue where team_id='%s' and sent_at is null order by id limit 20" % team)
    if isinstance(pending, str):
        return pending
    if not pending:
        return {'queue': 0, 'sent': 0, 'failed': 0, 'pruned': 0}
    subs = q("select emp_id, endpoint, p256dh, auth from push_subs where team_id='%s' and gone_at is null" % team)
    if isinstance(subs, str):
        return subs
    sent = failed = pruned = 0
    for row in pending:
        targets = [s for s in subs if (not row['emp_id']) or s['emp_id'] == row['emp_id']]
        ok = bad = 0
        for s in targets:
            payload = json.dumps({
                'title': row['title'],
                'body': row['body'] or '',
                'tag': 'q%d' % row['id'],
                'url': './',
                'receipt': {'url': receipt_url(team), 'team': team},
            })
            try:
                webpush(subscription_info={'endpoint': s['endpoint'],
                                           'keys': {'p256dh': s['p256dh'], 'auth': s['auth']}},
                        data=payload,
                        vapid_private_key=VAPID_PRIVATE,
                        vapid_claims={'sub': VAPID_SUBJECT},
                        ttl=3600)
                ok += 1
                q("update push_subs set last_ok_at=now() where team_id='%s' and endpoint=%s"
                  % (team, sql_lit(s['endpoint'])), write=True)
            except WebPushException as e:
                bad += 1
                code = getattr(getattr(e, 'response', None), 'status_code', None)
                if code in (404, 410):
                    pruned += 1
                    q("update push_subs set gone_at=now() where team_id='%s' and endpoint=%s"
                      % (team, sql_lit(s['endpoint'])), write=True)
            except Exception:
                bad += 1
        sent += ok
        failed += bad
        q("update push_queue set sent_at=now(), sent_ok=%d, sent_fail=%d, result=%s where id=%d"
          % (ok, bad, sql_lit('%d/%d' % (ok, len(targets))), row['id']), write=True)
    return {'queue': len(pending), 'sent': sent, 'failed': failed, 'pruned': pruned}


def sql_lit(v):
    return "'" + str(v).replace("'", "''") + "'"


if __name__ == '__main__':
    print(json.dumps(send_all(), ensure_ascii=False))
