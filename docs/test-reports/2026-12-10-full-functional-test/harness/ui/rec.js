// 錄影工具：CDP screencast 逐格存 JPEG＋時間戳 → ffmpeg 合成；頁面上疊字幕列與假的滑鼠游標。
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const OVERLAY = `
(() => {
  if (window.__demoOverlay) return;
  window.__demoOverlay = true;
  const css = document.createElement('style');
  css.textContent = \`
  #demo-cap{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);z-index:2147483646;max-width:1180px;
    background:rgba(24,38,31,.94);color:#fff;font:600 21px/1.45 "Noto Sans TC","WenQuanYi Zen Hei",system-ui,sans-serif;
    padding:13px 24px 13px 18px;border-radius:14px;box-shadow:0 10px 34px rgba(0,0,0,.30);display:none;align-items:center;gap:14px;letter-spacing:.3px;pointer-events:none}
  #demo-cap .n{flex:none;background:#d9b65a;color:#1b2b22;border-radius:9px;padding:3px 11px;font-size:16px;font-weight:800;white-space:nowrap}
  #demo-cap .s{display:block;font-size:15px;font-weight:400;opacity:.82;margin-top:2px}
  #demo-cur{position:fixed;z-index:2147483647;width:26px;height:26px;margin:-3px 0 0 -3px;pointer-events:none;left:-50px;top:-50px;
    background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='26' height='26' viewBox='0 0 26 26'><path d='M3 2 L3 21 L8.2 16.4 L11.6 24 L15 22.5 L11.7 15 L18.6 14.6 Z' fill='black' stroke='white' stroke-width='1.6' stroke-linejoin='round'/></svg>") no-repeat}
  .demo-rip{position:fixed;z-index:2147483645;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;pointer-events:none;
    background:rgba(217,182,90,.55);box-shadow:0 0 0 2px rgba(217,182,90,.9);animation:demoRip .55s ease-out forwards}
  @keyframes demoRip{to{transform:scale(4.2);opacity:0}}\`;
  document.head.appendChild(css);
  const cap = document.createElement('div'); cap.id = 'demo-cap'; document.body.appendChild(cap);
  const cur = document.createElement('div'); cur.id = 'demo-cur'; document.body.appendChild(cur);
  document.addEventListener('mousemove', e => { cur.style.left = e.clientX + 'px'; cur.style.top = e.clientY + 'px'; }, true);
  document.addEventListener('mousedown', e => { const r = document.createElement('div'); r.className = 'demo-rip'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; document.body.appendChild(r); setTimeout(() => r.remove(), 600); }, true);
  window.__setCap = (n, t, s) => { if (!t) { cap.style.display = 'none'; return; } cap.style.display = 'flex';
    cap.innerHTML = (n ? '<span class="n"></span>' : '') + '<span><span class="t"></span>' + (s ? '<span class="s"></span>' : '') + '</span>';
    if (n) cap.querySelector('.n').textContent = n; cap.querySelector('.t').textContent = t; if (s) cap.querySelector('.s').textContent = s; };
})();`;

