// Adds "these are parts of one ForKhatri" to the finished film: a strip on each part's scene. Draws the pictures; parts_bar.sh lays them over the video.
const { chromium } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2];
const font = `data:font/ttf;base64,${fs.readFileSync(process.argv[3]).toString('base64')}`;
const names = ['Mangalya', 'Vyapar', 'Counsel', 'Milavn'];
const colours = ['#c01f2b', '#3560f0', '#14806a', '#c8336d'];
const logo = (i) => `data:image/png;base64,${fs.readFileSync(require('path').join(__dirname, '../../../../platform/forkhatri-web/public/assets', `logo-${['mangaly', 'vyapar', 'counsel', 'milavn'][i]}.png`)).toString('base64')}`;
const css = `@font-face{font-family:T;src:url(${font})}body{margin:0;width:1080px;height:1920px;background:transparent;font-family:T,sans-serif}
.bar{position:absolute;top:18px;left:24px;right:24px;height:74px;display:flex;align-items:center;justify-content:space-between;padding:0 10px 0 12px;border-radius:40px;background:rgba(16,10,8,.62);color:#fff}
.fk{font-size:32px;font-weight:700}.fk i{font-style:normal;color:#ffc24d}
.n{font-size:28px;font-weight:600;padding:9px 14px;border-radius:30px;opacity:.72}.on{opacity:1;color:#fff}.n img{width:34px;height:34px;border-radius:9px;vertical-align:-7px;margin-right:8px}`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  const shot = async (body, name) => { await p.setContent(`<style>${css}</style>${body}`); await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: `${OUT}/${name}.png`, omitBackground: true }); };
  for (let i = 0; i < 4; i++) await shot(`<div class="bar"><span class="fk"><img src="data:image/png;base64,${fs.readFileSync(require('path').join(__dirname, '../../../../platform/forkhatri-web/public/assets/logo-forkhatri.png')).toString('base64')}" style="width:52px;height:52px;border-radius:13px;vertical-align:-14px;margin-right:10px">For<i>Khatri</i></span>${names.map((n, j) => `<span class="n${i === j ? ' on' : ''}" style="${i === j ? `background:${colours[j]}` : ''}"><img src="${logo(j)}">${n}</span>`).join('')}</div>`, `bar${i}`);
  await b.close();
})();
