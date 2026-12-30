"""Optional offline browser check. Uses a generated silent clip and a mock clipboard."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'tools/video-review/index.html'
NODE = shutil.which('node')
FFMPEG = shutil.which('ffmpeg')


@unittest.skipUnless(NODE and FFMPEG, 'requires Node and FFmpeg')
class TestReview(unittest.TestCase):
    def test_copy(self):
        can_run = subprocess.run(
            [NODE, '-e', 'const {chromium}=require("playwright");'
             'require("fs").accessSync(process.env.AVT_CHROMIUM || chromium.executablePath())'],
            cwd=ROOT, capture_output=True,
        )
        if can_run.returncode:
            self.skipTest('requires the Playwright Node package and Chromium')
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / 'test.webm'
            subprocess.run([
                FFMPEG, '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                'testsrc2=size=640x360:rate=24000/1001', '-frames:v', '72',
                '-an', '-c:v', 'libvpx-vp9', '-threads', '2', '-speed', '4',
                '-g', '24', '-pix_fmt', 'yuv420p', str(clip)
            ], check=True, timeout=30)
            subprocess.run([
                NODE, '-e', CHECK, PAGE.as_uri(), clip,
                ROOT / 'examples/video-review/review.json'
            ], check=True, cwd=ROOT, timeout=75)


CHECK = r"""
const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const [url, clip, notes] = process.argv.slice(1)
async function check() {
  const browser = await chromium.launch({ executablePath: process.env.AVT_CHROMIUM || chromium.executablePath() })
  try {
    const page = await browser.newPage({offline:true})
    const errors = []
    page.setDefaultTimeout(4000)
    page.on('pageerror', e => errors.push(e.message))
    await page.addInitScript(() => {
      Object.defineProperty(navigator, 'clipboard', {
        value: { writeText: async text => {
          if (window.denied) throw new Error('blocked')
          window.result = text
        }}
      })
      window.prompt = (_, initial) => { window.manual = initial }
    })
    const copied = () => page.evaluate(() => window.result)
    console.log(browser.version())
    for (const lang of ['en','zh','ja']) {
      await page.goto(url+'?lang='+lang)
      assert.ok(await page.isDisabled('#copy-clock'))
      await page.setInputFiles('#video-file',clip)
      await page.waitForSelector('#point-tools')
      await page.setInputFiles('#review-file',notes)
      await page.waitForFunction(() => document.querySelector('#now').textContent==='00:00:01.001'
        && !document.querySelector('video').seeking)
      await page.click('#now')
      assert.equal(await copied(),'00:00:01.001')
      assert.ok(await page.evaluate(() => document.querySelector('video').paused))
      await page.click('#forward')
      await page.focus('#copy-clock')
      await page.keyboard.press('Enter')
      assert.equal(await copied(),'00:00:01.043')
      await page.evaluate(() => {window.denied=true})
      await page.click('#copy-clock')
      assert.equal(await page.evaluate(() => window.manual),'00:00:01.043')
      await page.evaluate(() => {window.denied=false})
      await page.click('#play')
      await page.waitForFunction(() => Number(document.querySelector('#frame').value)>27)
      await page.evaluate(() => {
        window.expected=document.querySelector('#now').textContent
        document.querySelector('#copy-clock').click()
      })
      assert.equal(await copied(),await page.evaluate(() => window.expected))
      assert.ok(await page.isDisabled('#pick'))
      await page.click('#play')
      await page.click('#pick')
      await page.keyboard.press('Escape')
      assert.equal(await page.getAttribute('#pick','aria-pressed'),'false')
      await page.fill('#frame','48')
      await page.click('#jump')
      await page.waitForFunction(() => document.querySelector('#now').textContent==='00:00:02.002'
        && !document.querySelector('video').seeking)
      for (const [width,height] of [[1400,660],[320,810]]) {
        await page.setViewportSize({width,height})
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth<=innerWidth))
        const old = await copied()
        await page.click('#pick')
        const box = await page.locator('video').boundingBox()
        await page.mouse.click(box.x+1,box.y+1)
        assert.equal(await copied(),old)
        assert.equal(await page.getAttribute('#pick','aria-pressed'),'true')
        await page.mouse.click(box.x+box.width/2,box.y+box.height/2)
        const match = (await copied()).match(/^00:00:02\.002 #48  x=(\d+) y=(\d+)  640×360$/)
        assert.ok(match)
        assert.ok(Math.abs(+match[1]-320)<=3 && Math.abs(+match[2]-180)<=3)
        assert.equal(await page.getAttribute('#pick','aria-pressed'),'false')
        await page.click('#pick')
        const scale = Math.min(box.width/640,box.height/360)
        await page.mouse.click(box.x+box.width/2-160*scale,box.y+box.height/2+90*scale)
        const point = (await copied()).match(/x=(\d+) y=(\d+)/)
        assert.ok(point && Math.abs(+point[1]-160)<=3 && Math.abs(+point[2]-270)<=3)
        assert.equal(await page.inputValue('#draft'),'')
        assert.equal(await page.textContent('#note-count'),'2')
      }
    }
    assert.deepEqual(errors,[])
  } finally {await browser.close()}
}
check().catch(e => {console.error(e);process.exitCode=1})
"""


if __name__ == '__main__':
    unittest.main()