class Recorder {
  constructor(page, dir, { quality = 92 } = {}) { this.page = page; this.dir = dir; this.frames = []; this.quality = quality; this.mouse = { x: 700, y: 400 }; }
  async start() {
    fs.rmSync(this.dir, { recursive: true, force: true }); fs.mkdirSync(this.dir, { recursive: true });
    this.cdp = await this.page.context().newCDPSession(this.page);
    this.cdp.on('Page.screencastFrame', async f => {
      if (this.paused) { try { await this.cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }); } catch (e) {} return; }
      const name = `f${String(this.frames.length).padStart(6, '0')}.jpg`;
      fs.writeFileSync(path.join(this.dir, name), Buffer.from(f.data, 'base64'));
      this.frames.push({ name, t: f.metadata.timestamp - (this.offset || 0) });
      try { await this.cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }); } catch (e) {}
    });
    await this.cdp.send('Page.startScreencast', { format: 'jpeg', quality: this.quality, everyNthFrame: 1, maxWidth: 1920, maxHeight: 1080 });
    this.t0 = Date.now() / 1000;
  }
  pause() { this.paused = true; this.pauseAt = Date.now() / 1000; }
  resume() { if (!this.paused) return; this.offset = (this.offset || 0) + (Date.now() / 1000 - this.pauseAt); this.paused = false; }
  async overlay() { await this.page.evaluate(OVERLAY); }
  async cap(n, t, s) { await this.overlay(); await this.page.evaluate(([n, t, s]) => window.__setCap(n, t, s), [n, t, s]); }
  async hold(ms) { await this.page.waitForTimeout(ms); }
  // 滑鼠平滑移到元素中心再點
  async moveTo(locator, { dx = 0, dy = 0 } = {}) {
    await locator.scrollIntoViewIfNeeded().catch(() => {});
    // 等捲動停下來（位置連兩次相同）再量
    let b = null, prev = null;
    for (let i = 0; i < 20; i++) {
      await this.page.waitForTimeout(120);
      b = await locator.boundingBox(); if (!b) throw new Error('no bounding box');
      if (prev && Math.abs(prev.y - b.y) < 0.5 && Math.abs(prev.x - b.x) < 0.5) break;
      prev = b;
    }
    const x = b.x + b.width / 2 + dx, y = b.y + b.height / 2 + dy;
    const d = Math.hypot(x - this.mouse.x, y - this.mouse.y);
    await this.page.mouse.move(x, y, { steps: Math.max(12, Math.min(45, Math.round(d / 22))) });
    this.mouse = { x, y };
    await this.page.waitForTimeout(220);
  }
  async click(locator, opts) { await this.moveTo(locator, opts); const b = await locator.boundingBox({ timeout: 2000 }).catch(() => null); await locator.click({ timeout: 15000 }); if (b) this.mouse = { x: b.x + b.width / 2, y: b.y + b.height / 2 }; await this.page.waitForTimeout(450); }
  async type(locator, text, delay = 55) { await this.click(locator); await this.page.keyboard.type(text, { delay }); await this.page.waitForTimeout(300); }
  async scrollBy(dy, steps = 14) { for (let i = 0; i < steps; i++) { await this.page.mouse.wheel(0, dy / steps); await this.page.waitForTimeout(28); } await this.page.waitForTimeout(350); }
  async stop(outMp4, { fps = 30, tail = 0.6, maxStill = 4.0, vf = null, extraInputs = [], filterComplex = null } = {}) {
    await this.page.waitForTimeout(250);
    await this.cdp.send('Page.stopScreencast');
    const fr = this.frames; if (!fr.length) throw new Error('no frames');
    let txt = 'ffconcat version 1.0\n'; let total = 0;
    for (let i = 0; i < fr.length; i++) {
      // 畫面超過 maxStill 秒沒有變化（等伺服器、機器忙）時壓成 maxStill 秒
      const dur = i + 1 < fr.length ? Math.min(maxStill, Math.max(0.001, fr[i + 1].t - fr[i].t)) : tail;
      total += dur;
      txt += `file '${fr[i].name}'\nduration ${dur.toFixed(4)}\n`;
    }
    txt += `file '${fr[fr.length - 1].name}'\n`;
    fs.writeFileSync(path.join(this.dir, 'list.ffconcat'), txt);
    const filt = filterComplex ? ['-filter_complex', filterComplex, '-map', '[v]'] : ['-vf', vf || `fps=${fps},scale=1920:1080:flags=lanczos,format=yuv420p`];
    execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(this.dir, 'list.ffconcat'), ...extraInputs,
      ...filt, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-movflags', '+faststart', outMp4]);
    return { frames: fr.length, seconds: total };
  }
}
module.exports = { Recorder, OVERLAY };
