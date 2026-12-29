"""Import static, named SVG parts through the local Glaxnimate converter."""
from copy import deepcopy
import os
from pathlib import Path
import re
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from project import Project, require, walk
from preview import glax


def checked_svg(path):
    path = Path(path)
    require(path.suffix.lower()=='.svg' and path.stat().st_size<=8*1024*1024,'Expected static SVG up to 8 MiB')
    text = path.read_text('utf-8-sig')
    require(not re.search(r'<!DOCTYPE|<!ENTITY|<\?xml-stylesheet|@import',text,re.I),
            'Remove XML declarations for external resources')
    root = ET.fromstring(text)
    allowed = {'svg','g','circle','ellipse','rect','line','path','polygon','polyline',
               'title','desc','defs','linearGradient','radialGradient','stop'}
    require(root.tag.split('}')[-1]=='svg','Expected SVG root')
    for el in root.iter():
        name = el.tag.split('}')[-1]
        require(name in allowed, 'Unsupported SVG element '+name[:60]+'. Expand to static shapes first.')
        for key,value in el.attrib.items():
            key = key.split('}')[-1].lower()
            require(not key.startswith('on') and key not in ('href','src','base'), 'Remove links and event attributes')
            value = re.sub(r'url\(\s*#[\w.-]+\s*\)','',value,flags=re.I)
            require(not re.search(r'url\s*\(|javascript:|@import|\\',value,re.I),'Only inline shapes and paint allowed')
    return text


def split_parts(d):
    layers = d['layers']
    require(layers and all(l.get('ty')==4 and 'parent' not in l and not l.get('masksProperties')
                           and not l.get('hasMask') and not l.get('tt') for l in layers),
            'Expected static shape layers without masks or parents')
    if len(layers)!=1:
        return
    layer = layers[0]
    shapes = layer.get('shapes',[])
    require(shapes,'Glaxnimate returned no shapes')
    if not all(g.get('ty')=='gr' for g in shapes):
        return
    require(layer['ks']['o'].get('k')==100 or len(shapes)==1,'Group opacity would change. Expand in SVG first.')
    base = {k:v for k,v in layer.items() if k!='shapes'}
    d['layers'] = [dict(deepcopy(base),ind=i,nm=g.get('nm') or 'part-'+str(i),shapes=[g])
                   for i,g in enumerate(shapes,1)]


def import_svg(path,fps=30,frames=120):
    require(1<=fps<=240 and 1<=frames<=100000, 'Use 1–240 fps, 1–100000 frames')
    source = checked_svg(path)
    exe = glax()
    require(exe,'Install Glaxnimate or set GLAXNIMATE_BIN')
    with tempfile.TemporaryDirectory(prefix='generateani-svg-') as tmp:
        origin = Path(tmp)/'art.svg'
        out = Path(tmp)/'art.json'
        origin.write_text(source,'utf8')
        env = dict(os.environ,QT_QPA_PLATFORM=os.environ.get('QT_QPA_PLATFORM','offscreen'))
        r = subprocess.run([exe,str(origin),'--export',str(out)],cwd=tmp,env=env,
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=40)
        require(r.returncode==0 and out.is_file(),'SVG conversion failed: '+r.stderr.decode(errors='replace')[-180:])
        d = Project.read(out).data
    require(not any(o.get('a')==1 and 'k' in o for o in walk(d)), 'Expected static SVG artwork')
    split_parts(d)
    for obj in walk(d):
        if re.fullmatch(r'\{[0-9a-fA-F-]{36}\}',str(obj.get('mn',''))):
            obj.pop('mn')
    d.update(nm=Path(path).stem,ip=0,op=frames,fr=fps,markers=[{'cm':'loop','tm':0,'dr':frames}])
    for l in d['layers']:
        l.update(ip=0,op=frames,st=0)
    return Project(d)
