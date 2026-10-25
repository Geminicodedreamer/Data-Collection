from pathlib import Path
import collections,hashlib,json

root=Path(__file__).resolve().parents[1]
indexes=[root/'EXPORT_MANIFEST.json']
if (root/'LOCAL_VERIFICATION.json').exists():indexes.append(root/'LOCAL_VERIFICATION.json')
verified=set()
for index in indexes:
    manifest=json.loads(index.read_text(encoding='utf-8'))
    for entry in manifest['files']:
        path=root/entry['path']
        assert path.is_file() and path.stat().st_size==entry['bytes'],str(path)
        if entry['path'] not in verified:
            assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256'],str(path)
            verified.add(entry['path'])
rows=json.loads((root/'results/records.json').read_text(encoding='utf-8'))
methods={'joint_acquisition','pga_dps','physense','dspo','sgp_aipp','dr_cell'}
assert len(rows)==1104 and {r['method'] for r in rows}==methods
assert collections.Counter(r['budget_fraction'] for r in rows)=={.2:276,.3:276,.4:276,.5:276}
assert all(r['paper_role']==('proposed' if r['method']=='joint_acquisition' else 'baseline') for r in rows)
print('VERIFIED',len(verified),'files;',len(rows),'successful results; proposed method: JAR')
