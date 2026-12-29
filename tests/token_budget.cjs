// Optional offline regression test. Uses VS Code's local o200k_base tokenizer.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {Worker} = require('node:worker_threads');

const root = path.resolve(__dirname, '..');
const skill = path.join(root, 'glaxnimate');
const dist = path.resolve(process.argv[2] || '/Applications/Visual Studio Code.app/Contents/Resources/app/extensions/copilot/dist');
const read = name => fs.readFileSync(path.join(skill,name), 'utf8');
const cli = (...args) => execFileSync('python3', ['-B',path.join(skill,'scripts/ani.py'),...args], {encoding:'utf8'});

async function main() {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(),'ani-budget-'));
    let worker;
    try {
        const src = path.join(root,'examples/nova.lottie');
        const out = path.join(dir,'next.lottie');
        const ops = JSON.stringify([{layer:'Tail',on:'float',move:'sway',amp:5,cycles:2}]);
        const info = (...layers) => cli('info',src,...layers.flatMap(value=>['--layer',value]));
        const sample = {
            skill:read('SKILL.md'), editGuide:read('references/edit.md'),
            index:info(), tail:info('Tail'), glove:info('14'), pair:info('Tail','14'),
            edited:cli('edit',src,'-o',out,'--ops',ops,'--preview',path.join(dir,'view.html'),'--check')
        };
        assert.deepEqual(JSON.parse(sample.edited).check,JSON.parse(cli('check',out,'--against',src)));
        worker = new Worker(path.join(dist,'tikTokenizerWorker.js'));
        let id = 0;
        function ask(fn,...args) {
            return new Promise((resolve,reject)=>{
                const error = e => {worker.off('message',receive); reject(e)};
                const receive = msg => {
                    worker.off('error',error);
                    if (msg.err) reject(msg.err);
                    else resolve(msg.res);
                };
                worker.once('message',receive);
                worker.once('error',error);
                worker.postMessage({id:++id,fn,args});
            });
        }
        const key = await ask('init',path.join(dist,'o200k_base.tiktoken'),'o200k_base',true);
        assert.deepEqual(Array.from(await ask('encode',key,'hello world')),[24912,2375]);
        const counts = {};
        for (const [name,value] of Object.entries(sample))
            counts[name] = (await ask('encode',key,value)).length;
        console.log('o200k_base',counts);
        for (const [name,limit] of Object.entries({skill:400,editGuide:550,index:190,tail:130}))
            assert.ok(counts[name]<=limit,`${name} exceeds ${limit} tokens`);
        assert.ok(counts.pair < counts.tail + counts.glove, 'Batch should save tokens');
        // Check the body independently of random output path length.
        const receipt = JSON.parse(sample.edited);
        delete receipt.file;
        delete receipt.preview;
        assert.ok((await ask('encode',key,JSON.stringify(receipt))).length<=65, 'Oversized edit receipt');
    } finally {
        if (worker) await worker.terminate();
        fs.rmSync(dir,{recursive:true,force:true});
    }
}
main().catch(error=>{console.error(error);process.exitCode=1});
