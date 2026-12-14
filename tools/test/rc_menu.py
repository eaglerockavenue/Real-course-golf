import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':390,'height':844}); bad=[]
        pg.on('pageerror', lambda e: bad.append(str(e)))
        await pg.goto('http://localhost:8765/'); await pg.wait_for_timeout(4000)
        await pg.screenshot(path='/home/claude/rc/menu1.png')
        await pg.click('h3[data-sec="Monterey Bay"]'); await pg.wait_for_timeout(500)
        await pg.screenshot(path='/home/claude/rc/menu2.png')
        await pg.reload(); await pg.wait_for_timeout(3000)
        print(bad, await pg.evaluate("[...document.querySelectorAll('.mrow')].map(r=>r.querySelector('h3').textContent+(r.classList.contains('shut')?':shut':':open')).join(' | ')"))
        await b.close()
asyncio.run(main())
