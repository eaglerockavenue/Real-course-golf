import asyncio, sys, json, os
from playwright.async_api import async_playwright
# usage: rc_t3d.py on|off '[[hole_idx, kind, name]]'  kind: tee | fw:<yards from pin> | under | map
async def main():
    mode=sys.argv[1]; spots=json.loads(sys.argv[2])
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':390,'height':844}); bad=[]
        pg.on('pageerror', lambda e: bad.append('PAGEERR '+str(e)))
        pg.on('console', lambda m: bad.append(m.text) if m.type=='error' else None)
        await pg.add_init_script('window.YW='+os.environ.get('YW','0'));await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(1500)
        await pg.evaluate("localStorage.setItem('rcg_t3d','%s')"%('1' if mode=='on' else '0'))
        await pg.add_init_script('window.YW='+os.environ.get('YW','0'));await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(2500)
        for hi,kind,name in spots:
            t=await pg.evaluate("(async()=>{const t0=performance.now();await __game.startHole(%d,{noFly:true,course:'%s'});return performance.now()-t0})()"%(hi,os.environ.get('CK','an'))); await pg.wait_for_timeout(2500)
            info=await pg.evaluate("""(kind=>{const G=__game,h=G.holes[G.S.hi],pin=h.pin;let info={};
              if(kind.startsWith('fw')){const yd=+kind.split(':')[1]*0.9144;const L=h.line;let acc=0,tot=0;for(let i=1;i<L.length;i++)tot+=Math.hypot(L[i][0]-L[i-1][0],L[i][1]-L[i-1][1]);let want=tot-yd;for(let i=1;i<L.length;i++){const d=Math.hypot(L[i][0]-L[i-1][0],L[i][1]-L[i-1][1]);if(acc+d>=want){const f=(want-acc)/d;G.S.ball=[L[i-1][0]+(L[i][0]-L[i-1][0])*f,L[i-1][1]+(L[i][1]-L[i-1][1])*f];break}acc+=d}G.S.strokes=1;G.prepShot();if(window.YW)G.S.yaw+=window.YW;}
              if(kind==='under'){let best=null,bd=1e9;for(const t of G.TREES){if(t.shrub||t.h1<(window.UH||9))continue;if(!['oak','syc','pepper','pine','shorepine','euc'].includes(t.kind))continue;const d=G.lineDist(t.x,t.y,h.line).d;if(d>12&&d<40&&Math.hypot(t.x-pin[0],t.y-pin[1])>120&&d<bd){const dx=pin[0]-t.x,dy=pin[1]-t.y,l=Math.hypot(dx,dy),cx=t.x-dx/l*15,cy=t.y-dy/l*15;if(G.TREES.some(u=>u!==t&&!u.shrub&&Math.hypot(u.x-cx,u.y-cy)<14))continue;bd=d;best=t}}
                if(best){const dx=pin[0]-best.x,dy=pin[1]-best.y,l=Math.hypot(dx,dy);G.S.ball=[best.x-dx/l*9,best.y-dy/l*9];G.S.strokes=1;G.prepShot();info.tree=[best.x,best.y,best.kind,best.h1]}}
              if(kind==='map'){document.getElementById('mapBtn').click()}
              return JSON.stringify(info)})('%s')"""%kind)
            await pg.wait_for_timeout(int(os.environ.get('WAIT','6000')))
            ft=await pg.evaluate("(()=>{const G=__game,r=G.renderer||null;return 0})()")
            await pg.screenshot(path='/home/claude/rc/%s_%s.png'%(name,mode)); print(name,mode,'load %.0f ms'%t,info)
            if kind=='map': await pg.evaluate("document.getElementById('mapBtn').click()")
        print(bad[:5]); await b.close()
asyncio.run(main())
