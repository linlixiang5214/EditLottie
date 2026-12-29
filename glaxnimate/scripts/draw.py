"""Small 2D authoring API. Coordinates are in design pixels. Draw back to front."""
import math
import re
from motion import color, static, transform, keys
from project import require, Project, selection


def group(name, geometry, fill=None, stroke=None, width=2, alpha=100):
    parts = [geometry]
    if stroke:
        parts.append({'ty':'st','nm':'outline','c':static(color(stroke)),'o':static(alpha),
                      'w':static(width),'lc':2,'lj':2,'ml':4})
    if fill:
        parts.append({'ty':'fl','nm':'fill','c':static(color(fill)),'o':static(alpha),'r':1})
    parts.append({'ty':'tr', **transform([0,0], [0,0]), 'sk':static(0),'sa':static(0)})
    return {'ty':'gr','nm':name,'it':parts}


def oval(x,y,rx,ry,fill=None,stroke=None,width=2,alpha=100):
    return group('oval',{'ty':'el','d':1,'p':static([x,y]),'s':static([rx*2,ry*2])},
                 fill,stroke,width,alpha)


def rect(x,y,w,h,r,fill=None,stroke=None,width=2,alpha=100):
    return group('box',{'ty':'rc','d':1,'p':static([x,y]),'s':static([w,h]),'r':static(r)},
                 fill,stroke,width,alpha)


def bezier(data):
    # One contour, absolute, one explicit command per segment.
    pattern = r'[MLCQZ]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?'
    require(not re.sub(pattern, '', data).strip(' ,\t\n\r'), 'Expected absolute M/L/C/Q/Z commands')
    parts = re.findall(pattern,data)
    require(parts and parts[0]=='M', 'Path must start with M')
    v, ins, outs = [], [], []
    closed = parts[-1]=='Z'
    i = 0
    while i < len(parts):
        cmd = parts[i]
        require(cmd in ('M','L','C','Q','Z') and (cmd!='M' or i==0), 'One contour with explicit commands only')
        if cmd == 'Z':
            require(i == len(parts)-1, 'Z must be last')
            break
        count = {'M':2,'L':2,'C':6,'Q':4}[cmd]
        raw = [float(a) for a in parts[i+1:i+count+1]]
        require(len(raw)==count, 'Missing path coordinates')
        i += count + 1
        dest = raw[-2:]
        incoming = [0,0]
        if cmd in ('C','Q'):
            factor = 2/3 if cmd=='Q' else 1
            outs[-1] = [round((raw[j]-v[-1][j])*factor,4) for j in (0,1)]
            incoming = [round((raw[j-4]-dest[j])*factor,4) for j in (0,1)]
        v.append(dest)
        ins.append(incoming)
        outs.append([0,0])
    if closed and len(v)>2 and v[0]==v[-1]:
        ins[0] = ins.pop()
        v.pop()
        outs.pop()
    require(len(v)>=2, 'Empty path')
    return {'i':ins,'o':outs,'v':v,'c':closed}


def path(data,fill=None,stroke=None,width=2,alpha=100):
    return group('path',{'ty':'sh','ks':static(bezier(data))},fill,stroke,width,alpha)


def star(x,y,r,fill,aspect=.83):
    pieces = []
    for i in range(8):
        theta = i*math.pi/4
        radius = r if i%2==0 else r*.31
        pieces.append(('L' if i else 'M') + '%.2f %.2f'%(x+math.cos(theta)*radius*aspect,y+math.sin(theta)*radius))
    return path(' '.join(pieces)+' Z',fill)


class Scene:
    def __init__(self,name,width=512,height=512,frames=120,fps=30):
        self.d = {'v':'5.7.4','nm':name,'fr':fps,'w':width,'h':height,'ip':0,'op':frames,
                  'ddd':0,'assets':[],'layers':[],'markers':[]}

    def layer(self,name,*shapes,pivot=(0,0),parent=None):
        idx = len(self.d['layers'])+1
        pt = list(pivot) + [0]
        layer = {'ty':4 if shapes else 3,'ind':idx,'nm':name,'ddd':0,'sr':1,'st':0,
                 'ip':0,'op':self.d['op'],'ks':transform(pt,pt)}
        if shapes:
            layer['shapes'] = list(reversed(shapes))
        if parent is not None:
            layer['parent'] = parent
        self.d['layers'].insert(0,layer)
        return idx

    def track(self,layer,channel,pairs,ease='smooth'):
        item = selection(self.d,layer)[0]
        require(channel in ('r','p','s','o'), 'Use r, p, s or o')
        anchor = item['ks']['a']['k']
        values = []
        for t,value in pairs:
            if channel=='p':  # displacement in design pixels
                value = [anchor[0]+value[0],anchor[1]+value[1],0]
            if channel=='s':
                value = [*value,100] if isinstance(value,(list,tuple)) else [value,value,100]
            values.append((t,value))
        item['ks'][channel] = keys(values,ease)
        return self

    def marker(self,name,start,duration):
        self.d['markers'].append({'cm':name,'tm':start,'dr':duration})

    def save(self,path):
        return Project(self.d).save(path)
