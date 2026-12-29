"""File layer for self-contained Lottie and dotLottie projects."""
import io
import json
import math
import re
import zipfile
from pathlib import Path, PurePosixPath

LIMIT = 64 * 1024 * 1024
TIMING = ('w', 'h', 'fr', 'ip', 'op')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dump(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def load_json(raw):
    def reject(value):
        raise ValueError("Invalid number " + value)
    return json.loads(raw, parse_constant=reject)


def write_new(path, raw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)
    return {'file': str(path), 'bytes': len(raw)}


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value)


def validate(d):
    require(isinstance(d, dict) and isinstance(d.get('layers'), list), 'Expected Lottie layers')
    require(all(number(d.get(k)) for k in TIMING), 'Invalid timing/dimensions')
    require(0 < d['fr'] <= 1000 and d['ip'] < d['op'] and min(d['w'], d['h']) > 0, 'Invalid frame range or size')
    markers = d.get('markers', [])
    require(isinstance(markers, list), 'Invalid markers')
    for m in markers:
        t, dt = m.get('tm'), m.get('dr', 0)
        require(number(t) and number(dt) and dt >= 0 and
                d['ip'] <= t <= t + dt <= d['op'] + 1e-5, 'Marker outside timeline')
    assets = d.get('assets', [])
    refs = {a.get('id') for a in assets}
    for comp in [d] + [a for a in assets if 'layers' in a]:
        ids = {l['ind'] for l in comp['layers'] if 'ind' in l}
        require(len(ids) == sum('ind' in l for l in comp['layers']), 'Duplicate layer ind')
        parents = {}
        for l in comp['layers']:
            if 'ind' in l:
                require(type(l['ind']) is int,'Invalid layer ind')
            if 'refId' in l:
                require(l['refId'] in refs, 'Missing asset ' + str(l['refId']))
            if 'parent' in l:
                require(l['parent'] in ids, 'Missing parent ' + str(l['parent']))
                parents[l.get('ind')] = l['parent']
            if 'ip' in l and 'op' in l:
                require(l['ip'] <= l['op'], 'Invalid layer timing')
        for child in parents:
            seen = set()
            while child in parents:
                require(child not in seen, 'Parent cycle')
                seen.add(child)
                child = parents[child]
    for obj in walk(d):
        keys = obj.get('k')
        if obj.get('a') == 1 and isinstance(keys, list) and keys and isinstance(keys[0], dict) and 't' in keys[0]:
            times = [key.get('t') for key in keys]
            require(all(number(t) for t in times) and all(a < b for a, b in zip(times, times[1:])),
                    'Invalid keyframe order near ' + str(times[:6]))
    return d


def matching_timing(old, new):
    require(all(old[k] == new[k] for k in TIMING), 'Canvas or timeline changed. Reconcile timing before reusing markers.')


def contract(old, new):
    matching_timing(old, new)
    require(old.get('markers', []) == new.get('markers', []), 'Marker names, times or durations changed')


def selection(d, layer):
    targets = layer if isinstance(layer, list) else [layer]
    require(targets and len(targets) <= 128, 'Expected 1–128 layer ids or exact names')
    result = []
    for item in targets:
        field = 'ind' if type(item) is int else 'nm'
        hits = [l for l in d['layers'] if l.get(field) == item]
        require(len(hits) == 1 and hits[0] not in result, 'Missing or ambiguous layer. Use unique integer ind: ' + str(item)[:60])
        result.append(hits[0])
    return result


def window(d, on=None):
    if on is None:
        return d['ip'], d['op']
    if isinstance(on, str):
        hits = [m for m in d.get('markers', []) if m.get('cm') == on]
        require(len(hits) == 1, 'Unknown or ambiguous marker ' + on[:60])
        m = hits[0]
        on = [m['tm'], m['tm'] + m.get('dr', 0)]
    require(isinstance(on, list) and len(on) == 2 and all(number(t) for t in on)
            and d['ip'] <= on[0] < on[1] <= d['op'], 'Expected nonempty marker or [start,end] in timeline')
    return tuple(on)


