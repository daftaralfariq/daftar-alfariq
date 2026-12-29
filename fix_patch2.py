b = open('/workspace/daftar-alfariq/build.py', encoding='utf-8').read()
bad = '''rep("""      fetchNotes();
      fetchSwaps();""",
"""      fetchNotes();
      fetchSwaps();
      fetchEmpCodes();""", 'notes fetch: also emp codes')

'''
assert bad in b, 'block not found'
b = b.replace(bad, '')
open('/workspace/daftar-alfariq/build.py', 'w', encoding='utf-8').write(b)
p = open('/workspace/daftar-alfariq/patch_codes_show.py', encoding='utf-8').read()
open('/workspace/daftar-alfariq/patch_codes_show.py', 'w', encoding='utf-8').write(p.replace(bad, ''))
print('removed')
