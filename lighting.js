/* ===================== 光照效果（Photoshop「滤镜 > 渲染 > 光照效果」复刻） =====================
   模型是拿本机 Photoshop 2021 逐项实测反推的（_test/le/：exp*.py 渲染、validate*.py 核对，81 张单变量图平均差 0.26 级，
   17 个自带预设在 817×622 照片上平均差 0.33 级）：
     out = clip( 原色·环境/100·着色  +  (1+曝光/100) · Σ灯 [ 强度/25 · 灯色 · 聚光衰减 · ( 原色·max(N·L,0) + 反光 ) ] )
     反光 = 34/255·(光泽+100)/200 · (N·H)² · mix(白, 原色, (金属质感+100)/200)       （H = 半角向量，相机在画面中心正上方，
                                                                                       距离 = 长边/2 ÷ tan15°）
     聚光衰减 = cos(π/2 · (θ/45°)^p)，θ 为偏离灯轴的角度，p = 1 + 0.6464·(e^(0.032·聚光) − 1)；θ ≥ 45° 为 0
     点光 / 无限光没有距离衰减；N = normalize(−k·∂h/∂x, −k·∂h/∂y, 1)，h = 纹理通道 0–1，中心差分，k = 0.39·高度
   坐标：PS 坐标 x 向右、y 向上、z 离开画面，单位 = 像素（灯存的就是这个）。预设是 512×512 空间，按「画布中心对齐、×宽/512」换算。 */
