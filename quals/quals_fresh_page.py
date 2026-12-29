"""The page restarts the open queue without touching earlier receipts. Closed proofs wait for their first opening."""
import copy,json,shutil,subprocess,tempfile
from pathlib import Path
import unittest
import quals_searches_page as page
from quals_progress_measure import START,FINISH

start=1798524868
elapsed=1011962.5
dots='20000000011111111222222221111111111111111112222222221211211112222222222333133333123'
def walk():
    r=copy.deepcopy(page.TREE)
    q=dict(measured=.01,seconds=3600,certified=52019,unresolved=1,unstarted=0,pending=21407,reports=False)
    r.update(search='pricewalk',order=13,keys=['480:13'],basis='proof-queue',so_far=elapsed+600,
             work=dict(unit='cases',done=52020,rate=.01,total=page.band(73427,73427,73427),queue=q),
             runs=dict(runs=84,running=9,ended=8,aborted=35,paused=32,frozen=0,found=0),
             counts=dict(settled=8,open=35,pending=32,running=9),groups=[dots[:-1]+'23'])
    r.update(etas=[[start+t,elapsed+t,170000,35000,340000] for t in [-100,500]],
             pending=[[start-100,elapsed-100,21415],[start+500,elapsed+500,21407]],
             finished=[[start-100,elapsed-100,52012],[start+500,elapsed+500,52020]],rates=[],
             cpu=[[(elapsed+t-60)/3600,(elapsed+t)/3600,start+t,.6,.3,.1] for t in [-30,30,90]],
             odds=dict(prior=.005,since=0,exists=[[start-30,elapsed-30,.0045],[start+500,elapsed+500,.004]],finds=[]))
    return r

probe=r"""
(async()=>{
  const result={},wait=ms=>new Promise(done=>setTimeout(done,ms));
  try{
    const p=document.querySelector('section.progress details');
    p.open=true;
    for(let i=0;i<120 && !progressView.data;i++)await wait(50);
    const first=progressView.data.runs[0],box=document.querySelector('.progress-runs .progress-run');
    box.querySelector('details').open=true;
    await wait(100);
    result.data=progressView.data.runs;
    result.width=box.querySelector('[data-bar=done]').style.width;
    result.caption=box.querySelector('.progress-bar-caption').textContent.trim();
    const brief=await new Promise(done=>progressView.want(480n,13,done));
    result.brief=brief.map(x=>x.textContent.trim());
    const d=document.getElementById('qual-closed'),pick=()=>[...d.querySelectorAll('.katex annotation')].map(x=>x.textContent);
    result.before=pick();
    const toggle=async()=>{const done=new Promise(ok=>d.addEventListener('toggle',ok,{once:true}));d.open=!d.open;await done};
    await toggle();result.first=pick();
    await toggle();await toggle();result.again=pick();
    result.formulas=document.querySelectorAll('.katex-error').length;
    const gaps=document.querySelector('[data-record-gaps]');
    result.cells=gaps.querySelectorAll('tbody td').length;
    result.cold=gaps.querySelectorAll('.katex').length;
    gaps.scrollIntoView();
    for(let i=0;i<20 && !gaps.querySelector('.katex');i++)await new Promise(requestAnimationFrame);
    result.warm=gaps.querySelectorAll('tbody .katex annotation').length;
    result.gapErrors=gaps.querySelectorAll('.katex-error').length;
    result.walk=first.work;
    result.drawn=!!box.querySelector('.progress-eta svg [data-eta-grid] *')||!!box.querySelector('.progress-eta svg .grid');
  }catch(e){result.error=String(e.stack||e)}
  return result;
})();
"""
fold=r'<details id="qual-closed"><summary>\(a+b\)</summary><p>\(a-b\)</p></details>'
def observation(width):
    a=walk()
    other=dict(a,search='other')
    ui=page.page
    src=Path(ui.INDEX).read_text().replace('</main>',fold+'</main>')
    # Use a real rendering clock. Virtual time under --dump-dom can finish before the first frame.
    driver=START+r"""
    while(!(await evaluate('document.readyState==="complete" && !!window.progressView')))await sleep(25);
    await evaluate('document.fonts.ready.then(()=>0)');
    process.stdout.write(JSON.stringify(await evaluate(C.probe)));
    """+FINISH
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        ui.copy_page_dir(tmp)
        shutil.copy(ui.DATA,ui.data_file(tmp,'mstar.js'))
        shutil.copy(ui.POW2,ui.data_file(tmp,'pow2.js'))
        data=json.dumps(dict(made=start+600,runs=[a,other]))
        Path(ui.data_file(tmp,'progress.js')).write_text('progressData('+data+');')
        (d/'index.html').write_text(src)
        cfg=dict(chrome=ui.CHROME,headless=ui.HEADLESS+[f'--window-size={width},900'],dir=tmp,
                 url=(d/'index.html').as_uri(),probe=probe)
        out=subprocess.run(['node','--input-type=module','-e',driver],input=json.dumps(cfg),text=True,
                           capture_output=True,timeout=80)
        assert out.returncode==0,out.stderr
        result=json.loads(out.stdout)
        assert 'error' not in result,result
        return result
class Fresh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=observation(1280)
    def test_cases(self):
        w=self.data['walk']
        self.assertEqual((w['done'],w['queue']['certified'],w['queue']['unresolved'],w['queue']['pending']),(5,4,1,21407))
        self.assertEqual(w['total'],page.band(21412,21412,21412))
        self.assertAlmostEqual(float(self.data['width'].rstrip('%')),500/21412,4)
        self.assertIn(self.data['caption'],self.data['brief'])
        self.assertEqual(page.numbers(self.data['caption']),['5','21,412','4','1'])
    def test_clocks(self):
        r,other=self.data['data']
        self.assertEqual(other,dict(walk(),search='other'))
        self.assertEqual(r['to_go'],other['to_go'])
        self.assertEqual(r['so_far'],600)
        self.assertTrue(self.data['drawn'])
        self.assertEqual(r['pending'],[[start,0,21411],[start+500,500,21407]])
        self.assertEqual(r['finished'],[[start,0,1],[start+500,500,5]])
        for path in [r['etas'],r['odds']['exists']]:
            self.assertEqual([v[:2] for v in path],[[start,0],[start+500,500]])
        self.assertEqual(r['odds']['since'],start)
        self.assertEqual(r['odds']['prior'],r['odds']['exists'][0][2])
        self.assertEqual(len(r['cpu']),2)
        self.assertEqual(r['cpu'][0][0],0)
        self.assertAlmostEqual(r['cpu'][1][1],90/3600)
    def test_running_and_later_attempts(self):
        r=self.data['data'][0]
        self.assertEqual(r['runs'],dict(runs=10,running=9,paused=1,aborted=0,ended=0,frozen=0,found=0))
        self.assertEqual(r['groups'],['3333333323'])
        self.assertEqual(r['counts'],dict(settled=0,open=0,pending=1,running=9))
    def test_deferred(self):
        self.assertEqual(self.data['before'],['a+b'])
        self.assertEqual(self.data['first'],['a+b','a-b'])
        self.assertEqual(self.data['again'],self.data['first'])
        self.assertEqual(self.data['formulas'],0)
    def test_table(self):
        self.assertGreater(self.data['cells'],0)
        self.assertEqual(self.data['cold'],0)
        self.assertEqual(self.data['warm'],self.data['cells'])
        self.assertEqual(self.data['gapErrors'],0)
if __name__=='__main__':unittest.main()
