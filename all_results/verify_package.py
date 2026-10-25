from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
manifest=json.loads((root/'EXPORT_MANIFEST.json').read_text(encoding='utf-8'))
for entry in manifest['files']:
 p=root/entry['path']
 assert p.is_file(),str(p)
 assert p.stat().st_size==entry['bytes'],str(p)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==entry['sha256'],str(p)
rows=json.loads((root/'results/records.json').read_text(encoding='utf-8'))
allowed={'joint_acquisition','pga_dps','physense','dspo','sgp_aipp','dr_cell'}
assert len(rows)==1104 and {r['method'] for r in rows}==allowed
assert all(r['stop_status']=='budget_exhausted' and not r['oom'] and r['failure_phase'] is None for r in rows)
print('VERIFIED',len(manifest['files']),'files;',len(rows),'successful results')
