"""Read the campaign model selected by a tracker. Relative directories are beside the manifest."""
import hashlib
from importlib import import_module
import json
from pathlib import Path
import track


# Each model names one measured endpoint. Only these repository estimators can run.
METHODS = {
    'affine-deadline': ('deadline_eta', ('affine',)),
    'masked-deadline': ('deadline_eta', ('masked',)),
    'masks': ('mask_eta', ()),
    'proof-pass': ('proof_pass_eta', ()),
    'proof-queue': ('proof_queue_eta', ()),
}


def proof_slots(directory, now):
    """Seconds until each running relay slot can take proof work, assuming no early witness."""
    slots = json.loads((directory/'relay-status.json').read_text())['slots']
    delays = []
    for run in (slot['run'] for slot in slots.values() if slot['state'] == 'running'):
        if run.startswith('mixed480-13-'):
            delays.append(0)
            continue
        records = track.lines(Path(track.RUNS)/f'{run}.jsonl')
        latest = next((r for r in reversed(records) if r['event'] == 'estimate' and r['time'] <= now), None)
        if latest and latest['basis'] == 'deadline':
            delays.append(max(0, latest['time'] + latest['to_go']['median'] - now))
    return delays


def forecast(selected, now):
    path = Path(selected['path'])
    raw = path.read_bytes()
    assert selected['sha256'] in (None, hashlib.sha256(raw).hexdigest()), path
    model = json.loads(raw)
    assert set(model) == {'method', 'directory'} and model['directory'], model
    module, args = METHODS[model['method']]
    return import_module(module).estimate(path.parent / model['directory'], now, *args)
