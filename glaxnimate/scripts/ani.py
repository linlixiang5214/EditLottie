#!/usr/bin/env python3
"""GenerateAni command line. No network or third-party Python libraries."""
import sys
sys.dont_write_bytecode = True
import argparse
from pathlib import Path
from motion import apply, PROFILES
from project import dump, load_json, brief, Project, require, contract, matching_timing, write_new
from templates import create, TEMPLATES
import preview


def save(project, path, player=None, ops=None):
    outputs = [Path(path)]
    if player:
        outputs.append(Path(player))
        require(outputs[-1].suffix.lower()=='.html','Preview filename must end with .html')
    require(len(set(p.resolve() for p in outputs))==len(outputs),'Use separate paths')
    for p in outputs:
        require(not p.exists(), 'Already exists, choose a new name: '+str(p))
    if ops is not None:
        effects = apply(project.data,ops)
    page = preview.html(project.data) if player else None
    result = project.save(path)
    if ops is not None:
        result['ops'] = effects
    if player:
        result['preview'] = write_new(player,page)['file']
    return result


def create_or_edit(path,source=None,template=None,ops=None,player=None,accent=None,aid=None,verify=False):
    require(bool(source) != bool(template),'Choose source or template')
    if template:
        require(not aid and template in TEMPLATES,'Invalid template or animation id')
        project = Project(create(template,accent))
    else:
        require(not accent,'Use color/to for existing artwork')
        project = Project.read(source,aid)
    result = save(project,path,player,ops)
    if verify:
        result['check'] = check_files(path,source,aid)
    return result


def check(project,baseline=None):
    d = project.data
    result = {'structure':'ok','layers':len(d['layers']),'markers':len(d.get('markers',[]))}
    if baseline:
        contract(baseline.data,d)
        result['timingAndMarkers']='unchanged'
        if baseline.entries is not None and project.entries is not None:
            require(baseline.member==project.member and set(baseline.entries)==set(project.entries)
                    and all(project.entries[k]==v for k,v in baseline.entries.items() if k!=baseline.member),
                    'Other archive entries changed')
            result['otherEntries']='unchanged'
    return result


def check_files(path, against=None, aid=None):
    # Reopen the saved output. Only dotLottie containers take an animation id.
    if aid is not None:
        require(any(Path(f).suffix.lower()=='.lottie' for f in (path,against) if f),
                'Animation id applies only to .lottie')
    def read(file):
        return Project.read(file, aid if Path(file).suffix.lower()=='.lottie' else None)
    return check(read(path), read(against) if against else None)


def args():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='action',required=True)
    commands.add_parser('doctor',help='Report installed capabilities')
    for action,helptext in [
            ('info','Compact index or selected layers'), ('check','Check structure and optionally compare to original'),
            ('new','Generate from template'), ('svg','Import a static layered SVG via Glaxnimate'), ('edit','Add motion or recolor'),
            ('convert','Extract JSON or package .lottie'), ('restore','Reinsert edited JSON into original container'),
            ('preview','Standalone offline HTML player'), ('sheet','Native PNG contact sheet or single frame'),
            ('seam','Compare frame deltas before, across and after a join')]:
        c = commands.add_parser(action,help=helptext)
        if action == 'new':
            c.add_argument('template',choices=sorted(TEMPLATES))
            c.add_argument('--accent',help='#RRGGBB')
        else:
            c.add_argument('source',type=Path)
            if action!='svg':
                c.add_argument('--id',help='Animation id for multi-animation dotLottie')
        if action=='svg':
            c.add_argument('--fps',type=int,default=30)
            c.add_argument('--frames',type=int,default=120)
        if action=='info':
            c.add_argument('--layer',action='append',help='Integer ind or unique name. Repeat for up to 32 layers.')
            c.add_argument('--offset',type=int,default=0)
        elif action=='check':
            c.add_argument('--against',type=Path)
        elif action in ('sheet','seam'):
            c.add_argument('--on',help='Marker name')
            if action=='sheet':
                c.add_argument('--frames',help='Comma-separated integer frames')
            else:
                c.add_argument('--into',help='Destination marker. Defaults to --on.')
        elif action=='restore':
            c.add_argument('edited',type=Path,help='Edited JSON, same dimensions and timing')
        if action not in ('info','check','seam'):
            c.add_argument('-o','--out',required=True,type=Path)
        if action in ('new','edit','svg','convert','restore'):
            c.add_argument('--preview',type=Path,help='Also write offline .html')
        if action in ('new','edit','svg'):
            c.add_argument('--check',action='store_true',help='Reopen and validate output. For edits, compare to source.')
            g = c.add_mutually_exclusive_group(required=action=='edit')
            g.add_argument('--ops',help='JSON operation array')
            g.add_argument('--plan',type=Path,help='Read JSON operation array from file')
    return p.parse_args()


def run(a):
    act = a.action
    if act=='doctor':
        return {'python':sys.version.split()[0],'glaxnimate':preview.glax(),
                'offlinePlayer':(preview.ASSETS/'lottie_light.min.js').exists(),
                'templates':list(TEMPLATES),'moves':list(PROFILES)+['custom']}
    if act in ('new','edit','svg'):
        raw = a.plan.read_bytes() if a.plan else a.ops
        ops = load_json(raw) if raw is not None else None
        if act=='svg':
            from svg_import import import_svg
            result = save(import_svg(a.source,a.fps,a.frames),a.out,a.preview,ops)
            if a.check:
                result['check'] = check_files(a.out)
            return result
        return create_or_edit(a.out, getattr(a,'source',None),getattr(a,'template',None),
                              ops,a.preview,getattr(a,'accent',None),getattr(a,'id',None),verify=a.check)
    if act=='check':
        return check_files(a.source,a.against,a.id)
    p = Project.read(a.source,a.id)
    if act=='info':
        layers = [int(v) if v.lstrip('-').isdigit() else v for v in a.layer or []]
        layer = layers[0] if len(layers)==1 else layers or None
        return brief(p.data,layer,a.offset)
    if act=='preview':
        require(a.out.suffix.lower()=='.html','Use .html')
        return write_new(a.out,preview.html(p.data))
    if act=='sheet':
        require(a.out.suffix.lower()=='.png' and not (a.on and a.frames),'Use .png, choose --frames or --on')
        return preview.sheet(p.data,a.out,a.on,[int(t) for t in a.frames.split(',')] if a.frames else None)
    if act=='seam':
        return preview.seam(p.data,a.on,a.into)
    if act=='restore':
        require(a.edited.suffix.lower()=='.json','Expected edited .json')
        new = Project.read(a.edited).data
        matching_timing(p.data,new)
        if 'markers' in p.data:
            new['markers'] = p.data['markers']
        else:
            new.pop('markers',None)
        p.data = new
    return save(p,a.out,a.preview)


if __name__=='__main__':
    try:
        print(dump(run(args())))
    except Exception as exc:
        print(dump({'error':type(exc).__name__,'detail':str(exc)[:300]}),file=sys.stderr)
        sys.exit(1)
