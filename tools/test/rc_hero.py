import asyncio, sys, json
from playwright.async_api import async_playwright
# usage: rc_cards.py '{"key": holeIdx, ...}'  -> rc/cards/KEY.jpg (taken in game, HUD hidden)
JS = """(async()=>{const g=__game; document.querySelectorAll('body > *').forEach(e=>{ if(e.id!=='c' && e.tagName!=='SCRIPT') e.style.visibility='hidden'});
 g.S.mode='photo'; g.aimRing.visible=false; g.arcLine.visible=false; g.ball.visible=false; g.ballShadow.visible=false;
 const h=g.holes[g.S.hi], L=h.line, gr=L[L.length-1], par=%d; let cx,cy,up,back=%f;
 if(par===3||back<=0){ const t=L[0], d=Math.hypot(gr[0]-t[0],gr[1]-t[1]); cx=t[0]-(gr[0]-t[0])/d*8; cy=t[1]-(gr[1]-t[1])/d*8; up=%f; }
 else { let acc=0,i=L.length-1,px=gr[0],py=gr[1]; while(i>0){ const a=L[i-1], s=Math.hypot(px-a[0],py-a[1]); if(acc+s>=back){ const u=(back-acc)/s; px=px+(a[0]-px)*u; py=py+(a[1]-py)*u; break;} acc+=s; px=a[0]; py=a[1]; i--; } cx=px; cy=py; up=%f; }
 const cz=g.height(cx,cy)+up, lz=g.height(gr[0],gr[1]);
 g.camTarget.pos.copy(g.V3(cx,cy,cz)); g.camTarget.look.copy(g.V3(gr[0],gr[1],lz+1)); g.camera.position.copy(g.camTarget.pos); g.camera.lookAt(g.camTarget.look); return 1})()"""
async def main():
    picks=json.loads(sys.argv[1]); import os; os.makedirs('/home/claude/rc/heroes_raw',exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':1080,'height':420}); bad=[]
        pg.on('pageerror', lambda e: bad.append('PAGEERR '+str(e)))
        await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(2500)
        for name,ck,v in picks:
            hi,back,up3,up4 = (v+[0,0,0])[:4] if isinstance(v,list) else (v,0,0,0)
            back = back or 120; up3 = up3 or 17; up4 = up4 or 19
            await pg.evaluate("(async()=>{await __game.startHole(%d,{noFly:true,course:'%s'});return 1})()"%(hi,ck)); await pg.wait_for_timeout(3000)
            par = await pg.evaluate("__game.holes[__game.S.hi].par||0")
            await pg.evaluate(JS%(par,back,up3,up4)); await pg.wait_for_timeout(6000)
            await pg.screenshot(path='/home/claude/rc/heroes_raw/%s.png'%name); print(ck,hi,par,flush=True)
        print(bad); await b.close()
asyncio.run(main())
