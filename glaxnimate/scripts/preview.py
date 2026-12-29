"""Offline lottie-web light preview and native Glaxnimate frame diagnostics."""
import base64
import concurrent.futures
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zlib
from project import dump, require, write_new, window, walk

ASSETS = Path(__file__).resolve().parent.parent/'assets'


def self_contained(d):
    require(not any(a.get('p') and not str(a['p']).startswith('data:') for a in d.get('assets', [])),
            'Preview requires self-contained assets. Embed images first.')
    require(not any(f.get('fPath') for f in d.get('fonts', {}).get('list', [])), 'External fonts unsupported')


def html(d):
    self_contained(d)
    require(not any(isinstance(o.get('x'),str) and 'k' in o for o in walk(d)), 'Light preview does not run expressions')
    page = (ASSETS/'player.html').read_text('utf8')
    license_text = (ASSETS/'lottie-web-LICENSE.md').read_text('utf8')
    player = (ASSETS/'lottie_light.min.js').read_text('utf8')
    raw = base64.b64encode(dump(d).encode()).decode('ascii')
    return page.replace('__LICENSE__',license_text).replace('__LOTTIE__',player).replace('__DATA__',raw).encode()


def glax():
    for exe in (os.environ.get('GLAXNIMATE_BIN'),shutil.which('glaxnimate'),
                '/Applications/glaxnimate.app/Contents/MacOS/glaxnimate',
                r'C:\Program Files\Glaxnimate\bin\glaxnimate.exe'):
        if exe and Path(exe).is_file() and os.access(exe,os.X_OK):
            return str(Path(exe).resolve())
    return None


def chunk(kind, data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))


