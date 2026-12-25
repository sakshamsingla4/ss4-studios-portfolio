/**
 * LIFEFORK Phase 2 Family Tree SVG Renderer
 * Shows a card's parent, siblings/forks up to 3 levels deep using --secondary (#8B5CF6) fork links.
 */

export function renderFamilyTreeSVG(currentCard, allCards) {
  const byId = new Map(allCards.map((c) => [c.id, c]));
  const childrenMap = new Map();
  for (const c of allCards) {
    if (c.parentId) {
      if (!childrenMap.has(c.parentId)) childrenMap.set(c.parentId, []);
      childrenMap.get(c.parentId).push(c);
    }
  }

  // Walk up to root (max 2 levels up)
  let root = currentCard;
  let stepsUp = 0;
  while (root.parentId && byId.has(root.parentId) && stepsUp < 2) {
    root = byId.get(root.parentId);
    stepsUp++;
  }

  // Collect up to 3 levels from root
  const level0 = [root];
  const level1 = (childrenMap.get(root.id) || []).slice(0, 4);
  const level2 = [];
  for (const c1 of level1) {
    for (const c2 of (childrenMap.get(c1.id) || []).slice(0, 2)) {
      level2.push(c2);
    }
  }

  if (level1.length === 0 && !currentCard.parentId) {
    return `<p class="chip">Original card · No forks yet</p>`;
  }

  const width = 360;
  const rowH = 64;
  const levels = [level0, level1, level2].filter((arr) => arr.length > 0);
  const height = levels.length * rowH + 20;

  const positions = new Map();
  levels.forEach((nodes, rowIdx) => {
    const y = 28 + rowIdx * rowH;
    nodes.forEach((node, colIdx) => {
      const x = ((colIdx + 1) / (nodes.length + 1)) * width;
      positions.set(node.id, { x, y, node });
    });
  });

  // Draw fork links in --secondary (#8B5CF6)
  let linksSvg = '';
  for (const { x, y, node } of positions.values()) {
    if (node.parentId && positions.has(node.parentId)) {
      const p = positions.get(node.parentId);
      linksSvg += `<line x1="${p.x}" y1="${p.y + 12}" x2="${x}" y2="${y - 12}" stroke="#8B5CF6" stroke-width="2" stroke-dasharray="4 2" />`;
    }
  }

  // Draw nodes
  let nodesSvg = '';
  for (const { x, y, node } of positions.values()) {
    const isCurrent = node.id === currentCard.id;
    const fill = isCurrent ? '#3DE0FF' : '#182035';
    const textFill = isCurrent ? '#06101B' : '#E6EDF7';
    const stroke = isCurrent ? '#3DE0FF' : '#8B5CF6';
    nodesSvg += `
      <g class="tree-node" data-card-id="${node.id}" style="cursor:pointer;">
        <rect x="${x - 48}" y="${y - 13}" width="96" height="26" rx="6" fill="${fill}" stroke="${stroke}" stroke-width="1.5" />
        <text x="${x}" y="${y + 4}" fill="${textFill}" font-size="10" font-weight="600" text-anchor="middle">${node.id}</text>
      </g>
    `;
  }

  return `
    <div class="chart-wrap">
      <svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="Decision fork family tree">
        ${linksSvg}
        ${nodesSvg}
      </svg>
    </div>
  `;
}
