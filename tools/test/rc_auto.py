import asyncio, json, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg = await b.new_page(viewport={'width':390,'height':844}); errs=[]
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        await pg.goto('http://localhost:8765/test.html'); await pg.wait_for_timeout(4000)
        r = await pg.evaluate(open(sys.argv[1]).read())
        for k,v in r.items(): print(k, v)
        print(errs[:5]); await b.close()
asyncio.run(main())