def png(rows):
    head = struct.pack('>IIBBBBB',len(rows[0])//4,len(rows),8,6,0,0,0)
    data = b''.join(b'\x00'+row for row in rows)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',head)+chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b'')


def read_rows(path):
    # Glaxnimate's Qt PNG writer emits 8-bit RGBA with adaptive row filters.
    raw = path.read_bytes()
    require(raw[:8]==b'\x89PNG\r\n\x1a\n','Expected native PNG')
    width,height,depth,kind,_,_,interlace = struct.unpack_from('>IIBBBBB',raw,16)
    require(depth==8 and kind in (2,6) and interlace==0, 'Unsupported PNG format')
    pos = 8
    data = bytearray()
    while pos+8 < len(raw):
        size,tag = struct.unpack_from('>I4s',raw,pos)
        if tag==b'IDAT':
            data.extend(raw[pos+8:pos+8+size])
        pos += size+12
    raw = zlib.decompress(data)
    step = 4 if kind==6 else 3
    stride = width*step
    prev = bytes(stride)
    rows = []
    for y in range(height):
        start = y*(stride+1)
        mode = raw[start]
        row = bytearray(raw[start+1:start+1+stride])
        require(mode<=4, 'Invalid PNG row')
        if mode:
            for i in range(stride):
                a = row[i-step] if i>=step else 0
                b = prev[i]
                if mode==4:
                    c = prev[i-step] if i>=step else 0
                    pa,pb,pc = abs(b-c),abs(a-c),abs(a+b-2*c)
                    add = a if pa<=pb and pa<=pc else b if pb<=pc else c
                else:
                    add = a if mode==1 else b if mode==2 else (a+b)//2
                row[i] = (row[i]+add)&255
        prev = row
        if step==3:
            row = b''.join(row[i:i+3]+b'\xff' for i in range(0,stride,3))
        rows.append(row)
    return rows


def render(d,frames):
    self_contained(d)
    exe = glax()
    require(exe,'Glaxnimate missing. Set GLAXNIMATE_BIN or use preview.')
    require(isinstance(frames, list) and 0 < len(frames) <= 16 and all(type(f) is int and d['ip']<=f<d['op'] for f in frames),
            'Select 1–16 integer frames within [ip,op)')
    require(d['w']*d['h']*len(frames) <= 20000000 and max(d['w'],d['h'])<=4096, 'Reduce frame count or dimensions')
    with tempfile.TemporaryDirectory(prefix='generateani-') as folder:
        src = Path(folder)/'animation.json'
        src.write_text(dump(d),'utf8')
        def render_one(t):
            path = Path(folder)/f'f{t}.png'
            env = dict(os.environ,QT_QPA_PLATFORM=os.environ.get('QT_QPA_PLATFORM','offscreen'))
            res = subprocess.run([exe,str(src),'--render',str(path),'--frame',str(t)],timeout=40,
                                 cwd=folder,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            require(res.returncode==0 and path.exists(), 'Glaxnimate render failed: '+res.stderr.decode(errors='replace')[-250:])
            return path
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            paths = list(pool.map(render_one,sorted(set(frames))))
        mapping = {int(p.stem[1:]):read_rows(p) for p in paths}
        return [mapping[t] for t in frames]


def thumbnail(rows,size=224):
    h,w = len(rows),len(rows[0])//4
    scale = size/max(w,h)
    W,H = max(1,round(w*scale)),max(1,round(h*scale))
    # Area sampling for downscaled previews, composited onto a pale matte.
    result = []
    for y in range(H):
        sub = rows[round(y*h/H):max(round(y*h/H)+1,round((y+1)*h/H))]
        if not sub:
            sub = rows[-1:]
        line = bytearray()
        for x in range(W):
            a = min(w-1,round(x*w/W))*4
            b = max(a+4,round((x+1)*w/W)*4)
            sample = b''.join(row[a:b] for row in sub)
            alpha = sample[3::4]
            n = len(alpha)*255
            bg = n-sum(alpha)
            for c,base in enumerate((223,239,240)):
                line.append((sum(v*k for v,k in zip(sample[c::4],alpha))+bg*base)//n)
            line.append(255)
        result.append(line)
    return result


def sheet(d,path,on=None,frames=None):
    start,end = window(d,on)
    if frames is None:
        first,last = math.ceil(start),math.ceil(end)-1
        require(first<=last, 'Selected range has no integer frames')
        frames = sorted({round(first+(last-first)*i/7) for i in range(8)})
    images = render(d,frames)
    if len(images)==1:
        output = images[0]
    else:
        tiles = [thumbnail(img) for img in images]
        cols = min(len(tiles),4)
        width = len(tiles[0][0])
        gap = bytes((255,255,255,255))*6
        white = gap*((width//4+5)//6)
        output = []
        for index in range(0,len(tiles),cols):
            group = tiles[index:index+cols]
            if output:
                output.extend([b'\xff' * (cols*width+(cols-1)*len(gap))]*6)
            for r in range(len(tiles[0])):
                output.append(gap.join([tile[r] for tile in group]+[white[:width]]*(cols-len(group))))
    return {**write_new(path,png(output)),'frames':frames,
            'blank':[t for t,rows in zip(frames,images) if not any(any(row[3::4]) for row in rows)]}


def difference(a,b):
    total = 0
    for row,other in zip(a,b):
        if row==other:
            continue
        for i in range(0,len(row),4):
            aa,ba = row[i+3],other[i+3]
            if aa or ba:
                total += abs(aa-ba)*255 + sum(abs(row[i+j]*aa-other[i+j]*ba) for j in range(3))
    return total*100/(len(a)*len(a[0])*255**2)


def seam(d,on=None,into=None):
    start,end = window(d,on)
    target,stop = window(d,into if into is not None else on)
    left,right = math.ceil(end)-1,math.ceil(target)
    require(start<=left-1 and right+1<stop,'Need two samples on each side of seam')
    frames = [left-1,left,right,right+1]
    a,b,c,e = render(d,frames)
    before,jump,after = difference(a,b),difference(b,c),difference(c,e)
    return {'frames':frames,'pixelDeltaPct':[round(x,5) for x in (before,jump,after)],
            'reviewJump':jump>max(.02, 3*max(before,after)),
            'blankPair':not any(any(row[3::4]) for img in (b,c) for row in img)}
