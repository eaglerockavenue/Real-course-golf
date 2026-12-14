import asyncio
from playwright.async_api import async_playwright
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=await b.new_page(viewport={'width':390,'height':844});bad=[];pg.on('pageerror',lambda e:bad.append(str(e)))
    await pg.goto('http://localhost:8765/test.html');await pg.wait_for_timeout(2500)
    await pg.evaluate("(async()=>{await __game.startHole(0,{noFly:true,course:'pgw'})})()");await pg.wait_for_timeout(2500)
    await pg.screenshot(path='/tmp/f0.png')
    await pg.click('#swingBtn'); await pg.wait_for_timeout(900); await pg.click('#swingBtn'); await pg.wait_for_timeout(500); await pg.click('#swingBtn')
    await pg.wait_for_timeout(1500); await pg.screenshot(path='/tmp/f1.png'); print(await pg.evaluate('__game.S.mode'))
    for i in range(20):
      await pg.wait_for_timeout(1000)
      if await pg.evaluate('__game.S.mode')!='play': break
    await pg.wait_for_timeout(800); await pg.screenshot(path='/tmp/f2.png'); print(await pg.evaluate('__game.S.mode'), bad)
    await b.close()
asyncio.run(m())
