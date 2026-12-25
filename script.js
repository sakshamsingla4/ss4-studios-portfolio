const filterButtons = Array.from(document.querySelectorAll('[data-filter]'));
const projectCards = Array.from(document.querySelectorAll('.project-card'));
const emptyState = document.querySelector('#empty-state');
const filterStatus = document.querySelector('#filter-status');

function filterProjects(category) {
  let visibleCount = 0;

  for (const card of projectCards) {
    const matches = category === 'all' || card.dataset.category === category;
    card.hidden = !matches;
    if (matches) visibleCount += 1;
  }

  emptyState.hidden = visibleCount > 0;
  filterStatus.textContent = `${visibleCount} ${visibleCount === 1 ? 'project' : 'projects'} shown`;
}

for (const button of filterButtons) {
  button.addEventListener('click', () => {
    for (const item of filterButtons) {
      const active = item === button;
      item.classList.toggle('is-active', active);
      item.setAttribute('aria-pressed', String(active));
    }

    filterProjects(button.dataset.filter);
  });
}

filterProjects('all');
