"""Read-only post-smoke identity audit; no inference or experiments."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, os.environ['JAR_V3_REPO'])

from collectbench.data import SparseDataset
from collectbench.development import partition_training
from collectbench.utils import digest, file_hash, read_json, source_identity

root = Path(os.environ['JAR_V3_ROOT'])
manifest = read_json(root / 'smoke.json')
environment = read_json(root / 'provenance/environment.json')
source = source_identity()
assert source == environment['source']
assert not subprocess.check_output(['git', 'status', '--porcelain'], text=True).strip()
items = []
for spec in manifest['tasks']:
    checkpoint = Path(spec['jar_checkpoint'])
    metadata = read_json(str(checkpoint) + '.json')
    checkpoint_sha = file_hash(checkpoint)
    metadata_identity = digest({k: v for k, v in metadata.items() if k != 'checkpoint_hash'})
    assert checkpoint_sha == spec['jar_checkpoint_hash']
    assert metadata_identity == spec['jar_metadata_hash']
    dataset = SparseDataset(spec['dataset'], 'train' if spec['split'] == 'train_nested' else 'val', spec['data_root'], spec['layout'])
    if spec['split'] == 'train_nested':
        _, dataset.records = partition_training(dataset.records)
        dataset.by_id = {r['sample_id']: r for r in dataset.records}
    identity = dataset.identity(full_hashes=True)
    assert identity == spec['provenance']['expected_data_identity']
    assert spec['sample_id'] in dataset.by_id
    items.append(dict(dataset=spec['dataset'], sample_id=spec['sample_id'], split=spec['split'],
        checkpoint=str(checkpoint), checkpoint_sha256=checkpoint_sha,
        sidecar=str(checkpoint) + '.json', sidecar_sha256=file_hash(str(checkpoint) + '.json'),
        inference_metadata_digest=metadata_identity, data_identity=identity,
        thresholds=spec['thresholds'], all_registered_identities_match=True))
for name, expected in manifest['source_files'].items():
    assert file_hash(Path('results') / name) == expected
result = dict(status='passed', source=source, worktree_clean=True,
    configuration_sha256=manifest['source_files'], path_maps=[], data_root_override=None,
    scope='Only the executed smoke inputs; pilot was not started after the smoke gate failed.', inputs=items)
(root / 'provenance/postrun_input_audit.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