'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const clamp01 = v => v < 0 ? 0 : v > 1 ? 1 : v;
  const TAN15 = Math.tan(15 * Math.PI / 180), HALF_PI = Math.PI / 2, RAD = Math.PI / 180;
  const hex3 = h => [1, 3, 5].map(i => parseInt(h.substr(i, 2), 16) / 255);
  const afpwOf = h => 1 + 0.6464 * (Math.exp(0.032 * h) - 1);
  const norm = v => { const n = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / n, v[1] / n, v[2] / n]; };
  const TYPE_ZH = { point: '点光', spot: '聚光灯', infinite: '无限光' };

  let W = 0, H = 0, srcCanvas = null, srcData = null;
  let lights = [], sel = 0;
  const G = { colorize: '#ffffff', exposure: 0, gloss: 0, metallic: 0, ambience: 0, texture: 'none', height: 1, smooth: 0 };
  // 选区（只照圈出来的地方）：polys = 多个多边形（图像坐标，y 向下）；mask = 全分辨率 0–1，null = 整张都照
  let polys = [], cur = null, mask = null;

  // ---------- 方向（方位角 / 仰角） ----------
  // 方位角 = 光从哪个方向来：0° 右、90° 上、180° 左、270° 下（逆时针，和 PS 图层样式的「角度」同一个约定）；仰角 = 光线和画面的夹角
  function getAngles(L) {
    if (L.type === 'spot') {
      const dx = L.pos[0] - L.tar[0], dy = L.pos[1] - L.tar[1], dz = L.pos[2] - L.tar[2];
      return [((Math.atan2(dy, dx) / RAD) + 360) % 360, Math.atan2(dz, Math.hypot(dx, dy)) / RAD];
    }
    if (L.type === 'infinite') { const d = norm(L.dir); return [((Math.atan2(-d[1], -d[0]) / RAD) + 360) % 360, Math.asin(Math.max(-1, Math.min(1, -d[2]))) / RAD]; }
    return null;
  }
  function setAngles(L, az, el) {                   // 聚光灯：绕照射中心转（灯到中心的距离不变）；无限光：直接改方向
    const a = az * RAD, e = Math.max(1, Math.min(90, el)) * RAD, s = [Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), Math.sin(e)];
    if (L.type === 'spot') {
      const R0 = Math.hypot(L.pos[0] - L.tar[0], L.pos[1] - L.tar[1], L.pos[2] - L.tar[2]) || Math.max(W, H) * 0.3;
      L.pos = [L.tar[0] + s[0] * R0, L.tar[1] + s[1] * R0, L.tar[2] + s[2] * R0];
    } else if (L.type === 'infinite') L.dir = [-s[0], -s[1], -s[2]];
  }
  function syncDir() {
    const L = lights[sel], A = L && getAngles(L);
    $('leDirRow').style.display = A ? '' : 'none';
    if (A) { $('leAz').value = Math.round(A[0]); $('leAzN').value = Math.round(A[0]); $('leEl').value = Math.round(A[1]); $('leElN').value = Math.round(A[1]); }
  }

  // ---------- 选区 ----------
  function buildMask() {
    if (!polys.length) { mask = null; return; }
    const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
    g.fillStyle = '#fff';
    for (const P of polys) { g.beginPath(); P.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fill(); }
    const d = g.getImageData(0, 0, W, H).data, n = W * H; let m = new Float32Array(n);
    for (let i = 0; i < n; i++) m[i] = d[i * 4 + 3] / 255;
    const fe = +$('leFeather').value;
    if (fe > 0) m = boxBlur3(m, W, H, Math.max(1, Math.round(fe / 2)));
    if ($('leInv').checked) for (let i = 0; i < n; i++) m[i] = 1 - m[i];
    mask = m;
  }
  function boxBlur3(a, w, h, r) {                   // 3 次盒式模糊 ≈ 高斯（边缘按最近像素延伸）
    let x = a; const k = 1 / (2 * r + 1), t = new Float32Array(w * h);
    for (let pass = 0; pass < 3; pass++) {
      for (let y = 0; y < h; y++) { const o = y * w; let s = 0; for (let i = -r; i <= r; i++) s += x[o + Math.min(w - 1, Math.max(0, i))];
        for (let i = 0; i < w; i++) { t[o + i] = s * k; s += x[o + Math.min(w - 1, i + r + 1)] - x[o + Math.max(0, i - r)]; } }
      const out = new Float32Array(w * h);
      for (let i = 0; i < w; i++) { let s = 0; for (let j = -r; j <= r; j++) s += t[Math.min(h - 1, Math.max(0, j)) * w + i];
        for (let j = 0; j < h; j++) { out[j * w + i] = s * k; s += t[Math.min(h - 1, j + r + 1) * w + i] - t[Math.max(0, j - r) * w + i]; } }
      x = out;
    }
    return x;
  }

  // ---------- 预设 / 新灯 ----------
  function fromPreset(p) {
    const s = W / 512, mp = q => [W / 2 + (q[0] - 256) * s, H / 2 + (q[1] - 256) * s, q[2] * s];
    lights = p.lights.map(L => ({ type: L.type, on: L.on, color: L.color, intensity: L.intensity, hotspot: L.hotspot,
      pos: L.pos ? mp(L.pos) : null, tar: L.tar ? mp(L.tar) : null, dir: L.dir ? L.dir.slice() : null }));
    Object.assign(G, { colorize: p.colorize, exposure: p.exposure, gloss: p.gloss, metallic: p.metallic, ambience: p.ambience, height: p.height });
    sel = 0;
  }
  function newLight(type) {
    const M = Math.max(W, H);
    if (type === 'point') return { type, on: true, color: '#ffffff', intensity: 50, hotspot: 0, pos: [W / 2, H / 2, 0.3 * M] };
    if (type === 'infinite') return { type, on: true, color: '#ffffff', intensity: 50, hotspot: 0, dir: norm([0.5, -0.5, -0.7]) };
    return { type: 'spot', on: true, color: '#ffffff', intensity: 35, hotspot: 69, pos: [W * 0.7, H * 0.7, 0.25 * M], tar: [W / 2, H / 2, 0] };
  }

  // ---------- 渲染 ----------
  function render(maxSide) {
    const f = Math.min(1, maxSide ? maxSide / Math.max(W, H) : 1), w = Math.max(1, Math.round(W * f)), h = Math.max(1, Math.round(H * f));
    let src;
    if (f === 1) src = srcData;
    else { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(srcCanvas, 0, 0, w, h); src = g.getImageData(0, 0, w, h); }
    const p = src.data, out = new ImageData(w, h), o = out.data, n = w * h;
    // 纹理 -> 高度图
    const k = 0.39 * G.height, useBump = G.texture !== 'none' && G.height > 0;
    let hm = null;
    if (useBump) {
      const ch = { r: 0, g: 1, b: 2, a: 3 }[G.texture]; hm = new Float32Array(n); for (let i = 0; i < n; i++) hm[i] = p[i * 4 + ch] / 255;
      // 「高度图平滑」（不是 PS 的参数）：= 在 PS 里先建一个高斯模糊过的 Alpha 通道再拿它当纹理；0 = 和 PS 原样一致
      if (G.smooth > 0) hm = boxBlur3(hm, w, h, Math.max(1, Math.round(G.smooth * f)));
    }
    const camX = W / 2, camY = H / 2, camZ = Math.max(W, H) / 2 / TAN15;
    const specAmp = 34 / 255 * (G.gloss + 100) / 200, mt = (G.metallic + 100) / 200, ex = 1 + G.exposure / 100;
    const AC = hex3(G.colorize).map(v => v * G.ambience / 100);
    const Ls = lights.filter(L => L.on).map(L => {
      const c = hex3(L.color).map(v => v * L.intensity / 25);
      const o2 = { t: L.type, c };
      if (L.type === 'infinite') { const d = norm(L.dir); o2.l = [-d[0], -d[1], -d[2]]; }
      else { o2.p = L.pos; if (L.type === 'spot') { o2.a = norm([L.tar[0] - L.pos[0], L.tar[1] - L.pos[1], L.tar[2] - L.pos[2]]); o2.e = afpwOf(L.hotspot); } }
      return o2;
    });
    for (let j = 0; j < h; j++) {
      const Y = H - (j + 0.5) / f;                     // PS 坐标（y 向上）
      for (let i = 0; i < w; i++) {
        const q = j * w + i, X = (i + 0.5) / f;
        const ar = p[q * 4] / 255, ag = p[q * 4 + 1] / 255, ab = p[q * 4 + 2] / 255;
        let nx = 0, ny = 0, nz = 1;
        if (useBump) {
          // 中心差分；边缘按 PS 的做法「环绕」到对边（实测：最上一行的邻居是最下一行）
          const il = i > 0 ? q - 1 : q + w - 1, ir = i < w - 1 ? q + 1 : q - w + 1, ju = j > 0 ? q - w : q + (h - 1) * w, jd = j < h - 1 ? q + w : q - (h - 1) * w;
          const gx = (hm[ir] - hm[il]) / 2 * f, gy = (hm[jd] - hm[ju]) / 2 * f;
          nx = -k * gx; ny = k * gy; const nn = Math.hypot(nx, ny, 1); nx /= nn; ny /= nn; nz = 1 / nn;
        }
        let vx = camX - X, vy = camY - Y, vz = camZ; const vn = Math.hypot(vx, vy, vz); vx /= vn; vy /= vn; vz /= vn;
        let r = 0, g = 0, b = 0;
        const sr = 1 - mt + mt * ar, sg = 1 - mt + mt * ag, sb = 1 - mt + mt * ab;
        for (const L of Ls) {
          let lx, ly, lz, sp = 1;
          if (L.t === 'infinite') { lx = L.l[0]; ly = L.l[1]; lz = L.l[2]; }
          else {
            lx = L.p[0] - X; ly = L.p[1] - Y; lz = L.p[2]; const ln = Math.hypot(lx, ly, lz); lx /= ln; ly /= ln; lz /= ln;
            if (L.t === 'spot') {
              const ca = -(lx * L.a[0] + ly * L.a[1] + lz * L.a[2]);
              const th = Math.acos(ca < -1 ? -1 : ca > 1 ? 1 : ca) / RAD / 45;
              sp = th < 1 ? Math.cos(HALF_PI * Math.pow(th, L.e)) : 0;
              if (sp <= 0) continue;
            }
          }
          const NL = nx * lx + ny * ly + nz * lz;
          if (NL <= 0) continue;
          let hx = lx + vx, hy = ly + vy, hz = lz + vz; const hn = Math.hypot(hx, hy, hz); hx /= hn; hy /= hn; hz /= hn;
          let NH = nx * hx + ny * hy + nz * hz; NH = NH > 0 ? NH * NH * specAmp : 0;
          r += L.c[0] * sp * (ar * NL + NH * sr); g += L.c[1] * sp * (ag * NL + NH * sg); b += L.c[2] * sp * (ab * NL + NH * sb);
        }
        let lr = clamp01(ar * AC[0] + ex * r), lg = clamp01(ag * AC[1] + ex * g), lb = clamp01(ab * AC[2] + ex * b);
        if (mask) {                                   // 只照圈出来的区域：区域外保持原图，羽化边渐变
          const m = mask[Math.min(H - 1, ((j + 0.5) / f) | 0) * W + Math.min(W - 1, ((i + 0.5) / f) | 0)];
          lr = ar + (lr - ar) * m; lg = ag + (lg - ag) * m; lb = ab + (lb - ab) * m;
        }
        o[q * 4] = Math.round(lr * 255);
        o[q * 4 + 1] = Math.round(lg * 255);
        o[q * 4 + 2] = Math.round(lb * 255);
        o[q * 4 + 3] = p[q * 4 + 3];
      }
    }
    const c = document.createElement('canvas'); c.width = w; c.height = h; c.getContext('2d').putImageData(out, 0, 0);
    return c;
  }

  // ---------- 预览 + 画布上的灯 ----------
  let disp = 1, drag = null, timer = 0;
  const view = () => $('leView'), ovl = () => $('leOvl');
  function toScreen(x, yUp) { return [x * disp, (H - yUp) * disp]; }
  function toPS(sx, sy) { return [sx / disp, H - sy / disp]; }
  function drawPreview(c) {
    const cv = view(), g = cv.getContext('2d');
    const bgv = $('leBg').value;
    if (bgv === 'check') { for (let y = 0; y < cv.height; y += 8) for (let x = 0; x < cv.width; x += 8) { g.fillStyle = ((x + y) / 8) % 2 ? '#444' : '#2a2a2a'; g.fillRect(x, y, 8, 8); } }
    else { g.fillStyle = bgv; g.fillRect(0, 0, cv.width, cv.height); }
    g.imageSmoothingQuality = 'high'; g.drawImage(c, 0, 0, cv.width, cv.height);
  }
  function conePoly(L, deg) {                       // 聚光锥（偏离灯轴 deg 度）与画面 z=0 的交线
    const a = norm([L.tar[0] - L.pos[0], L.tar[1] - L.pos[1], L.tar[2] - L.pos[2]]);
    const up = Math.abs(a[2]) < 0.99 ? [0, 0, 1] : [0, 1, 0];
    let u = [up[1] * a[2] - up[2] * a[1], up[2] * a[0] - up[0] * a[2], up[0] * a[1] - up[1] * a[0]]; u = norm(u);
    const v = [a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0]];
    const pts = [], ct = Math.cos(deg * RAD), st = Math.sin(deg * RAD);
    for (let i = 0; i <= 72; i++) {
      const ph = i / 72 * 2 * Math.PI, d = [0, 1, 2].map(k => a[k] * ct + (u[k] * Math.cos(ph) + v[k] * Math.sin(ph)) * st);
      if (d[2] >= -1e-3) { pts.push(null); continue; }
      const t = -L.pos[2] / d[2]; pts.push([L.pos[0] + d[0] * t, L.pos[1] + d[1] * t]);
    }
    return pts;
  }
  function drawOverlay() {
    const cv = ovl(), g = cv.getContext('2d'); g.clearRect(0, 0, cv.width, cv.height);
    // 选区轮廓（黑白双线，任何底色都看得清）
    for (const P of (cur ? polys.concat([cur]) : polys)) {
      [['#000', 3, []], ['#fff', 1.5, [6, 4]]].forEach(([c, lw, da]) => { g.strokeStyle = c; g.lineWidth = lw; g.setLineDash(da); g.beginPath();
        P.forEach(([x, y], i) => i ? g.lineTo(x * disp, y * disp) : g.moveTo(x * disp, y * disp)); if (P !== cur) g.closePath(); g.stroke(); });
      g.setLineDash([]);
    }
    if ($('leSelMode').value !== 'off') return;          // 画选区时不显示灯，免得误拖
    lights.forEach((L, idx) => {
      const on = idx === sel, col = on ? '#ffd400' : 'rgba(255,255,255,.55)'; g.strokeStyle = col; g.fillStyle = col; g.lineWidth = on ? 2 : 1;
      if (L.type === 'point') {
        const [x, y] = toScreen(L.pos[0], L.pos[1]);
        g.beginPath(); g.arc(x, y, Math.max(6, L.pos[2] * disp), 0, 7); g.stroke();
        g.beginPath(); g.arc(x, y, 5, 0, 7); g.fill();
      } else if (L.type === 'spot') {
        [[45, []], [45 * Math.pow(2 / 3, 1 / afpwOf(L.hotspot)), [4, 3]]].forEach(([deg, dash]) => {
          g.setLineDash(dash); g.beginPath(); let pen = false;
          for (const p of conePoly(L, deg)) { if (!p) { pen = false; continue; } const [x, y] = toScreen(p[0], p[1]); if (pen) g.lineTo(x, y); else { g.moveTo(x, y); pen = true; } }
          g.stroke(); g.setLineDash([]);
        });
        const [tx, ty] = toScreen(L.tar[0], L.tar[1]), [px, py] = toScreen(L.pos[0], L.pos[1]);
        g.beginPath(); g.moveTo(px, py); g.lineTo(tx, ty); g.stroke();
        g.beginPath(); g.arc(tx, ty, 5, 0, 7); g.fill();
        g.beginPath(); g.arc(px, py, 6, 0, 7); g.stroke(); g.beginPath(); g.arc(px, py, 2, 0, 7); g.fill();
      } else {
        const R = 55, cx = cv.width / 2, cy = cv.height / 2, d = norm(L.dir);
        g.beginPath(); g.arc(cx, cy, R, 0, 7); g.stroke();
        const hx = cx + (-d[0]) * R, hy = cy - (-d[1]) * R;       // 手柄 = 光从哪边来
        g.beginPath(); g.moveTo(cx, cy); g.lineTo(hx, hy); g.stroke(); g.beginPath(); g.arc(hx, hy, 6, 0, 7); g.fill();
      }
    });
  }
  function handles() {
    const out = [];
    lights.forEach((L, idx) => {
      if (L.type === 'point') { const [x, y] = toScreen(L.pos[0], L.pos[1]); out.push({ idx, kind: 'pmove', x, y }); out.push({ idx, kind: 'pring', x, y, r: Math.max(6, L.pos[2] * disp) }); }
      else if (L.type === 'spot') { const t = toScreen(L.tar[0], L.tar[1]), p = toScreen(L.pos[0], L.pos[1]); out.push({ idx, kind: 'starget', x: t[0], y: t[1] }); out.push({ idx, kind: 'ssource', x: p[0], y: p[1] }); }
      else { const cv = ovl(), d = norm(L.dir); out.push({ idx, kind: 'inf', x: cv.width / 2 - d[0] * 55, y: cv.height / 2 + d[1] * 55 }); }
    });
    return out;
  }
  function pick(sx, sy) {
    let best = null, bd = 12;
    for (const h of handles()) {
      const d = h.kind === 'pring' ? Math.abs(Math.hypot(sx - h.x, sy - h.y) - h.r) : Math.hypot(sx - h.x, sy - h.y);
      if (d < bd && (h.idx === sel || !best || best.idx !== sel)) { bd = d; best = h; }
    }
    return best;
  }

  // ---------- 面板 ----------
  function syncPanel() {
    const L = lights[sel];
    $('leLights').innerHTML = lights.map((l, i) => `<span class="leChip" data-i="${i}" style="display:inline-block;margin:2px 4px 2px 0;padding:2px 8px;border-radius:10px;cursor:pointer;background:${i === sel ? '#4a4a20' : '#333'};border:1px solid ${i === sel ? '#ffd400' : '#555'}">
      <input type="checkbox" data-on="${i}" ${l.on ? 'checked' : ''} title="开/关这盏灯"> ${TYPE_ZH[l.type]} ${i + 1}</span>`).join('');
    $('leLights').querySelectorAll('.leChip').forEach(e => e.onclick = ev => { if (ev.target.dataset.on != null) return; sel = +e.dataset.i; syncPanel(); drawOverlay(); });
    $('leLights').querySelectorAll('[data-on]').forEach(e => e.onchange = () => { lights[+e.dataset.on].on = e.checked; schedule(); });
    $('leLightBox').style.display = L ? '' : 'none';
    if (L) {
      $('leType').value = L.type; $('leColor').value = L.color;
      $('leInt').value = Math.round(L.intensity); $('leIntN').value = +L.intensity.toFixed(1);
      $('leHot').value = Math.round(L.hotspot); $('leHotN').value = +L.hotspot.toFixed(1);
      $('leHotRow').style.display = L.type === 'spot' ? '' : 'none';
      $('leZRow').style.display = L.type === 'infinite' ? 'none' : '';
      if (L.pos) $('leZ').value = Math.round(L.pos[2]);
    }
    syncDir();
    $('leColz').value = G.colorize;
    [['leExp', 'exposure'], ['leGlos', 'gloss'], ['leMet', 'metallic'], ['leAmb', 'ambience'], ['leHgt', 'height']].forEach(([id, k]) => { $(id).value = G[k]; $(id + 'N').value = G[k]; });
    $('leTex').value = G.texture; $('leSmooth').value = G.smooth; $('leSmoothN').value = G.smooth;
  }
  function schedule(fast) {
    clearTimeout(timer);
    drawOverlay();
    if (!srcData) return;
    if (fast) { drawPreview(render(360)); return; }
    timer = setTimeout(() => { const t0 = performance.now(); const c = render(Math.max(view().width, view().height)); drawPreview(c); $('leTime').textContent = `（预览 ${Math.round(performance.now() - t0)} ms）`; }, 30);
  }
  function setImage(im) {
    W = im.width; H = im.height;
    srcCanvas = document.createElement('canvas'); srcCanvas.width = W; srcCanvas.height = H;
    const g = srcCanvas.getContext('2d'); g.drawImage(im, 0, 0); srcData = g.getImageData(0, 0, W, H);
    // 画布按固定上限 720×560 取像素，显示时再用 CSS 缩到容器宽度（手机上也不溢出）；拖动坐标按实际显示尺寸换算
    disp = Math.min(1, 720 / W, 560 / H);
    [view(), ovl()].forEach(c => { c.width = Math.round(W * disp); c.height = Math.round(H * disp); c.style.width = '100%'; c.style.height = '100%'; });
    const st = $('leStage'); st.style.width = view().width + 'px'; st.style.maxWidth = '100%'; st.style.height = 'auto'; st.style.aspectRatio = view().width + ' / ' + view().height;
    polys = []; cur = null; mask = null;
    fromPreset(LE_PRESETS[+$('lePreset').value] || LE_PRESETS[0]);
    syncPanel(); schedule();
  }
  function sample() {                               // 示例：带凸起字和圆环的灰底，纹理用红通道
    const c = document.createElement('canvas'); c.width = 640; c.height = 420; const g = c.getContext('2d');
    g.fillStyle = '#7a7a7a'; g.fillRect(0, 0, 640, 420);
    g.fillStyle = '#e6e6e6'; g.font = 'bold 150px "Arial Black", Impact, sans-serif'; g.textAlign = 'center'; g.fillText('HOI4', 320, 210);
    g.lineWidth = 16; g.strokeStyle = '#d0d0d0'; g.beginPath(); g.arc(320, 300, 70, 0, 7); g.stroke();
    g.filter = 'blur(3px)'; g.drawImage(c, 0, 0); g.filter = 'none';
    const im = new Image(); im.onload = () => { setImage(im); G.texture = 'r'; G.height = 12; syncPanel(); schedule(); }; im.src = c.toDataURL();
  }

  // 事件
  $('lePreset').innerHTML = LE_PRESETS.map((p, i) => `<option value="${i}">${p.name}（${p.en}）</option>`).join('');
  $('lePreset').oninput = () => { if (!srcData) return; const t = G.texture; fromPreset(LE_PRESETS[+$('lePreset').value]); G.texture = t; syncPanel(); schedule(); };
  $('leUp').onchange = e => { const f = e.target.files[0]; if (!f) return; const im = new Image(); im.onload = () => setImage(im); im.src = URL.createObjectURL(f); };
  $('leSample').onclick = sample;
  ['point', 'spot', 'infinite'].forEach(t => $('leAdd_' + t).onclick = () => { if (!srcData) return; lights.push(newLight(t)); sel = lights.length - 1; syncPanel(); schedule(); });
  $('leDel').onclick = () => { if (!lights.length) return; lights.splice(sel, 1); sel = Math.max(0, sel - 1); syncPanel(); schedule(); };
  $('leType').oninput = () => {
    const L = lights[sel]; if (!L) return; const t = $('leType').value, M = Math.max(W, H);
    if (t === 'infinite' && !L.dir) L.dir = L.pos ? norm([W / 2 - L.pos[0], H / 2 - L.pos[1], -L.pos[2]]) : norm([0.5, -0.5, -0.7]);
    if (t !== 'infinite' && !L.pos) L.pos = [W / 2, H / 2, 0.3 * M];
    if (t === 'spot' && !L.tar) L.tar = [L.pos[0] - 0.15 * M, L.pos[1] - 0.15 * M, 0];
    L.type = t; syncPanel(); schedule();
  };
  $('leColor').oninput = () => { lights[sel].color = $('leColor').value; schedule(); };
  const pair = (id, set) => { $(id).oninput = () => { $(id + 'N').value = $(id).value; set(+$(id).value); schedule(); }; $(id + 'N').onchange = () => { $(id).value = $(id + 'N').value; set(+$(id + 'N').value); schedule(); }; };
  pair('leInt', v => lights[sel].intensity = v);
  pair('leHot', v => lights[sel].hotspot = v);
  pair('leExp', v => G.exposure = v); pair('leGlos', v => G.gloss = v); pair('leMet', v => G.metallic = v); pair('leAmb', v => G.ambience = v);
  // 高度只有选了纹理通道才起作用（PS 里纹理为「无」时高度是灰的）；这里拖高度时自动换成「红」通道，免得拖了没反应
  pair('leSmooth', v => G.smooth = v);
  pair('leHgt', v => { G.height = v; if (G.texture === 'none' && v > 0) { G.texture = 'r'; $('leTex').value = 'r'; } });
  $('leZ').onchange = () => { const L = lights[sel]; if (L && L.pos) { L.pos[2] = Math.max(1, +$('leZ').value); schedule(); } };
  $('leColz').oninput = () => { G.colorize = $('leColz').value; schedule(); };
  $('leTex').oninput = () => { G.texture = $('leTex').value; schedule(); };
  $('leBg').oninput = () => schedule();
  const O = () => ovl();
  const imgPt = e => { const r = O().getBoundingClientRect(); return [(e.clientX - r.left) * O().width / r.width / disp, (e.clientY - r.top) * O().height / r.height / disp]; };
  function finishPoly() { if (cur && cur.length > 2) polys.push(cur); cur = null; buildMask(); schedule(); }
  O().addEventListener('dblclick', () => { if ($('leSelMode').value === 'poly' && cur) finishPoly(); });
  O().addEventListener('pointerdown', e => {
    const mode = $('leSelMode').value;
    if (mode !== 'off') {                            // 画选区：套索 = 按住拖；多边形 = 点一下加一个点，点回起点或双击收尾；按住 Shift 加选
      if (!srcData) return;
      const pt = imgPt(e);
      if (mode === 'lasso') { if (!e.shiftKey) polys = []; cur = [pt]; O().setPointerCapture(e.pointerId); }
      else if (!cur) { if (!e.shiftKey) polys = []; cur = [pt]; }
      else if (cur.length > 2 && Math.hypot(pt[0] - cur[0][0], pt[1] - cur[0][1]) * disp < 10) { finishPoly(); return; }
      else cur.push(pt);
      drawOverlay(); return;
    }
    const r = O().getBoundingClientRect(), sx = (e.clientX - r.left) * O().width / r.width, sy = (e.clientY - r.top) * O().height / r.height;
    const h = pick(sx, sy); if (!h) return;
    sel = h.idx; syncPanel(); const L = lights[sel];
    drag = { h, sx, sy, pos: L.pos && L.pos.slice(), tar: L.tar && L.tar.slice() };
    O().setPointerCapture(e.pointerId); drawOverlay();
  });
  O().addEventListener('pointermove', e => {
    if ($('leSelMode').value === 'lasso' && cur && e.buttons) { const pt = imgPt(e), q = cur[cur.length - 1]; if (Math.hypot(pt[0] - q[0], pt[1] - q[1]) * disp > 2) { cur.push(pt); drawOverlay(); } return; }
    if (!drag) return;
    const r = O().getBoundingClientRect(), sx = (e.clientX - r.left) * O().width / r.width, sy = (e.clientY - r.top) * O().height / r.height;
    const L = lights[drag.h.idx], [x, y] = toPS(sx, sy), [x0, y0] = toPS(drag.sx, drag.sy), dx = x - x0, dy = y - y0;
    switch (drag.h.kind) {
      case 'pmove': L.pos[0] = drag.pos[0] + dx; L.pos[1] = drag.pos[1] + dy; break;
      case 'pring': L.pos[2] = Math.max(2, Math.hypot(x - L.pos[0], y - L.pos[1])); break;
      case 'starget': L.pos[0] = drag.pos[0] + dx; L.pos[1] = drag.pos[1] + dy; L.tar[0] = drag.tar[0] + dx; L.tar[1] = drag.tar[1] + dy; break;
      case 'ssource': L.pos[0] = drag.pos[0] + dx; L.pos[1] = drag.pos[1] + dy; break;
      case 'inf': {
        let ux = (sx - O().width / 2) / 55, uy = -(sy - O().height / 2) / 55; const m = Math.hypot(ux, uy); if (m > 0.995) { ux *= 0.995 / m; uy *= 0.995 / m; }
        L.dir = [-ux, -uy, -Math.sqrt(Math.max(0, 1 - ux * ux - uy * uy))]; break;
      }
    }
    if (L.pos) $('leZ').value = Math.round(L.pos[2]);
    syncDir();
    schedule(true);
  });
  const end = () => {
    if ($('leSelMode').value === 'lasso' && cur) { finishPoly(); return; }
    if (drag) { drag = null; schedule(); }
  };
  O().addEventListener('pointerup', end); O().addEventListener('pointercancel', end);
  let dirT = 0;
  const dirPair = id => {
    const apply = v => { const L = lights[sel]; if (!L) return; const A = getAngles(L); if (!A) return;
      if (id === 'leAz') setAngles(L, v, A[1]); else setAngles(L, A[0], v);
      if (L.pos) $('leZ').value = Math.round(L.pos[2]); };
    $(id).oninput = () => { $(id + 'N').value = $(id).value; apply(+$(id).value); schedule(true); clearTimeout(dirT); dirT = setTimeout(() => schedule(), 200); };
    $(id + 'N').onchange = () => { $(id).value = $(id + 'N').value; apply(+$(id + 'N').value); schedule(); };
  };
  dirPair('leAz'); dirPair('leEl');
  $('leSelMode').oninput = () => { cur = null; ovl().style.cursor = $('leSelMode').value === 'off' ? 'crosshair' : 'cell'; drawOverlay(); };
  $('leSelClear').onclick = () => { polys = []; cur = null; mask = null; schedule(); };
  $('leFeather').oninput = () => { $('leFeatherV').textContent = $('leFeather').value + ' px'; clearTimeout(dirT); dirT = setTimeout(() => { buildMask(); schedule(); }, 120); };
  $('leInv').onchange = () => { buildMask(); schedule(); };
  $('leExport').onclick = () => {
    if (!srcData) return;
    const c = render(0); c.toBlob(b => {
      const u = URL.createObjectURL(b), a = $('leDl'); a.href = u; a.download = `lighting_${W}x${H}.png`; a.style.display = 'inline'; a.textContent = `下载 PNG（${W}×${H}）`;
      const im = $('leImg'); im.src = u; im.style.cssText = 'display:block;margin-top:8px;max-width:100%;image-rendering:auto';
    }, 'image/png');
  };
  window.psLighting = { get lights() { return lights; }, G, render, setImage, setPolys: P => { polys = P; buildMask(); schedule(); }, getAngles, setAngles, get mask() { return mask; }, fromPreset: i => { fromPreset(LE_PRESETS[i]); syncPanel(); schedule(); } };
})();
