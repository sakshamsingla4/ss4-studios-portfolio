/* SS4 Studios — filters, 3D card tilt, scroll reveal, starfield. Created by SS4 Studios. */
const filterButtons = Array.from(document.querySelectorAll('[data-filter]'));
const projectCards = Array.from(document.querySelectorAll('.project-card'));
const emptyState = document.querySelector('#empty-state');
const filterStatus = document.querySelector('#filter-status');
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function filterProjects(category) {
  let visibleCount = 0;

  for (const card of projectCards) {
    const matches = category === 'all' || card.dataset.category === category;
    card.hidden = !matches;
    card.classList.remove('pop');
    if (matches) {
      card.style.setProperty('--order', visibleCount);
      visibleCount += 1;
    }
  }

  for (const button of filterButtons) {
    const active = button.dataset.filter === category;
    button.classList.toggle('is-active', active);
    button.setAttribute('aria-pressed', String(active));
  }

  emptyState.hidden = visibleCount > 0;
  filterStatus.textContent = `${visibleCount} ${visibleCount === 1 ? 'project' : 'projects'} shown`;
}

function replayCards() {
  void document.body.offsetWidth; // restart the CSS animation
  for (const card of projectCards) {
    if (!card.hidden) card.classList.add('pop', 'seen');
  }
}

for (const button of filterButtons) {
  button.addEventListener('click', () => {
    filterProjects(button.dataset.filter);
    replayCards();
  });
}

// Clicking a 3D world shows that discipline's projects.
for (const world of document.querySelectorAll('[data-world]')) {
  world.addEventListener('click', () => {
    filterProjects(world.dataset.world);
    replayCards();
    document.querySelector('#projects').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' });
  });
}

filterProjects('all');

/* ---- Scroll reveal ---- */
if ('IntersectionObserver' in window && !reduceMotion) {
  document.documentElement.classList.add('reveal-on');
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        entry.target.classList.add('seen');
        observer.unobserve(entry.target);
      }
    }
  }, { threshold: 0.08 });
  document.querySelectorAll('.reveal, .project-card').forEach((el) => observer.observe(el));
}

/* ---- 3D tilt (mouse only) ---- */
if (window.matchMedia('(hover: hover) and (pointer: fine)').matches && !reduceMotion) {
  for (const el of document.querySelectorAll('[data-tilt], .project-card')) {
    el.addEventListener('pointermove', (event) => {
      const box = el.getBoundingClientRect();
      const x = (event.clientX - box.left) / box.width;
      const y = (event.clientY - box.top) / box.height;
      el.style.setProperty('--rx', `${(0.5 - y) * 9}deg`);
      el.style.setProperty('--ry', `${(x - 0.5) * 11}deg`);
      el.style.setProperty('--mx', `${x * 100}%`);
      el.style.setProperty('--my', `${y * 100}%`);
    });
    el.addEventListener('pointerleave', () => {
      el.style.setProperty('--rx', '0deg');
      el.style.setProperty('--ry', '0deg');
    });
  }
}

/* ---- Flying starfield behind the page ---- */
const sky = document.querySelector('#stars');
const pen = sky && sky.getContext('2d');
if (pen) {
  const isLowPower = window.innerWidth < 768 || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4);
  const starCount = isLowPower ? 70 : 160;
  const stars = Array.from({ length: starCount }, () => ({ x: Math.random() - 0.5, y: Math.random() - 0.5, z: Math.random() }));
  let w = 0;
  let h = 0;
  const paint = () => {
    if (document.hidden) return;
    pen.clearRect(0, 0, w, h);
    for (const star of stars) {
      if (!reduceMotion) star.z -= 0.0006;
      if (star.z <= 0.05) star.z = 1;
      const x = w / 2 + (star.x / star.z) * w * 0.5;
      const y = h / 2 + (star.y / star.z) * h * 0.5;
      pen.globalAlpha = (1 - star.z) * 0.8;
      pen.fillStyle = '#cfd8ff';
      pen.beginPath();
      pen.arc(x, y, (1 - star.z) * 1.6, 0, Math.PI * 2);
      pen.fill();
    }
    if (!reduceMotion) requestAnimationFrame(paint);
  };
  const size = () => {
    w = sky.width = window.innerWidth;
    h = sky.height = window.innerHeight;
    if (reduceMotion) paint();
  };
  window.addEventListener('resize', size);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && !reduceMotion) paint();
  });
  size();
  if (!reduceMotion) paint();
}
