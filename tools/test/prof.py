import asyncio,sys,json
from playwright.async_api import async_playwright
segs=json.loads(sys.argv[1])
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=await b.new_page(viewport={'width':390,'height':844})
    await pg.goto('http://localhost:8765/test.html');await pg.wait_for_timeout(2500)
    await pg.evaluate("(async()=>{await __game.startHole(0,{noFly:true,course:'pgw'})})()");await pg.wait_for_timeout(2000)
    for a,c in segs:
      r=await pg.evaluate("(([a,c])=>{const o=[];for(let i=0;i<=20;i++){const t=i/20,x=a[0]+(c[0]-a[0])*t,y=a[1]+(c[1]-a[1])*t;o.push(__game.height(x,y).toFixed(1)+__game.surfaceAt(x,y)[0])}return o.join(' ')})(%s)"%json.dumps([a,c]))
      print(a,c,r)
    await b.close()
asyncio.run(m())
