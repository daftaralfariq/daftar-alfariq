import json, re, urllib.request

sql = open('/workspace/daftar-alfariq/alerts_check.sql', encoding='utf-8').read()
m = re.search(r"(case upper\(coalesce\(\(emp\.weeks.*?\n         end) as start_min", sql, re.S)
block = m.group(1)
# swap the weeks lookup for a literal code under test
block = re.sub(r"upper\(coalesce\(\(emp\.weeks[^\n]*?''\)\)\)", "upper(c.code)", block, count=1)
test = ("with c(code) as (values ('M'),('A'),('N'),('M7-7'),('N7-7'),('12-08 PM'),"
        "('M-B7'),('B-M'),('B-A'),('M-B'),('M-B5'),('THE'),('END'),('OFF'),('V')) "
        "select code, " + block + " as start_min from c")
print(test)
tok = open('/workspace/daftar-alfariq/.sb_pat').read().strip()
req = urllib.request.Request('https://api.supabase.com/v1/projects/fwsyhjtuippyvfoyvxen/database/query/read-only',
                             data=json.dumps({'query': test}).encode(),
                             headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
try:
    rows = json.load(urllib.request.urlopen(req, timeout=40))
    for r in rows:
        print(r['code'], '->', r['start_min'])
except Exception as e:
    print('ERR', e, getattr(e, 'read', lambda: b'')().decode()[:300])
