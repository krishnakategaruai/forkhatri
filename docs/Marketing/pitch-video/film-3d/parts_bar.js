// Adds "these are parts of one ForKhatri" to the finished film: a strip on each part's scene, and a line on the
// home screen scene. Draws the pictures; parts_bar.sh lays them over the video.
const { chromium } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2];
const font = `data:font/ttf;base64,${fs.readFileSync(process.argv[3]).toString('base64')}`;
const names = ['Mangalya', 'Vyapar', 'Counsel', 'Milavn'];
const css = `@font-face{font-family:T;src:url(${font})}body{margin:0;width:1080px;height:1920px;background:transparent;font-family:T,sans-serif}
.bar{position:absolute;top:18px;left:24px;right:24px;height:74px;display:flex;align-items:center;justify-content:space-between;padding:0 12px 0 26px;border-radius:40px;background:rgba(16,10,8,.62);color:#fff}
.fk{font-size:34px;font-weight:700}.fk i{font-style:normal;color:#ffc24d}
.n{font-size:28px;font-weight:600;padding:9px 17px;border-radius:30px;opacity:.72}.on{opacity:1;background:#fff;color:#1a1210}
.line{position:absolute;left:60px;right:60px;bottom:70px;padding:26px 20px;border-radius:40px;background:#2a1206;color:#fff;text-align:center;font-size:50px;font-weight:700;line-height:1.3}
.line small{display:block;font-size:34px;font-weight:500;color:#ffd27a}`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  const shot = async (body, name) => { await p.setContent(`<style>${css}</style>${body}`); await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: `${OUT}/${name}.png`, omitBackground: true }); };
  for (let i = 0; i < 4; i++) await shot(`<div class="bar"><span class="fk">For<i>Khatri</i></span>${names.map((n, j) => `<span class="n${i === j ? ' on' : ''}">${n}</span>`).join('')}</div>`, `bar${i}`);
  await shot('<div class="line">ఒకే ForKhatri యాప్, నాలుగు విభాగాలు<small>Mangalya · Vyapar · Counsel · Milavn</small></div>', 'line');
  await b.close();
})();
