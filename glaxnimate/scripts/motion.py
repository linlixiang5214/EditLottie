"""Sparse keyframe generation. New motion is composed above the existing transform."""
import re
from project import require, window, number, selection, walk, validate


def color(value):
    require(isinstance(value, str) and re.fullmatch('#[0-9a-fA-F]{6}', value), 'Use #RRGGBB')
    return [round(int(value[i:i+2], 16)/255, 6) for i in (1,3,5)] + [1]


def hex_color(rgb):
    return '#' + ''.join('%02x' % max(0, min(255, round(x*255))) for x in rgb[:3])


def static(v):
    return {'a': 0, 'k': v}


CURVES = {'smooth': (.37,0,.63,1), 'linear': (.33,.33,.67,.67),
          'out': (.17,.8,.35,1), 'in': (.55,0,.85,.3), 'soft': (.42,0,.58,1)}


def keys(pairs, ease='smooth'):
    require(ease in CURVES, 'Unknown easing')
    ox, oy, ix, iy = CURVES[ease]
    result = []
    for t, v in pairs:
        v = v if isinstance(v, list) else [v]
        frame = {'t': round(t, 5), 's': v}
        if result:
            prev = result[-1]
            require(prev['t'] < frame['t'], 'Keys must ascend')
            prev.update(e=v, o={'x':[ox], 'y':[oy]}, i={'x':[ix], 'y':[iy]})
        result.append(frame)
    return {'a': 1, 'k': result}


def transform(pos, anchor=None):
    return {k: static(v) for k,v in [('a',anchor or [0,0,0]), ('p',pos), ('r',0),
                                     ('s',[100,100,100]), ('o',100)]}


def paint(d, op):
    require(set(op) <= {'layer','color','to'}, 'Unknown paint option')
    old, new = hex_color(color(op['color'])), color(op['to'])
    scope = selection(d, op['layer']) if 'layer' in op else d['layers']
    count = 0
    for layer in scope:
        for item in walk(layer.get('shapes', [])):
            if item.get('ty') not in ('fl','st'):
                continue
            prop = item['c']
            if prop.get('a') or 'x' in prop or hex_color(prop['k']) != old:
                continue
            prop['k'] = new[:3] + prop['k'][3:]
            count += 1
    require(count, 'No static fill or stroke matched ' + old)
    return {'painted':count}


# Each profile has a neutral start and end, including anticipation and damping.
PROFILES = {
    'float': ('y', 8, [(0,0),(.25,-1),(.75,1),(1,0)]),
    'drift': ('x', 10, [(0,0),(.25,1),(.75,-1),(1,0)]),
    'sway': ('r', 9, [(0,0),(.25,1),(.75,-1),(1,0)]),
    'wave': ('r', 16, [(0,0),(.12,-.22),(.29,1),(.50,-.72),(.69,.82),(.87,-.15),(1,0)]),
    'nod': ('r', 8, [(0,0),(.15,-.22),(.43,1),(.73,-.12),(1,0)]),
    'bounce': ('y', 24, [(0,0),(.09,.12),(.37,-1),(.66,0),(.81,-.18),(.93,0),(1,0)]),
    'breathe': ('sy', 3, [(0,0),(.42,1),(.90,0),(1,0)]),
    'blink': ('sy', -92, [(0,0),(.39,0),(.48,1),(.53,1),(.65,0),(1,0)]),
    'pulse': ('s', 8, [0,1,0]),
    'pop': ('s', 17, [(0,0),(.16,-.28),(.42,1),(.64,-.19),(.83,.06),(1,0)]),
    'spin': ('r', 360, [0,1])
}


