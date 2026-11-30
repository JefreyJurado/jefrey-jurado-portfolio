// Page background: a field of print-style halftone dots on a plane tilted away from the viewer, with a slow
// ripple running through it. Each dot's size follows the wave, like halftone shading; the ripple's centre drifts
// on its own and eases toward the pointer or finger. One fixed, full-viewport Canvas2D behind the content,
// decorative only (aria-hidden, no pointer events), in the theme's accent colour at low opacity.
// Started by Base.astro after load. DPR capped (1.5, 1 on phones), redrawn at most 30 times a second, paused in
// a hidden tab or while the image viewer is open, one still frame under reduced motion.
const TAU = Math.PI * 2;

export function mountHalftone() {
  const cv = document.createElement('canvas');
  cv.className = 'halftone';
  cv.setAttribute('aria-hidden', 'true');
  document.body.prepend(cv);
  const ctx = cv.getContext('2d');
  if (!ctx) return;

  const root = document.documentElement;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let w = 0, h = 0, gap = 26, color = '#0b2c5f', alpha = 0.1;
  let raf = 0, last = 0;
  const t0 = performance.now();
  // Ripple centre: where it is, and where it is heading (the pointer, once there is one).
  const origin = { x: 0, y: 0, tx: 0, ty: 0, pointer: false };

  const theme = () => {
    color = getComputedStyle(root).getPropertyValue('--brand-text').trim() || color;
    alpha = root.dataset.theme === 'dark' ? 0.16 : 0.1;
  };

  const size = () => {
    const small = innerWidth < 640;
    const dpr = Math.min(devicePixelRatio || 1, small ? 1 : 1.5);
    w = innerWidth;
    h = innerHeight;
    cv.width = Math.round(w * dpr);
    cv.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    gap = small ? 22 : 26;
    if (!origin.pointer) {
      origin.x = origin.tx = w * 0.5;
      origin.y = origin.ty = h * 0.55;
    }
  };

  const draw = (t: number) => {
    if (!origin.pointer) {
      // No pointer yet: let the centre wander slowly.
      origin.tx = w * (0.5 + 0.28 * Math.sin(t * 0.07));
      origin.ty = h * (0.55 + 0.2 * Math.sin(t * 0.05 + 1));
    }
    origin.x += (origin.tx - origin.x) * 0.04;
    origin.y += (origin.ty - origin.y) * 0.04;

    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = color;
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    const rows = Math.ceil(h / gap) + 6;
    for (let j = 0; j < rows; j++) {
      const d = j / (rows - 1); // 0 = far (top) .. 1 = near (bottom)
      const scale = 0.5 + 0.6 * d; // farther rows are smaller and closer together
      const y0 = h * (1.12 * (0.35 * d * d + 0.65 * d)) - gap;
      const step = gap * scale;
      const cols = Math.ceil(w / step) + 2;
      for (let i = 0; i < cols; i++) {
        const x = w / 2 + (i - cols / 2) * step;
        const dx = x - origin.x;
        const dy = (y0 - origin.y) * 1.4;
        const dist = Math.sqrt(dx * dx + dy * dy);
        // A ring travelling out from the centre, over a slow diagonal swell.
        const z = 0.6 * Math.sin(dist * 0.018 - t * 1.1) * Math.exp(-dist / 900) + 0.4 * Math.sin(x * 0.006 + y0 * 0.009 + t * 0.6);
        const r = scale * (0.9 + 1.7 * (0.5 + 0.5 * z));
        const y = y0 - z * 7 * scale;
        ctx.moveTo(x + r, y);
        ctx.arc(x, y, r, 0, TAU);
      }
    }
    ctx.fill();
    ctx.globalAlpha = 1;
  };

  const paused = () => document.hidden || !!document.querySelector('dialog[open]');
  const loop = (now: number) => {
    if (now - last >= 33 && !paused()) {
      last = now;
      draw((now - t0) / 1000);
    }
    raf = document.hidden ? 0 : requestAnimationFrame(loop);
  };
  const start = () => {
    if (!raf && !still && !document.hidden) raf = requestAnimationFrame(loop);
  };
  const redraw = () => draw(still ? 6 : (performance.now() - t0) / 1000);

  const aim = (x: number, y: number) => {
    origin.pointer = true;
    origin.tx = x;
    origin.ty = y;
  };
  if (!still) {
    addEventListener('pointermove', (e) => aim(e.clientX, e.clientY), { passive: true });
    addEventListener('touchstart', (e) => aim(e.touches[0].clientX, e.touches[0].clientY), { passive: true });
  }

  theme();
  size();
  redraw();
  addEventListener('resize', () => {
    size();
    redraw();
  });
  document.addEventListener('visibilitychange', start);
  new MutationObserver(() => {
    theme();
    redraw();
  }).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  cv.classList.add('in');
  start();
}
