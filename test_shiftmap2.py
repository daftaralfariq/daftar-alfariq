import json, re, urllib.request

sql = open('/workspace/daftar-alfariq/alerts_check.sql', encoding='utf-8').read()
m = re.search(r"(case upper\(coalesce\(\(emp\.weeks.*?\n         end) as start_min", sql, re.S)
block = m.group(1)
target = "coalesce((emp.weeks -> (t.week_start::text) -> (extract(dow from t.d)::int)) #>> '{}', '')"
assert target in block, 'lookup text not found'
block = block.replace(target, "c.code")
test = ("with c(code) as (values ('M'),('A'),('N'),('M7-7'),('N7-7'),('12-08 PM'),"
        "('M-B7'),('B-M'),('B-A'),('M-B'),('M-B5'),('THE'),('END'),('OFF'),('V')) "
        "select code, " + block + " as start_min from c")
tok = open('/workspace/daftar-alfariq/.sb_pat').read().strip()
req = urllib.request.Request('https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only',
                             data=json.dumps({'query': test}).encode(),
                             headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
try:
    rows = json.load(urllib.request.urlopen(req, timeout=40))
    for r in rows:
        mins = r['start_min']
        print('%-10s -> %s' % (r['code'], ('%02d:%02d' % (mins // 60, mins % 60)) if mins is not None else 'no alert'))
except Exception as e:
    print('ERR', e, getattr(e, 'read', lambda: b'')().decode()[:300])