def samples(op):
    move = op['move']
    if move == 'custom':
        axis = op['axis']
        profile = op['keys']
        require(axis in ('x','y','r','s','sx','sy') and isinstance(profile,list) and 2 <= len(profile) <= 128,
                'custom expects x/y/r/s/sx/sy and 2–128 [progress,offset] pairs')
        require(all(isinstance(p,list) and len(p)==2 and all(number(v) for v in p) for p in profile),
                'Invalid custom keys')
        require(profile[0] == [0,0] and profile[-1] == [1,0], 'Custom offsets must start [0,0] and end [1,0]')
        default = 1
    else:
        require(move in PROFILES, 'Unknown move. Try ' + ', '.join(PROFILES))
        axis, default, profile = PROFILES[move]
        if number(profile[0]):
            profile = [(i/(len(profile)-1), v) for i,v in enumerate(profile)]
    cycles = op.get('cycles', 1)
    amp = op.get('amp', default)
    require(type(cycles) is int and 1 <= cycles <= 64 and number(amp) and abs(amp) <= 10000,
            'Use 1–64 cycles and finite amp within ±10000')
    if move == 'spin':
        require(amp % 360 == 0, 'spin requires a whole number of turns')
    points = [((i+t)/cycles, (v + (i if move=='spin' else 0))*amp)
              for i in range(cycles) for t,v in profile[:-1]]
    points.append((1, cycles*amp if move=='spin' else 0))
    return axis, points


def apply_move(d, op):
    allowed = {'move','layer','on','amp','cycles','ease','pivot'}
    if op['move'] == 'custom':
        allowed.update(('axis','keys'))
    require(not set(op)-allowed, 'Unknown options ' + str(sorted(set(op)-allowed))[:120])
    layers = selection(d, op['layer'])
    parent = layers[0].get('parent')
    require(all(l.get('parent') == parent and not l.get('ddd') and 'ind' in l for l in layers),
            'Select indexed 2D siblings with the same parent')
    require(any('ind' in l for l in d['layers']), 'No layer indices')
    start, end = window(d, op.get('on'))
    require(all(l.get('op',end)>start and l.get('ip',start)<end for l in layers), 'Layer outside selected interval')
    axis, points = samples(op)
    pivot = op.get('pivot')
    if pivot is None and axis in ('x','y'):
        pivot = [0,0]
    if pivot is None and len(layers)==1:
        p = layers[0]['ks']['p']
        if not p.get('a') and not p.get('s') and 'x' not in p:
            pivot = p['k'][:2]
    require(isinstance(pivot,list) and len(pivot)==2 and all(number(v) for v in pivot),
            'Provide pivot [x,y] in parent coordinates')
    x,y = pivot
    ks = transform([x,y,0], [x,y,0])
    field = {'x':'p','y':'p','r':'r','s':'s','sx':'s','sy':'s'}[axis]
    pairs = []
    for t,v in points:
        v = round(v,5)
        if axis in ('s','sx','sy'):
            require(v>-100, 'Scale would collapse or invert')
        value = {'x':[x+v,y,0], 'y':[x,y+v,0], 'r':v, 's':[100+v,100+v,100],
                 'sx':[100+v,100,100], 'sy':[100,100+v,100]}[axis]
        pairs.append((start+t*(end-start),value))
    ks[field] = keys(pairs, op.get('ease', 'linear' if op['move']=='spin' else 'smooth'))
    index = max(l.get('ind',0) for l in d['layers']) + 1
    controller = {'ty':3, 'ind':index, 'nm':'ani • '+op['move'], 'ks':ks, 'ddd':0, 'st':0,
                  'sr':1, 'ip':d['ip'], 'op':d['op']}
    if parent is not None:
        controller['parent'] = parent
    for layer in layers:
        layer['parent'] = index
    # Append so that existing matte/target neighbours and indices do not change.
    d['layers'].append(controller)
    return {'controller':index, 'keys':len(pairs)}


def apply(d, ops):
    require(isinstance(ops,list) and 1 <= len(ops) <= 64, 'Supply 1–64 operations as an array')
    result = []
    for op in ops:
        require(isinstance(op,dict), 'Expected an object per operation')
        result.append(paint(d,op) if 'color' in op else apply_move(d,op))
    validate(d)
    return result