def brief(d, layer=None, offset=0):
    report = {'size': [d['w'], d['h']], 'fps': d['fr'], 'frames': [d['ip'], d['op']],
              'markers': [[str(m.get('cm', ''))[:60], m['tm'], m.get('dr', 0)] for m in d.get('markers', [])[:30]]}
    if len(d.get('markers', [])) > 30:
        report['markerCount'] = len(d['markers'])
    if layer is None:
        require(type(offset) is int and offset >= 0, 'Invalid offset')
        report['layers'] = [[l.get('ind'), str(l.get('nm', ''))[:64]] for l in d['layers'][offset:offset+32]]
        if offset + 32 < len(d['layers']):
            report['nextOffset'] = offset + 32
        return report
    if isinstance(layer, list):
        require(1 <= len(layer) <= 32 and all(type(v) in (int, str) for v in layer),
                'Expected 1–32 layer ids or names')
        report['details'] = [layer_detail(l) for l in selection(d, layer)]
    else:
        report.update(layer_detail(selection(d, layer)[0]))
    return report


def layer_detail(l):
    from motion import hex_color
    transforms = {}
    colors = set()
    for key in ('p', 'a', 's', 'r', 'o'):
        prop = l.get('ks', {}).get(key, {})
        transforms[key] = ('split' if prop.get('s') else
                           str(len(prop.get('k', []))) + ' keys' if prop.get('a') else prop.get('k'))
    for obj in walk(l.get('shapes', [])):
        if obj.get('ty') in ('fl','st') and not obj['c'].get('a'):
            colors.add(hex_color(obj['c']['k']))
    return dict(layer=l.get('ind'), name=str(l.get('nm',''))[:64], parent=l.get('parent'),
                transforms=transforms, colors=sorted(colors)[:24],
                paths=sum(o.get('ty') == 'sh' for o in walk(l)))


class Project:
    def __init__(self, data, entries=None, member=None):
        self.data = validate(data)
        self.entries = entries
        self.member = member

    @classmethod
    def read(cls, path, animation=None):
        path = Path(path)
        require(path.is_file() and path.stat().st_size <= LIMIT, 'Missing file or input exceeds 64 MiB')
        if path.suffix.lower() == '.json':
            require(animation is None, 'Animation id applies only to .lottie')
            return cls(load_json(path.read_bytes()))
        require(path.suffix.lower() == '.lottie', 'Expected .json or .lottie')
        with zipfile.ZipFile(path) as z:
            items = z.infolist()
            require(len(items) <= 2048 and sum(i.file_size for i in items) <= LIMIT, 'Archive exceeds limits')
            entries = {}
            for item in items:
                name = item.filename
                require(name not in entries and '..' not in PurePosixPath(name).parts and
                        not name.startswith('/') and '\\' not in name and ':' not in name, 'Unsafe or duplicate zip name')
                entries[name] = z.read(item)
        manifest = load_json(entries['manifest.json'])
        ids = [a['id'] for a in manifest['animations']]
        require(len(set(ids)) == len(ids) and ids, 'Invalid animation ids')
        if animation is None and len(ids) == 1:
            animation = ids[0]
        require(animation in ids, 'Specify --id from ' + str(ids[:12])[:280])
        paths = [f'{folder}/{animation}.json' for folder in ('animations', 'a')]
        hits = [name for name in paths if name in entries]
        require(len(hits) == 1, 'Missing or ambiguous animation JSON')
        return cls(load_json(entries[hits[0]]), entries, hits[0])

    def encode(self, path):
        validate(self.data)
        raw = dump(self.data).encode()
        suffix = Path(path).suffix.lower()
        if suffix == '.json':
            return raw
        require(suffix == '.lottie', 'Output should be .json or .lottie')
        if self.entries is None:
            aid = re.sub('[^A-Za-z0-9_-]', '_', Path(path).stem) or 'animation'
            manifest = {'version': '1.0', 'animations': [{'id': aid}]}
            entries = {'manifest.json': dump(manifest).encode(), f'animations/{aid}.json': raw}
        else:
            entries = {**self.entries, self.member: raw}
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            for name, value in entries.items():
                z.writestr(zipfile.ZipInfo(name), value, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        return buf.getvalue()

    def save(self, path):
        return write_new(path, self.encode(path))
