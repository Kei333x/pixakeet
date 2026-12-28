"use strict";
// The crested budgerigar of the photo app. Same skeleton as Sir Locksalot and Tweakatoo, other plumage and one prop, a print:
// head radius 100, head centre at 0,0, beak to the right. The crest shows the state; it never replaces the written one.
const Bird = (() => {
  const NS = "http://www.w3.org/2000/svg";
  const GOLD = "#FFDC55", GOLD2 = "#F2BE2E", INK = "#12181F", WHITE = "#FBFBF6";
  // Two plumages on one skeleton. The white cockatoo has a heavier hooked beak, a fuller crest, a pale ring round the eye.
  const KIND = {
    budgie: { body: "#35B8C9", shade: "#1F93A8", wing: "#FFF0B8", cov: "#FFF0B8", tail: "#1B4F8F", tail2: "#2A6DB8", bar: "#1D3550", face: "#FFF3C4", beak: "#E9A13B", jaw: "#B87420", leg: "#8FA3B5", len: .62, fat: 1.7, tl: .95 },
  };
  // Crest poses: root and tip angle of the front feather, then of the back one; 0 = flat, 3 = upright.
  const POSE = [
    { f: [150, 178], b: [166, 196], L: 1.12, c: 14 },
    { f: [126, 149], b: [156, 170], L: 1.0, c: 42 },
    { f: [96, 124], b: [140, 152], L: 1.06, c: 34 },
    { f: [68, 80], b: [116, 124], L: 1.14, c: -14 },
  ];
  // Crest feathers, front to back: root x and y, length, width.
  const FEATHERS = [[58, -66, .54, 9.5], [46, -76, .80, 11.5], [32, -83, 1, 12.5], [15, -88, .94, 12], [-2, -91, .78, 11.5], [-18, -91, .56, 10]];
  const n1 = v => Math.round(v * 10) / 10, mix = (a, b, t) => a + (b - a) * t, rad = d => d * Math.PI / 180;

  // Smooth closed curve; a point with a third value of 1 is a corner.
  function sp(pts, closed = true, k = 1 / 6) {
    const n = pts.length, g = j => closed ? pts[(j + n) % n] : pts[Math.max(0, Math.min(n - 1, j))];
    let o = `M${n1(pts[0][0])},${n1(pts[0][1])}`;
    for (let i = 0; i < (closed ? n : n - 1); i++) {
      const a = g(i - 1), b = g(i), c = g(i + 1), d = g(i + 2), A = b[2] ? b : a, D = c[2] ? c : d, kb = k * (b[2] ? 1.6 : 1), kc = k * (c[2] ? 1.6 : 1);
      o += `C${n1(b[0] + (c[0] - A[0]) * kb)},${n1(b[1] + (c[1] - A[1]) * kb)} ${n1(c[0] - (D[0] - b[0]) * kc)},${n1(c[1] - (D[1] - b[1]) * kc)} ${n1(c[0])},${n1(c[1])}`;
    }
    return o + (closed ? "Z" : "");
  }
  // Tapered feather: leaves the root at a0 degrees and ends at a1 (0 = right, 90 = up); curl bends the tip.
  function feather(x, y, a0, a1, L, w, curl = 0, peak = .36, base = .6) {
    const N = 32, n = 8, pts = [[x, y]], l = [], r = [];
    const an = t => { const u = Math.max(0, (t - .5) / .5); return rad(a0 + (a1 - a0) * Math.min(1, t * 1.5) ** 1.1 - curl * u * u * (3 - 2 * u)); };
    for (let i = 0; i < N; i++) { const a = an((i + .5) / N), p = pts[pts.length - 1]; pts.push([p[0] + Math.cos(a) * L / N, p[1] - Math.sin(a) * L / N]); }
    for (let j = 0; j < n; j++) {
      const t = j / n, p = pts[Math.round(t * N)], a = an(t), nx = -Math.sin(a), ny = -Math.cos(a);
      const q = t < peak ? w * (base + (1 - base) * Math.sin(t / peak * Math.PI / 2)) : w * ((1 - t) / (1 - peak)) ** .8;
      l.push([p[0] + nx * q, p[1] + ny * q]); r.push([p[0] - nx * q, p[1] - ny * q]);
    }
    const e = pts[pts.length - 1];
    return sp([...l, [e[0], e[1], 1], ...r.reverse()]);
  }
  function crest(lift, K) {
    const i = Math.max(0, Math.min(2, Math.floor(lift))), t = lift - i, A = POSE[i], B = POSE[i + 1], q = (a, b) => mix(a, b, t);
    return FEATHERS.map(([x, y, l, w], k) => {
      const s = k / (FEATHERS.length - 1);
      return feather(x, y + 12, mix(q(A.f[0], B.f[0]), q(A.b[0], B.b[0]), s), mix(q(A.f[1], B.f[1]), q(A.b[1], B.b[1]), s), 215 * K.len * l * q(A.L, B.L), w * K.fat, q(A.c, B.c) * (1 - .3 * s));
    });
  }
  const HEAD = sp([[-20, -98], [38, -90], [78, -60], [96, -14], [92, 36], [66, 82], [10, 104], [-52, 94], [-92, 48], [-101, -12], [-78, -66]]);
  const FACE = sp([[-34, -95], [4, -99], [44, -88], [80, -58], [97, -12], [93, 38], [68, 80], [24, 100], [-14, 86], [-38, 48], [-44, 4], [-30, -46]]);
  const HOOK = sp([[70, -46, 1], [104, -40], [134, -12], [138, 26], [122, 68, 1], [114, 44], [96, 36], [72, 40, 1]]);
  const HOOK_LO = sp([[66, 30, 1], [98, 38], [100, 58], [82, 70], [62, 62, 1]]);
  const HOOK_GREASE = sp([[122, -26, 1], [134, -12], [138, 26], [122, 68, 1], [118, 46], [126, 24], [116, 6], [126, -8]]);
  const BEAK = sp([[76, -22, 1], [98, -16], [112, 6], [106, 46, 1], [94, 36], [74, 34, 1]]);
  const CERE = sp([[70, -40], [88, -40], [100, -26], [96, -12], [74, -12]]);
  const BEAK_LO = sp([[72, 30, 1], [99, 38], [95, 54], [72, 60, 1]]);
  const BODY = sp([[-88, -44], [-104, 0], [-112, 60], [-124, 120], [-134, 200], [-124, 290], [-94, 368], [-48, 420], [6, 432], [62, 406], [108, 340], [134, 250], [134, 160], [112, 84], [90, 20], [40, -60], [-50, -70]]);
  const THROAT = sp([[-20, 98, 1], [26, 103], [62, 88], [94, 34, 1], [108, 82], [72, 128], [14, 136]]);
  const WING_SHAPE = sp([[-44, 118], [22, 122], [58, 172], [58, 250], [26, 350], [-26, 444], [-80, 520, 1], [-112, 440], [-134, 340], [-140, 230], [-112, 146]]);
  const COV = sp([[-44, 118], [24, 120], [62, 170], [62, 222], [40, 262, 1], [16, 248], [4, 290, 1], [-24, 270], [-38, 314, 1], [-64, 290], [-80, 330, 1], [-106, 296], [-134, 308, 1], [-140, 215], [-112, 146]]);
  const BAR = sp([[44, 138, 1], [72, 186], [68, 256], [34, 350], [-26, 436, 1], [2, 344], [24, 270], [32, 206]]);
  const TAIL = [[-18, -98, 250, 19, 1], [10, -88, 250, 19, 1], [-10, -95, 330, 19, 2], [4, -91, 330, 18, 1], [-3, -93, 400, 16, 2]];
  const TOE = [-17, 17, 0];
  const BODY_SCALE = .9; // a big head reads as a character, a small one as a field guide
  let uid = 0;

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.append(e);
    return e;
  }

  // Draws the bird into an <svg>. bust leaves out the wing tips, the feet and the tail.
  function build(svg, bust = false, kind = "budgie") {
    const K = KIND[kind], too = false;
    const clip = "bird-eye-" + (++uid);
    const path = (parent, d, fill, more) => el("path", { d, fill, ...more }, parent);
    const line = (parent, d, stroke, width, more) => path(parent, d, "none", { stroke, "stroke-width": width, "stroke-linecap": "round", ...more });

    const root = el("g", {}, svg), trunk = el("g", {}, root);
    const tail = el("g", {}, trunk), feet = [];
    if (!bust) for (const [dx, a, L, w, q] of TAIL) path(tail, feather(-46 + dx, 372, a, a, L * K.tl, too ? w * 1.35 : w, 0, .35, .9), q === 1 ? K.tail : K.tail2);
    path(trunk, BODY, K.body);
    path(trunk, THROAT, K.shade, { "fill-opacity": .6 });
    if (!bust) for (const [x, y] of [[8, 420], [44, 412]]) {
      const g = el("g", {}, trunk);
      feet.push([g, x, y]);
      for (const dx of TOE) path(g, sp([[dx - 10, -10], [dx, -18], [dx + 10, -10], [dx + 9, 20], [dx, 32], [dx - 9, 20]]), K.leg);
      path(trunk, feather(x === 8 ? -66 : -46, 372, x === 8 ? -96 : -99, x === 8 ? -96 : -99, (x === 8 ? 250 : 215) * (too ? .8 : 1), 20, 0, .4, .9), K.tail);
    }
    path(trunk, WING_SHAPE, K.wing);
    path(trunk, COV, K.cov, { stroke: K.cov, "stroke-width": 4 });
    for (const [x, y, w] of [[-96, 170, 30], [-46, 158, 32], [4, 164, 30], [-112, 224, 28], [-66, 216, 32], [-14, 220, 32], [30, 222, 22], [-104, 284, 28], [-56, 278, 32], [-6, 280, 28], [-92, 344, 26], [-48, 340, 26], [-86, 400, 20]]) line(trunk, `M${x - w * .7},${y}Q${x},${y + w} ${x + w * .7},${y}`, K.bar, 9);

    const head = el("g", {}, root), crestG = el("g", {}, head), feathers = [];
    for (const i of [5, 3, 1, 4, 2, 0]) feathers[i] = path(crestG, "", i % 2 ? "#FFE27A" : "#FFF3C4");
    const jaw = path(head, too ? HOOK_LO : BEAK_LO, K.jaw);
    const tool = el("g", {}, head);
    // The print: white border, one tiny landscape. Held by its corner.
    const print = el("g", { transform: "translate(-22 -8)" }, tool);
    el("rect", { x: 0, y: 0, width: 168, height: 190, rx: 7, fill: "#FFFFFF" }, print);
    el("rect", { x: 14, y: 14, width: 140, height: 126, fill: "#FF8A5B" }, print);
    el("circle", { cx: 104, cy: 66, r: 23, fill: "#FFE27A" }, print);
    path(print, "M14,140V104L54,68L88,106L110,88L154,122V140Z", "#16324F");
    path(head, too ? HOOK : BEAK, K.beak);
    path(head, HEAD, K.body);
    for (const [a, b, c, d] of [[-74, -62, -46, -18], [-90, -34, -56, 6], [-96, 0, -60, 34], [-90, 34, -56, 60], [-72, 62, -38, 82]]) line(head, `M${a},${b}Q${(a + c) / 2 + 10},${(b + d) / 2 - 8} ${c},${d}`, "#1D3550", 8);
    path(head, FACE, K.face);
    path(head, CERE, "#3C6FC4");
    for (const [cx, cy] of [[20, 88], [48, 78]]) el("circle", { cx, cy, r: 7, fill: "#1D3550" }, head);
    el("circle", { cx: -2, cy: 32, r: 30, fill: "#F2641C" }, head);


    // The lid is clipped to the eye, so one number closes it.
    const eye = el("g", { transform: "translate(43 -20)" }, head), ball = el("g", {}, eye);
    if (K.ring) el("circle", { r: 27, fill: K.ring }, eye).parentNode.prepend(eye.lastChild);
    el("circle", { r: 18.5, fill: INK }, ball);
    const glint = el("circle", { cx: 5.5, cy: -6, r: 5.4, fill: WHITE }, ball);
    el("circle", { r: 20 }, el("clipPath", { id: clip }, eye));
    const lid = el("rect", { x: -26, y: -64, width: 52, height: 44, fill: K.face }, el("g", { "clip-path": `url(#${clip})` }, ball));
    const shut = line(eye, "M-17,-1Q0,13 17,-1", INK, 6.5, { opacity: 0 });

    // lift: crest; tool: degrees the spanner has turned; nod, lean, tail: degrees; lx, ly: gaze, -1 to 1.
    const now = { lift: 1, tool: 0, nod: 0, lean: 18, blink: 0, eye: 1, lx: 0, ly: 0, beak: 0, tail: 0 };
    function set(v) {
      const s = Object.assign(now, v);
      crest(s.lift, K).forEach((d, i) => feathers[i].setAttribute("d", d));
      trunk.setAttribute("transform", `rotate(${n1(s.lean)}) scale(${BODY_SCALE})`);
      tail.setAttribute("transform", `rotate(${n1(s.tail)} -40 372)`);
      for (const [g, x, y] of feet) g.setAttribute("transform", `translate(${x} ${y}) rotate(${n1(-s.lean)})`);
      head.setAttribute("transform", `rotate(${n1(s.nod)})`);
      jaw.setAttribute("transform", `rotate(${n1(s.beak)} 74 34)`);
      const closed = s.blink > .85;
      ball.setAttribute("transform", `translate(${n1(s.lx * 4)} ${n1(s.ly * 3)}) scale(${n1(s.eye * 100) / 100})`);
      ball.setAttribute("opacity", closed ? 0 : 1);
      shut.setAttribute("opacity", closed ? 1 : 0);
      glint.setAttribute("cx", n1(5.5 + s.lx * 3));
      glint.setAttribute("cy", n1(-6 + s.ly * 3));
      lid.setAttribute("transform", `translate(0 ${n1(s.blink * 40)})`);
      tool.setAttribute("transform", `translate(100 34) rotate(${n1(8 + s.tool)})`);
    }
    set({});
    return { now, set };
  }

  // Height of the perch below the head centre, for the resting lean.
  const PERCH_Y = (() => { const a = rad(18); return Math.round((26 * Math.sin(a) + 416 * Math.cos(a) + 26) * BODY_SCALE); })();

  // A bird that moves: every number follows its target with a spring, and nothing runs once it is still.
  const SPRING = { tool: [190, 15], lift: [230, 15], nod: [150, 15], blink: [2600, 100], beak: [420, 26], lx: [260, 30], ly: [260, 30], tail: [90, 9] };
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  function live(svg, pose, bust, kind) {
    const bird = build(svg, bust, kind), speed = {};
    let base = { ...bird.now, ...pose }, goal = { ...base }, frame = 0, last = 0, back = 0;
    bird.set(goal);
    function step(t) {
      const dt = Math.min(.032, (t - last) / 1000 || .016), next = {};
      last = t;
      let moving = false;
      for (const k in goal) {
        const [stiff, damp] = SPRING[k] || [150, 20];
        let x = bird.now[k], v = speed[k] || 0;
        for (let i = 0; i < 2; i++) { v += ((goal[k] - x) * stiff - v * damp) * dt / 2; x += v * dt / 2; }
        if (Math.abs(goal[k] - x) < .003 && Math.abs(v) < .02) { x = goal[k]; v = 0; } else moving = true;
        speed[k] = v;
        next[k] = x;
      }
      next.lift = Math.max(-.12, Math.min(3.3, next.lift));
      bird.set(next);
      frame = moving ? requestAnimationFrame(step) : 0;
    }
    function go() {
      if (calm.matches || document.hidden) { bird.set(goal); return; }
      if (!frame) { last = performance.now(); frame = requestAnimationFrame(step); }
    }
    return {
      // A lasting change: the bird stays like this.
      pose(p) { clearTimeout(back); base = { ...base, ...p }; goal = { ...base }; go(); },
      // A short reaction, then back to the pose.
      react(p, ms = 650) {
        clearTimeout(back);
        goal = { ...base, ...p };
        go();
        back = setTimeout(() => { goal = { ...base }; go(); }, ms);
      },
      look(x, y) { goal.lx = base.lx = x; goal.ly = base.ly = y; go(); },
      blink() {
        if (calm.matches || document.hidden) return;
        goal.blink = 1;
        go();
        setTimeout(() => { goal.blink = 0; go(); }, 110);
      },
    };
  }
  return { live, el, PERCH_Y, KIND };
})();
