import json, sys, urllib.request

mode = sys.argv[1]
sql = sys.argv[2]
tok = open('/workspace/daftar-alfariq/.sb_pat' + ('' if mode == 'ro' else '_rw')).read().strip()
url = 'https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query' + ('/read-only' if mode == 'ro' else '')
req = urllib.request.Request(url, data=json.dumps({'query': sql}).encode(),
                             headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
try:
    print(json.dumps(json.load(urllib.request.urlopen(req, timeout=60)), ensure_ascii=False)[:1500])
except Exception as e:
    print('ERR', e, getattr(e, 'read', lambda: b'')().decode()[:400])
