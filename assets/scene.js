/* SS4 Studios — 3D hero scene. Created by SS4 Studios. Needs assets/vendor/three.min.js */
(() => {
  const stage = document.querySelector('#stage');
  const canvas = document.querySelector('#scene');
  if (!stage || !canvas || !window.THREE) return;

  const T = window.THREE;
  let renderer;
  try {
    renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
  } catch (error) {
    return; // No WebGL: the flat S4 card stays visible.
  }
  stage.classList.add('is-3d');
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(42, 1, 0.1, 100);
  const world = new T.Group();
  scene.add(world);

  scene.add(new T.AmbientLight(0x8890c0, 0.9));
  const key = new T.PointLight(0x66e4e6, 40);
  key.position.set(4, 3, 5);
  const rim = new T.PointLight(0xff6fae, 35);
  rim.position.set(-5, -2, 2);
  scene.add(key, rim);

  const glow = (color, extra = {}) =>
    new T.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.45, metalness: 0.5, roughness: 0.3, ...extra });
  const wire = (color, opacity) =>
    new T.MeshBasicMaterial({ color, wireframe: true, transparent: true, opacity });

  /* ---- Core: "S4" as glowing 3D tubes ---- */
  const core = new T.Group();
  const P = (x, y) => new T.Vector3((x - 32) / 17, (30 - y) / 17, 0);
  const line = (a, b) => new T.LineCurve3(P(...a), P(...b));
  const curve = (a, b, c, d) => new T.CubicBezierCurve3(P(...a), P(...b), P(...c), P(...d));

  function tube(segments, material) {
    const path = new T.CurvePath();
    segments.forEach((s) => path.add(s));
    core.add(new T.Mesh(new T.TubeGeometry(path, 220, 0.11, 16), material));
    [path.getPoint(0), path.getPoint(1)].forEach((point) => {
      const cap = new T.Mesh(new T.SphereGeometry(0.11, 16, 16), material);
      cap.position.copy(point);
      core.add(cap);
    });
  }

  const white = glow(0xeef1fa, { emissiveIntensity: 0.25 });
  const cyan = glow(0x66e4e6);
  // "S" (same curves as your logo), then a "4" beside it.
  tube([
    line([27, 17], [16, 17]),
    curve([16, 17], [11, 17], [7, 20], [7, 24]),
    curve([7, 24], [7, 28], [11, 30], [16, 30]),
    line([16, 30], [21, 30]),
    curve([21, 30], [26, 30], [29, 33], [29, 37]),
    curve([29, 37], [29, 41], [26, 43], [21, 43]),
    line([21, 43], [8, 43]),
  ], white);
  tube([line([50, 17], [36, 35]), line([36, 35], [59, 35])], cyan);
  tube([line([50, 17], [50, 43])], cyan);

  const shell = new T.Mesh(new T.IcosahedronGeometry(1.55, 1), wire(0xa38bff, 0.2));
  world.add(core, shell);

  /* ---- Four worlds, one per studio discipline ---- */
  function softwareWorld() {
    const g = new T.Group();
    g.add(new T.Mesh(new T.BoxGeometry(0.42, 0.42, 0.42), glow(0x66e4e6)));
    g.add(new T.Mesh(new T.BoxGeometry(0.72, 0.72, 0.72), wire(0x66e4e6, 0.55)));
    return g;
  }
  function storyWorld() {
    const g = new T.Group();
    g.add(new T.Mesh(new T.OctahedronGeometry(0.36), glow(0xa38bff, { flatShading: true })));
    const ring = new T.Mesh(new T.TorusGeometry(0.55, 0.025, 8, 64), glow(0xc3b6ff));
    ring.rotation.x = 1.2;
    g.add(ring);
    return g;
  }
  function hardwareWorld() {
    const g = new T.Group();
    g.add(new T.Mesh(new T.BoxGeometry(0.62, 0.14, 0.62), glow(0x1e5c46, { emissiveIntensity: 0.6 })));
    const die = new T.Mesh(new T.BoxGeometry(0.3, 0.1, 0.3), glow(0xccf58a));
    die.position.y = 0.11;
    g.add(die);
    for (let i = -2; i <= 2; i += 1) {
      for (const side of [-1, 1]) {
        const a = new T.Mesh(new T.BoxGeometry(0.16, 0.04, 0.05), glow(0xccf58a));
        a.position.set(side * 0.39, 0, i * 0.12);
        const b = a.clone();
        b.rotation.y = Math.PI / 2;
        b.position.set(i * 0.12, 0, side * 0.39);
        g.add(a, b);
      }
    }
    g.rotation.x = 0.7;
    return g;
  }
  const bars = [];
  function soundWorld() {
    const g = new T.Group();
    for (let i = 0; i < 16; i += 1) {
      const bar = new T.Mesh(new T.BoxGeometry(0.07, 0.3, 0.07), glow(0xff6fae));
      const angle = (i / 16) * Math.PI * 2;
      bar.position.set(Math.cos(angle) * 0.38, 0, Math.sin(angle) * 0.38);
      bars.push(bar);
      g.add(bar);
    }
    return g;
  }

  const builders = { 'software-ai': softwareWorld, 'web-novels': storyWorld, 'arduino-iot': hardwareWorld, 'music-3d': soundWorld };
  const orbit = new T.Group();
  orbit.rotation.set(0.32, 0, -0.12);
  world.add(orbit);
  const RADIUS = 2.75;
  const ringMesh = new T.Mesh(new T.TorusGeometry(RADIUS, 0.008, 6, 160), new T.MeshBasicMaterial({ color: 0x66e4e6, transparent: true, opacity: 0.35 }));
  ringMesh.rotation.x = Math.PI / 2;
  orbit.add(ringMesh);

  const worlds = Array.from(stage.querySelectorAll('[data-world]')).map((label, index) => {
    const mesh = builders[label.dataset.world]();
    orbit.add(mesh);
    const item = { label, mesh, offset: (index / 4) * Math.PI * 2, hover: false };
    for (const [on, off] of [['pointerenter', 'pointerleave'], ['focus', 'blur']]) {
      label.addEventListener(on, () => { item.hover = true; requestFrame(); });
      label.addEventListener(off, () => { item.hover = false; requestFrame(); });
    }
    return item;
  });

  /* ---- Dust particles ---- */
  const dust = new Float32Array(900);
  for (let i = 0; i < dust.length; i += 3) {
    const v = new T.Vector3().randomDirection().multiplyScalar(2 + Math.random() * 2.2);
    dust.set([v.x, v.y, v.z], i);
  }
  const dustGeometry = new T.BufferGeometry();
  dustGeometry.setAttribute('position', new T.BufferAttribute(dust, 3));
  const particles = new T.Points(dustGeometry, new T.PointsMaterial({ color: 0x9fb4ff, size: 0.025, transparent: true, opacity: 0.7 }));
  world.add(particles);

  /* ---- Drag to rotate, pointer parallax ---- */
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let spin = 0;
  let tilt = 0;
  let pointerX = 0;
  let pointerY = 0;
  canvas.addEventListener('pointerdown', (e) => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    spin += (e.clientX - lastX) * 0.008;
    tilt = Math.max(-0.7, Math.min(0.7, tilt + (e.clientY - lastY) * 0.005));
    lastX = e.clientX;
    lastY = e.clientY;
    requestFrame();
  });
  for (const type of ['pointerup', 'pointercancel']) canvas.addEventListener(type, () => { dragging = false; });
  if (!reduceMotion) {
    window.addEventListener('pointermove', (e) => {
      pointerX = e.clientX / window.innerWidth - 0.5;
      pointerY = e.clientY / window.innerHeight - 0.5;
    }, { passive: true });
  }

  /* ---- Render loop (stops when the hero is off screen) ---- */
  let width = 0;
  let height = 0;
  let visible = true;
  let frame = 0;
  let time = 0;
  let previous = performance.now();
  const projected = new T.Vector3();

  function resize() {
    width = stage.clientWidth;
    height = stage.clientHeight;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    // Pull back far enough that the whole orbit fits at any aspect ratio.
    const half = Math.tan(T.MathUtils.degToRad(camera.fov / 2));
    camera.position.set(0, 0, 3.7 / (half * Math.min(camera.aspect, 1)));
    camera.updateProjectionMatrix();
    requestFrame();
  }

  function draw(now) {
    frame = 0;
    const delta = Math.min((now - previous) / 1000, 0.05);
    previous = now;
    const paused = reduceMotion || dragging || worlds.some((w) => w.hover);
    if (!paused) time += delta;

    world.rotation.y = spin + pointerX * 0.35;
    world.rotation.x = tilt + pointerY * 0.2;
    core.rotation.y = Math.sin(time * 0.6) * 0.55;
    core.position.y = Math.sin(time * 1.2) * 0.07;
    shell.rotation.set(time * 0.08, time * 0.12, 0);
    particles.rotation.y = -time * 0.03;
    bars.forEach((bar, i) => { bar.scale.y = 0.6 + Math.abs(Math.sin(time * 3 + i * 0.8)) * 1.1; });

    for (const item of worlds) {
      const angle = item.offset + time * 0.22 + 0.45;
      item.mesh.position.set(Math.cos(angle) * RADIUS, 0, Math.sin(angle) * RADIUS);
      item.mesh.rotation.y = time * 0.7;
      item.mesh.scale.setScalar(item.hover ? 1.35 : 1);
    }

    renderer.render(scene, camera);

    for (const item of worlds) {
      item.mesh.getWorldPosition(projected).project(camera);
      const x = Math.max(46, Math.min(width - 46, (projected.x * 0.5 + 0.5) * width));
      const y = Math.max(16, Math.min(height - 16, (-projected.y * 0.5 + 0.5) * height + 38));
      item.label.style.transform = `translate(-50%, -50%) translate(${x}px, ${y}px)`;
    }

    if (visible && !reduceMotion && !document.hidden) requestFrame();
  }

  function requestFrame() {
    if (!frame) frame = requestAnimationFrame(draw);
  }

  canvas.addEventListener('webglcontextlost', () => stage.classList.remove('is-3d'));
  new ResizeObserver(resize).observe(stage);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; if (visible) requestFrame(); }).observe(stage);
  document.addEventListener('visibilitychange', requestFrame);
  resize();
})();
