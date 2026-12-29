"""Run from the kit root with python3 -B -m unittest discover -s tests."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1]/'glaxnimate'/'scripts'
sys.path.insert(0,str(SCRIPTS))
from ani import check, create_or_edit
from draw import Scene, bezier, oval
from motion import apply, PROFILES
from project import Project, dump, validate, brief, selection
from templates import create, TEMPLATES
import preview
import server


class AnimationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def cli(self,*args,success=True):
        run = subprocess.run([sys.executable,str(SCRIPTS/'ani.py'),*args],cwd=self.root,
                             capture_output=True,timeout=45)
        self.assertEqual(run.returncode==0, success, run.stderr)
        return json.loads(run.stdout if success else run.stderr)

    def test_templates(self):
        for name in TEMPLATES:
            d = create(name)
            self.assertLess(len(dump(brief(d))),len(dump(d))*.05)
            for suffix in ('.json','.lottie'):
                output = self.root/(name+suffix)
                self.cli('new',name,'-o',str(output))
                self.assertEqual(Project.read(output).data,d)
                self.cli('check',str(output))

    def test_layer_batch(self):
        self.cli('new','nova','-o','a.lottie')
        common = self.cli('info','a.lottie')
        self.assertIn('layers',common)
        del common['layers']
        group = self.cli('info','a.lottie','--layer','Tail','--layer','14')
        self.assertEqual([d['layer'] for d in group['details']],[9,14])
        for key,detail in zip(['Tail','14'],group['details']):
            single = self.cli('info','a.lottie','--layer',key)
            self.assertEqual({**common,**detail},single)
        self.assertEqual(group,server.invoke(self.root,'ani_info',{'source':'a.lottie','layer':['Tail',14]}))
        self.assertEqual({k:v for k,v in group.items() if k!='details'},common)
        self.cli('info','a.lottie','--layer','9','--layer','Tail',success=False)
        for invalid in [[],[9,False],['Tail',None],['unknown'],[1]*33]:
            with self.assertRaises(ValueError):
                server.invoke(self.root,'ani_info',{'source':'a.lottie','layer':invalid})

    def test_inline_check(self):
        result = self.cli('new','nova','-o','a.lottie','--check')
        self.assertEqual(result['check'],self.cli('check','a.lottie'))
        ops = '[{"layer":"Tail","on":"float","move":"sway","amp":5,"cycles":2}]'
        args = ['edit','a.lottie','--ops',ops]
        old = self.cli(*args,'-o','old.lottie','--preview','old.html')
        self.assertNotIn('check',old)
        new = self.cli(*args,'-o','new.lottie','--preview','new.html','--check')
        self.assertEqual(new['check'],self.cli('check','new.lottie','--against','a.lottie'))
        self.assertEqual(new['check']['otherEntries'],'unchanged')
        self.assertEqual(new['ops'],old['ops'])
        for suffix in ['lottie','html']:
            self.assertEqual((self.root/('old.'+suffix)).read_bytes(),(self.root/('new.'+suffix)).read_bytes())
        self.cli(*args,'-o','new.lottie','--check',success=False)
        self.cli('edit','a.lottie','-o','bad.lottie','--ops','[{"layer":999,"move":"wave"}]','--check',success=False)
        self.assertFalse((self.root/'bad.lottie').exists())

    def test_mcp_inline_check(self):
        init = server.invoke(self.root,'ani_build',{'template':'nova','out':'a.json','check':True})
        self.assertEqual(init['check'],self.cli('check','a.json'))
        args = {'source':'a.json','out':'b.lottie','preview':'b.html','check':True,
                'ops':[{'layer':'Tail','move':'float'}]}
        result = server.invoke(self.root,'ani_build',args)
        self.assertEqual(result['preview'],'b.html')
        self.assertEqual(result['file'],'b.lottie')
        self.assertEqual(result['check'],self.cli('check','b.lottie','--against','a.json'))
        for bad in [1,'yes',None]:
            with self.assertRaises(ValueError):
                server.invoke(self.root,'ani_build',{**args,'out':'error.lottie','check':bad})
        self.assertFalse((self.root/'error.lottie').exists())
        self.cli('check','a.json','--id','bad',success=False)

    def test_marker_scoped_motion(self):
        for move in PROFILES:
            d = create('nova')
            old = copy.deepcopy(d)
            apply(d,[{'move':move,'layer':'Waving glove','on':'wave','cycles':2}])
            self.assertEqual(d['markers'],old['markers'])
            controller = d['layers'][-1]
            self.assertEqual(controller['parent'],13)
            self.assertEqual(controller['ty'],3)
            track = next(v['k'] for v in controller['ks'].values() if v['a'])
            self.assertEqual([track[0]['t'],track[-1]['t']],[90,180])
            if move != 'spin':
                self.assertEqual(track[0]['s'],track[-1]['s'])
            before = selection(old,14)[0]
            after = selection(d,14)[0]
            self.assertEqual(after,{**before,'parent':controller['ind']})
            self.assertEqual(old['layers'][1:],d['layers'][1:-1])

    def test_recolor_and_custom(self):
        d = create('nova')
        apply(d,[{'layer':['Tail','Nova'],'color':'#FFB64F','to':'#FF8866'},
                 {'layer':9,'move':'custom','axis':'r','keys':[[0,0],[.4,15],[1,0]]}])
        self.assertIn('#ff8866',brief(d,9)['colors'])
        self.assertIn('#ff8866',brief(d,'Nova')['colors'])
        self.assertIn('#ffb64f',brief(d,15)['colors'])
        self.assertEqual(d['layers'][-1]['ks']['r']['k'][1]['s'],[15])

    def test_bad_ops(self):
        for op in [{'layer':9,'move':'float','on':'typo'}, {'layer':9,'move':'pulse','amp':-100},
                   {'layer':[13,14],'move':'wave'}, {'layer':9,'move':'spin','amp':120},
                   {'layer':9,'move':'custom','axis':'y','keys':[[0,0],[.8,1],[.2,3],[1,0]]},
                   {'color':'#123456','to':'#fedcba'}, {'layer':9,'move':'float','ampt':1}]:
            with self.assertRaises(ValueError):
                apply(create('nova'),[op])
        d = create('signal')
        d['layers'][1]['nm'] = d['layers'][0]['nm']
        with self.assertRaises(ValueError):
            selection(d,d['layers'][0]['nm'])

    def test_parent_and_marker_checks(self):
        d = create('nova')
        d['layers'][0]['parent'] = 14
        with self.assertRaises(ValueError):
            validate(d)
        d = create('nova')
        d['markers'] = []
        with self.assertRaises(ValueError):
            check(Project(d),Project(create('nova')))

    def test_restore(self):
        self.cli('new','nova','-o','base.lottie')
        self.cli('convert','base.lottie','-o','edited.json')
        d = Project.read(self.root/'edited.json').data
        d.pop('markers')
        d['nm'] = 'changed'
        Project(d).save(self.root/'lost.json')
        self.cli('restore','base.lottie','lost.json','-o','next.lottie')
        result = self.cli('check','next.lottie','--against','base.lottie')
        self.assertEqual(result['timingAndMarkers'],'unchanged')
        self.assertEqual(Project.read(self.root/'next.lottie').data['nm'],'changed')
        d['fr'] = 25
        Project(d).save(self.root/'wrong.json')
        self.cli('restore','base.lottie','wrong.json','-o','bad.lottie',success=False)
        self.assertFalse((self.root/'bad.lottie').exists())

    def test_multi_animation_v2(self):
        old,new = self.root/'a.lottie',self.root/'b.lottie'
        with zipfile.ZipFile(old,'w') as z:
            z.writestr('manifest.json','{"version":"2","animations":[{"id":"one"},{"id":"two"}]}')
            z.writestr('a/one.json',dump(create('signal')))
            z.writestr('a/two.json',dump(create('nova')))
            z.writestr('i/image.png',b'png payload')
            z.writestr('s/custom.json',b'{}')
        with self.assertRaises(ValueError):
            Project.read(old)
        create_or_edit(new,source=old,ops=[{'layer':9,'move':'sway'}],aid='two')
        p = Project.read(new,'two')
        self.assertEqual(len(p.data['layers']),20)
        check(p,Project.read(old,'two'))
        self.assertEqual(Project.read(new,'one').data,create('signal'))
        for out in ['copy.lottie','extracted.json']:
            result = self.cli('edit',old,'--id','two','--ops','[{"layer":9,"move":"sway"}]',
                              '-o',out,'--check')
            self.assertEqual(result['check'],self.cli('check',out,'--against',old,'--id','two'))
            self.assertEqual(result['check']['timingAndMarkers'],'unchanged')
            self.assertEqual('otherEntries' in result['check'],out.endswith('.lottie'))

    def test_no_overwrite_or_partial(self):
        self.cli('new','orbit','-o','a.json')
        self.cli('edit','a.json','-o','a.json','--ops','[{"layer":1,"move":"spin"}]',success=False)
        self.assertEqual(Project.read(self.root/'a.json').data,create('orbit'))
        self.cli('edit','a.json','-o','b.json','--ops','[{"layer":2,"move":"spin"},{"layer":42,"move":"pop"}]',success=False)
        self.assertFalse((self.root/'b.json').exists())
        with zipfile.ZipFile(self.root/'escape.lottie','w') as z:
            z.writestr('../other.json',b'{}')
        with self.assertRaises(ValueError):
            Project.read(self.root/'escape.lottie')

    def test_player_encoding(self):
        d = create('nova')
        d['nm'] = '</script><script>badMarker()</script>'
        raw = preview.html(d)
        self.assertNotIn(b'badMarker()',raw)
        self.assertNotIn(b'__LOTTIE__',raw)
        self.assertIn(b'Copyright (c) 2015 Bodymovin',raw)
        d['assets'] = [{'p':'other.png'}]
        with self.assertRaises(ValueError):
            preview.html(d)

    def test_custom_art(self):
        curve = bezier('M0 0 Q3 3 6 0 C9 0 9 9 0 0 Z')
        self.assertEqual(curve['o'][0],[2,2])
        self.assertEqual(curve['i'][0],[9,9])
        s = Scene('test')
        rig = s.layer('rig',pivot=(90,90))
        child = s.layer('child',oval(0,0,10,20,'#ff0000'),parent=rig)
        s.track(rig,'p',[(0,[0,0]),(30,[10,5]),(120,[0,0])])
        self.assertEqual(selection(validate(s.d),child)[0]['parent'],rig)

    def test_mcp_stdio(self):
        def request(index,method,**params):
            return {'jsonrpc':'2.0','id':index,'method':method,'params':params}
        messages = [request(1,'initialize',protocolVersion='2025-06-18'),
                    {'jsonrpc':'2.0','method':'notifications/initialized'},
                    request(2,'tools/list'),
                    request(3,'tools/call',name='ani_build',arguments={'template':'signal','out':'a.json'}),
                    request(4,'tools/call',name='ani_info',arguments={'source':'a.json'}),
                    request(5,'tools/call',name='ani_review',arguments={'source':'a.json','mode':'preview','out':'a.html'}),
                    request(6,'tools/call',name='ani_info',arguments={'source':'../secret.json'}),
                    request(7,'tools/call',name='ani_build',arguments={'source':'a.json','out':'v2.lottie',
                            'ops':[{'move':'float','layer':3}]}),
                    request(8,'tools/call',name='ani_review',arguments={'source':'v2.lottie','mode':'check','against':'a.json'})]
        run = subprocess.run([sys.executable,str(SCRIPTS/'server.py'),'--root',str(self.root)],
            input=''.join(dump(m)+'\n' for m in messages).encode(),capture_output=True,check=True,timeout=10)
        replies = {msg['id']:msg['result'] for msg in map(json.loads,run.stdout.splitlines())}
        self.assertEqual(len(replies),8)
        self.assertEqual(replies[1]['protocolVersion'],'2025-06-18')
        self.assertEqual(len(replies[2]['tools']),3)
        self.assertEqual([i for i,r in replies.items() if r.get('isError')],[6])
        self.assertEqual(len(json.loads(replies[4]['content'][0]['text'])['layers']),5)
        self.assertTrue((self.root/'a.html').exists())

    @unittest.skipIf(os.name=='nt','Symlink privilege varies on Windows')
    def test_symlink_escape(self):
        (self.root/'out').symlink_to(self.root.parent,target_is_directory=True)
        with self.assertRaises(ValueError):
            server.local(self.root,'out/escape.json')

    def test_static_svg_only(self):
        from svg_import import checked_svg
        p = self.root/'art.svg'
        for body in ['<image href="elsewhere"/>','<script/>','<use href="#a"/>',
                     '<path fill="url(file:art.svg)"/>']:
            p.write_text('<svg>'+body+'</svg>')
            with self.assertRaises(ValueError):
                checked_svg(p)

    @unittest.skipUnless(preview.glax(),'Optional Glaxnimate CLI unavailable')
    def test_svg_to_motion(self):
        examples = SCRIPTS.parents[1]/'examples'
        result = self.cli('svg',examples/'launch.svg','--plan',examples/'launch.ops.json','-o','badge.lottie','--check')
        self.assertEqual(result['check'],self.cli('check','badge.lottie'))
        d = Project.read(self.root/'badge.lottie').data
        self.assertEqual(selection(d,'Plane')[0]['ty'],4)
        self.assertEqual(len([l for l in d['layers'] if l['ty']==3]),4)
        self.assertEqual(d['markers'],[{'cm':'loop','tm':0,'dr':120}])
        first,second = preview.render(d,[0,20])
        self.assertGreater(preview.difference(first,second),0.1)

    @unittest.skipUnless(preview.glax(),'Optional Glaxnimate CLI unavailable')
    def test_native(self):
        original = create('nova')
        edited = copy.deepcopy(original)
        apply(edited,[{'layer':'Tail','move':'sway','on':'float','amp':8}])
        frames = [22,128]
        before = preview.render(original,frames)
        after = preview.render(edited,frames)
        self.assertNotEqual(before[0],after[0])
        self.assertEqual(before[1],after[1])
        self.assertFalse(preview.seam(original,'wave','float')['reviewJump'])
        result = preview.sheet(original,self.root/'strip.png',frames=frames)
        self.assertFalse(result['blank'])
        self.assertEqual(len(preview.read_rows(self.root/'strip.png')),224)


if __name__=='__main__':
    unittest.main()
