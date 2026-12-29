#!/usr/bin/env python3
"""Optional local, newline-delimited MCP stdio server. No network listener."""
import sys
sys.dont_write_bytecode = True
import argparse
from pathlib import Path
from ani import check_files, create_or_edit
from project import Project, brief, dump, load_json, require, write_new
from templates import TEMPLATES
from motion import PROFILES
import preview

VERSIONS = ('2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05')
STR = {'type':'string'}
INT = {'type':'integer'}
INPUT = {'source':STR, 'id':STR}


def tool(name,desc,props,required):
    return {'name':name, 'description':desc, 'inputSchema':{
        'type':'object', 'properties':props,'required':required,'additionalProperties':False}}


TOOLS = [
    tool('ani_info','Size, markers [name,start,duration], 32 top-level [ind,name] or layer details.',
         {**INPUT,'offset':INT,'layer':{'type':['integer','string','array'],
          'items':{'type':['integer','string']},'minItems':1,'maxItems':32}},['source']),
    tool('ani_build','Template or source → .json/.lottie, .html preview, optional check against source. '
         'ops [{"layer":3,"move":"wave","amp":8,"pivot":[40,70]},'
         '{"color":"#ff9955","to":"#ffcc22"}]. '+','.join(PROFILES)+',custom. '
         'on marker or [start,end], amp in °/px/%, cycles repeat.',
         {**INPUT,'template':{'enum':list(TEMPLATES)},'out':STR,'preview':STR,'accent':STR,'check':{'type':'boolean'},
          'ops':{'type':'array','items':{'type':'object'},'maxItems':64}},['out']),
    tool('ani_review','Check, preview .html, sheet .png or seam (on→into).',
         {**INPUT,'mode':{'enum':['check','preview','sheet','seam']},'against':STR,'out':STR,
          'on':STR,'into':STR,'frames':{'type':'array','items':INT,'maxItems':16}},['source','mode'])
]


def local(root,arg,suffixes=('.json','.lottie')):
    require(type(arg) is str and len(arg)<=1024 and arg, 'Use a relative filename')
    name = Path(arg)
    require(not name.is_absolute() and not name.drive and '..' not in name.parts, 'Use a path under --root')
    path = (root/name).resolve()
    require(root in path.parents and path.suffix.lower() in suffixes, 'Outside root or incorrect file type')
    return path


def invoke(root,name,a):
    schema = next(t['inputSchema'] for t in TOOLS if t['name']==name)
    require(isinstance(a,dict) and set(schema['required'])<=a.keys()<=schema['properties'].keys(),'Invalid arguments')
    for key,value in a.items():
        spec = schema['properties'][key]
        if 'enum' in spec:
            require(value in spec['enum'],'Invalid '+key)
        else:
            types = spec['type'] if isinstance(spec['type'],list) else [spec['type']]
            require(any(type(value)=={'string':str,'integer':int,'array':list,'boolean':bool}[t] for t in types),'Invalid '+key)
    src = local(root,a['source']) if 'source' in a else None
    aid = a.get('id')
    if name=='ani_build':
        out = local(root,a['out'])
        player = local(root,a['preview'],('.html',)) if 'preview' in a else None
        res = create_or_edit(out,src,a.get('template'),a.get('ops'),player,a.get('accent'),aid,
                             verify=a.get('check',False))
    else:
        if name=='ani_info':
            return brief(Project.read(src,aid).data,a.get('layer'),a.get('offset',0))
        mode = a['mode']
        allowed = {'check':{'against'},'preview':{'out'},'seam':{'on','into'},'sheet':{'out','on','frames'}}
        require(set(a)<=allowed[mode]|{'source','mode','id'},'Unexpected argument for '+mode)
        if mode=='check':
            old = local(root,a['against']) if 'against' in a else None
            return check_files(src,old,aid)
        p = Project.read(src,aid)
        if mode=='seam':
            return preview.seam(p.data,a.get('on'),a.get('into'))
        if mode=='sheet':
            require(not ('frames' in a and 'on' in a),'Use on or frames')
            res = preview.sheet(p.data,local(root,a['out'],('.png',)),a.get('on'),a.get('frames'))
        if mode=='preview':
            res = write_new(local(root,a['out'],('.html',)),preview.html(p.data))
    for k in ('file','preview'):
        if k in res:
            res[k] = str(Path(res[k]).relative_to(root))
    return res


def handle(root,msg):
    if not isinstance(msg,dict) or msg.get('jsonrpc')!='2.0' or not isinstance(msg.get('method'),str):
        return {'error':{'code':-32600,'message':'Invalid Request'}}
    if 'id' not in msg:
        return None
    params = msg.get('params',{})
    if not isinstance(params,dict):
        return {'error':{'code':-32602,'message':'Expected object parameters'}}
    method = msg['method']
    if method=='initialize':
        version = params.get('protocolVersion')
        result = {'protocolVersion':version if version in VERSIONS else VERSIONS[0],
                  'serverInfo':{'name':'generateani','version':'1.0.0'},
                  'capabilities':{'tools':{'listChanged':False}},
                  'instructions':'Paths are relative to the configured animation directory. Outputs must be new files.'}
    elif method=='ping':
        result = {}
    elif method=='tools/list':
        result = {'tools':TOOLS}
    elif method=='tools/call':
        name = params.get('name')
        if name not in [t['name'] for t in TOOLS]:
            return {'error':{'code':-32602,'message':'Unknown tool'}}
        try:
            response = invoke(root,name,params.get('arguments',{}))
            result = {'content':[{'type':'text','text':dump(response)}]}
        except Exception as exc:
            result = {'isError':True,'content':[{'type':'text','text':str(exc).replace(str(root)+'/','')[:250]}]}
    else:
        return {'error':{'code':-32601,'message':'Method not found'}}
    return {'result':result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True,type=Path)
    root = parser.parse_args().root.resolve(strict=True)
    if not root.is_dir() or root.parent==root:
        parser.error('Choose an existing project folder')
    for line in sys.stdin.buffer:
        req_id = None
        try:
            msg = load_json(line)
            req_id = msg.get('id') if isinstance(msg,dict) else None
            answer = handle(root,msg)
            if answer is None:
                continue
        except (ValueError,RecursionError):
            answer = {'error':{'code':-32700,'message':'Parse error'}}
        except Exception:
            answer = {'error':{'code':-32603,'message':'Internal error'}}
        sys.stdout.buffer.write((dump({'jsonrpc':'2.0','id':req_id,**answer})+'\n').encode())
        sys.stdout.buffer.flush()


if __name__=='__main__':
    main()
