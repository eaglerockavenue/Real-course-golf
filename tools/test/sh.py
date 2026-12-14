import asyncio,sys,json
from playwright.async_api import async_playwright
picks=json.loads(sys.argv[1])
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=await b.new_page(viewport={'width':390,'height':844});bad=[];pg.on('pageerror',lambda e:bad.append(str(e)))
    await pg.goto('http://localhost:8765/test.html');await pg.wait_for_timeout(2500)
    for ck,hi,name in picks:
      await pg.evaluate("(async()=>{await __game.startHole(%d,{noFly:true,course:'%s'})})()"%(hi,ck));await pg.wait_for_timeout(2500)
      import os
      if os.environ.get('YAW'):
        await pg.evaluate('(()=>{__game.S.yaw+=%s})()'%os.environ['YAW']);await pg.wait_for_timeout(2500)
      await pg.screenshot(path='/tmp/%s.png'%name)
      print(name, await pg.evaluate('(()=>{const v=__game.ball.position.clone().project(__game.camera);const g=__game,c=g.camera.position,L=g.camTarget.look,B=g.ball.position;const hz=(p)=>Math.hypot(p.x-c.x,p.z-c.z);return [v.x.toFixed(2),v.y.toFixed(2),"pb",Math.atan2(B.y-c.y,hz(B)).toFixed(3),"pc",Math.atan2(L.y-c.y,hz(L)).toFixed(3),"hb",hz(B).toFixed(1),"hl",hz(L).toFixed(1)].join()})()'))
    print(bad);await b.close()
asyncio.run(m())
