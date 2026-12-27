/* SS4 Studios — 3D hero scene. Created by SS4 Studios. Needs assets/vendor/three.min.js */
(() => {
  const stage = document.querySelector('#stage');
  const canvas = document.querySelector('#scene');
  if (!stage || !canvas || !window.THREE) return;

  const T = window.THREE;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isSmallScreen = window.innerWidth < 768;
  const lowCores = navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4;
  const lowMem = navigator.deviceMemory && navigator.deviceMemory <= 4;
  const isLowPower = Boolean(isSmallScreen || lowCores || lowMem);

  let renderer;
  try {
    renderer = new T.WebGLRenderer({
      canvas,
      antialias: !isLowPower,
      alpha: true,
      powerPreference: isLowPower ? 'default' : 'high-performance',
    });
  } catch (error) {
    return; // No WebGL: the static S4 fallback stays visible.
  }
  stage.classList.add('is-3d');
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isLowPower ? 1.25 : 2));

  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(42, 1, 0.1, 100);
  const world = new T.Group();
  scene.add(world);

  scene.add(new T.AmbientLight(0x8890c0, 0.95));
  const key = new T.PointLight(0x66e4e6, 46);
  key.position.set(4, 3, 5);
  const rim = new T.PointLight(0xff6fae, 38);
  rim.position.set(-5, -2, 2);
  scene.add(key, rim);

  /* ---- Procedural soft glow texture (no external assets) ---- */
  function makeGlowTexture(inner, mid, outer) {
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 128;
    const ctx = c.getContext('2d');
    const grad = ctx.createRadialGradient(64, 64, 2, 64, 64, 64);
    grad.addColorStop(0, inner);
    grad.addColorStop(0.35, mid);
    grad.addColorStop(1, outer);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 128, 128);
    return new T.CanvasTexture(c);
  }

  function makeGlowSprite(tex, scale, opacity) {
    const mat = new T.SpriteMaterial({
      map: tex,
      transparent: true,
      opacity,
      blending: T.AdditiveBlending,
      depthWrite: false,
    });
    const sprite = new T.Sprite(mat);
    sprite.scale.set(scale, scale, 1);
    return sprite;
  }

  const coreGlowTex = makeGlowTexture('rgba(102,228,230,0.85)', 'rgba(163,139,255,0.28)', 'rgba(7,8,23,0)');
  const dotGlowTex = makeGlowTexture('rgba(255,255,255,0.95)', 'rgba(159,180,255,0.35)', 'rgba(0,0,0,0)');

  const glow = (color, extra = {}) =>
    new T.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.52, metalness: 0.5, roughness: 0.28, ...extra });
  const wire = (color, opacity) =>
    new T.MeshBasicMaterial({ color, wireframe: true, transparent: true, opacity });

  /* ---- Core: "S4" as glowing 3D tubes ---- */
  const core = new T.Group();
  const P = (x, y) => new T.Vector3((x - 32) / 16, (30 - y) / 16, 0);
  const line = (a, b) => new T.LineCurve3(P(...a), P(...b));
  const curve = (a, b, c, d) => new T.CubicBezierCurve3(P(...a), P(...b), P(...c), P(...d));
  const tubeSegs = isLowPower ? 120 : 220;
  const radialSegs = isLowPower ? 10 : 16;

  function tube(segments, material) {
    const path = new T.CurvePath();
    segments.forEach((s) => path.add(s));
    core.add(new T.Mesh(new T.TubeGeometry(path, tubeSegs, 0.115, radialSegs), material));
    [path.getPoint(0), path.getPoint(1)].forEach((point) => {
      const cap = new T.Mesh(new T.SphereGeometry(0.115, radialSegs, radialSegs), material);
      cap.position.copy(point);
      core.add(cap);
    });
  }

  const white = glow(0xeef1fa, { emissiveIntensity: 0.4 });
  const cyan = glow(0x66e4e6, { emissiveIntensity: 0.78 });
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

  const coreHalo = makeGlowSprite(coreGlowTex, 4.4, 0.65);
  core.add(coreHalo);

  const shell = new T.Mesh(new T.IcosahedronGeometry(1.68, 1), wire(0xa38bff, 0.24));
  const innerRing = new T.Mesh(
    new T.TorusGeometry(1.92, 0.012, 6, isLowPower ? 72 : 120),
    new T.MeshBasicMaterial({ color: 0xa38bff, transparent: true, opacity: 0.28 })
  );
  innerRing.rotation.set(1.1, 0.4, 0);
  world.add(core, shell);
  if (!isLowPower) world.add(innerRing);

  /* ---- Four worlds, one per studio discipline ---- */
  function softwareWorld() {
    const g = new T.Group();
    g.add(new T.Mesh(new T.BoxGeometry(0.45, 0.45, 0.45), glow(0x66e4e6, { emissiveIntensity: 0.65 })));
    g.add(new T.Mesh(new T.BoxGeometry(0.76, 0.76, 0.76), wire(0x66e4e6, 0.6)));
    return g;
  }
  function storyWorld() {
    const g = new T.Group();
    g.add(new T.Mesh(new T.OctahedronGeometry(0.39), glow(0xa38bff, { flatShading: true, emissiveIntensity: 0.6 })));
    const ring = new T.Mesh(new T.TorusGeometry(0.58, 0.026, 8, isLowPower ? 36 : 64), glow(0xc3b6ff));
    ring.rotation.x = 1.2;
    g.add(ring);
    return g;
  }
  function hardwareWorld() {
    const g = new T.Group();
    g.add(new T.Mesh(new T.BoxGeometry(0.64, 0.14, 0.64), glow(0x1e5c46, { emissiveIntensity: 0.65 })));
    const die = new T.Mesh(new T.BoxGeometry(0.31, 0.1, 0.31), glow(0xccf58a));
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
      const bar = new T.Mesh(new T.BoxGeometry(0.075, 0.32, 0.075), glow(0xff6fae, { emissiveIntensity: 0.6 }));
      const angle = (i / 16) * Math.PI * 2;
      bar.position.set(Math.cos(angle) * 0.4, 0, Math.sin(angle) * 0.4);
      bars.push(bar);
      g.add(bar);
    }
    return g;
  }

  const builders = {
    'software-ai': softwareWorld,
    'web-novels': storyWorld,
    'arduino-iot': hardwareWorld,
    'music-3d': soundWorld,
  };
  const orbit = new T.Group();
  orbit.rotation.set(0.32, 0, -0.12);
  world.add(orbit);
  const RADIUS = 2.85;
  const ringMesh = new T.Mesh(
    new T.TorusGeometry(RADIUS, 0.01, 6, isLowPower ? 90 : 160),
    new T.MeshBasicMaterial({ color: 0x66e4e6, transparent: true, opacity: 0.4 })
  );
  ringMesh.rotation.x = Math.PI / 2;
  orbit.add(ringMesh);

  const worldHitTargets = [];
  const worlds = Array.from(stage.querySelectorAll('[data-world]')).map((label, index) => {
    const mesh = builders[label.dataset.world]();
    if (!isLowPower) {
      mesh.add(makeGlowSprite(dotGlowTex, 1.35, 0.25));
    }
    // Invisible hit sphere so clicking directly on a 3D world is forgiving.
    const hit = new T.Mesh(
      new T.SphereGeometry(0.62, 10, 10),
      new T.MeshBasicMaterial({ visible: false })
    );
    hit.userData.label = label;
    mesh.add(hit);
    worldHitTargets.push(hit);

    orbit.add(mesh);
    const item = { label, mesh, offset: (index / 4) * Math.PI * 2, hover: false, currentScale: 1 };
    for (const [on, off] of [['pointerenter', 'pointerleave'], ['focus', 'blur']]) {
      label.addEventListener(on, () => { item.hover = true; requestFrame(); });
      label.addEventListener(off, () => { item.hover = false; requestFrame(); });
    }
    return item;
  });

  /* ---- Dust particles (scaled down on low-end PCs and phones) ---- */
  const particleCount = isLowPower ? 120 : 420;
  const dust = new Float32Array(particleCount * 3);
  for (let i = 0; i < dust.length; i += 3) {
    const v = new T.Vector3().randomDirection().multiplyScalar(2.0 + Math.random() * 2.6);
    dust.set([v.x, v.y, v.z], i);
  }
  const dustGeometry = new T.BufferGeometry();
  dustGeometry.setAttribute('position', new T.BufferAttribute(dust, 3));
  const particles = new T.Points(
    dustGeometry,
    new T.PointsMaterial({
      color: 0x9fb4ff,
      map: dotGlowTex,
      size: isLowPower ? 0.08 : 0.095,
      transparent: true,
      opacity: 0.78,
      blending: T.AdditiveBlending,
      depthWrite: false,
    })
  );
  world.add(particles);

  /* ---- Drag to rotate, click world to filter, pointer parallax ---- */
  const raycaster = new T.Raycaster();
  const pointerNDC = new T.Vector2();
  let dragging = false;
  let movedDist = 0;
  let downX = 0;
  let downY = 0;
  let lastX = 0;
  let lastY = 0;
  let spin = 0;
  let tilt = 0;
  let pointerX = 0;
  let pointerY = 0;

  function updateNDC(e) {
    const rect = canvas.getBoundingClientRect();
    pointerNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointerNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  }

  canvas.addEventListener('pointerdown', (e) => {
    dragging = true;
    movedDist = 0;
    downX = lastX = e.clientX;
    downY = lastY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });

  canvas.addEventListener('pointermove', (e) => {
    if (dragging) {
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      movedDist += Math.hypot(dx, dy);
      spin += dx * 0.008;
      tilt = Math.max(-0.7, Math.min(0.7, tilt + dy * 0.005));
      lastX = e.clientX;
      lastY = e.clientY;
      requestFrame();
      return;
    }
    if (!isLowPower) {
      updateNDC(e);
      raycaster.setFromCamera(pointerNDC, camera);
      const hits = raycaster.intersectObjects(worldHitTargets, false);
      canvas.style.cursor = hits.length > 0 ? 'pointer' : 'grab';
    }
  });

  canvas.addEventListener('pointerup', (e) => {
    if (dragging && movedDist < 6) {
      updateNDC(e);
      raycaster.setFromCamera(pointerNDC, camera);
      const hits = raycaster.intersectObjects(worldHitTargets, false);
      if (hits.length > 0 && hits[0].object.userData.label) {
        hits[0].object.userData.label.click();
      }
    }
    dragging = false;
  });
  canvas.addEventListener('pointercancel', () => { dragging = false; });

  if (!reduceMotion) {
    window.addEventListener('pointermove', (e) => {
      pointerX = e.clientX / window.innerWidth - 0.5;
      pointerY = e.clientY / window.innerHeight - 0.5;
    }, { passive: true });
  }

  /* ---- Smooth scroll-based camera movement ---- */
  let scrollTarget = 0;
  let scrollCurrent = 0;
  function onScroll() {
    if (reduceMotion) return;
    scrollTarget = Math.min(Math.max(window.scrollY / Math.max(1, window.innerHeight), 0), 1.5);
    if (visible) requestFrame();
  }
  window.addEventListener('scroll', onScroll, { passive: true });

  /* ---- Intro & render loop (stops when hero is off screen) ---- */
  let width = 0;
  let height = 0;
  let baseCamZ = 6;
  let visible = true;
  let frame = 0;
  let time = 0;
  let intro = reduceMotion ? 1 : 0;
  let previous = performance.now();
  const projected = new T.Vector3();

  function resize() {
    width = stage.clientWidth;
    height = stage.clientHeight;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    const half = Math.tan(T.MathUtils.degToRad(camera.fov / 2));
    baseCamZ = 3.35 / (half * Math.min(camera.aspect, 1));
    camera.updateProjectionMatrix();
    requestFrame();
  }

  function draw(now) {
    frame = 0;
    const delta = Math.min((now - previous) / 1000, 0.05);
    previous = now;
    const paused = reduceMotion || dragging || worlds.some((w) => w.hover);
    if (!paused) time += delta;

    if (intro < 1) {
      intro = Math.min(1, intro + delta / 1.1);
    }
    const ease = 1 - Math.pow(1 - intro, 3);
    const introScale = 0.72 + 0.28 * ease;
    const introSpin = (1 - ease) * -0.85;
    const introZ = (1 - ease) * 1.4;

    if (!reduceMotion) {
      scrollCurrent += (scrollTarget - scrollCurrent) * Math.min(1, delta * 7);
    }

    camera.position.set(
      scrollCurrent * 0.42,
      -scrollCurrent * 0.62,
      baseCamZ + introZ + scrollCurrent * 0.55
    );
    camera.lookAt(0, -scrollCurrent * 0.18, 0);

    world.scale.setScalar(introScale);
    world.rotation.y = spin + introSpin + pointerX * 0.35 + scrollCurrent * 0.25;
    world.rotation.x = tilt + pointerY * 0.2;

    core.rotation.y = Math.sin(time * 0.6) * 0.55;
    core.position.y = Math.sin(time * 1.2) * 0.07;
    coreHalo.material.opacity = 0.55 + Math.sin(time * 1.8) * 0.1;
    shell.rotation.set(time * 0.08, time * 0.12, 0);
    if (!isLowPower) innerRing.rotation.z = -time * 0.15;
    particles.rotation.y = -time * 0.03;
    bars.forEach((bar, i) => { bar.scale.y = 0.6 + Math.abs(Math.sin(time * 3 + i * 0.8)) * 1.1; });

    for (const item of worlds) {
      const angle = item.offset + time * 0.22 + 0.45;
      item.mesh.position.set(Math.cos(angle) * RADIUS, 0, Math.sin(angle) * RADIUS);
      item.mesh.rotation.y = time * 0.7;
      const targetScale = item.hover ? 1.35 : 1;
      item.currentScale += (targetScale - item.currentScale) * Math.min(1, delta * 12 || 1);
      item.mesh.scale.setScalar(item.currentScale);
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

  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    stage.classList.remove('is-3d');
  });
  new ResizeObserver(resize).observe(stage);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) requestFrame();
  }).observe(stage);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && visible) {
      previous = performance.now();
      requestFrame();
    }
  });
  resize();
})();
