"""Read the campaign model selected by a tracker. Relative directories are beside the manifest."""
import hashlib
from importlib import import_module
import json
from pathlib import Path


# Each model names one measured endpoint. Only these repository estimators can run.
METHODS = {
    'affine-deadline': ('deadline_eta', ('affine',)),
    'masked-deadline': ('deadline_eta', ('masked',)),
    'masks': ('mask_eta', ()),
    'proof-pass': ('proof_pass_eta', ()),
}


def forecast(selected, now):
    path = Path(selected['path'])
    raw = path.read_bytes()
    assert selected['sha256'] in (None, hashlib.sha256(raw).hexdigest()), path
    model = json.loads(raw)
    assert set(model) == {'method', 'directory'} and model['directory'], model
    module, args = METHODS[model['method']]
    return import_module(module).estimate(path.parent / model['directory'], now, *args)
