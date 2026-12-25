/**
 * LIFEFORK Hand-Drawn SVG Range Charts
 * Draws individual dots when n < 10, and a 90% bootstrap interval bar when n >= 10.
 * Never relies on color alone; includes explicit numeric labels and counts.
 */

export function renderRangeChartSVG(group) {
  const width = 340;
  const height = 56;
  const padX = 24;
  const trackW = width - padX * 2;
  const scaleX = (val) => padX + ((val - 1) / 9) * trackW;

  const ticks = [1, 3, 5, 7, 10].map((t) => {
    const x = scaleX(t);
    return `
      <line x1="${x}" y1="14" x2="${x}" y2="30" stroke="#24304D" stroke-width="1" />
      <text x="${x}" y="46" fill="#9FB0CC" font-size="10" text-anchor="middle">${t}</text>
    `;
  }).join('');

  let dataLayer = '';
  if (group.individualValues.length === 0) {
    dataLayer = `<text x="${width / 2}" y="25" fill="#9FB0CC" font-size="11" text-anchor="middle">No outcomes reported yet</text>`;
  } else if (group.smallSample || group.ciLow === null) {
    // Individual dots when n < 10
    dataLayer = group.individualValues.map((v, i) => {
      const x = scaleX(v);
      const jitterY = 22 + ((i % 3) - 1) * 4;
      return `<circle cx="${x}" cy="${jitterY}" r="4.5" fill="#3DE0FF" stroke="#0B0F1A" stroke-width="1.5"><title>Satisfaction: ${v}/10</title></circle>`;
    }).join('');
  } else {
    // 90% bootstrap interval bar + mean marker
    const x1 = scaleX(group.ciLow);
    const x2 = scaleX(group.ciHigh);
    const xm = scaleX(group.meanSatisfaction);
    dataLayer = `
      <rect x="${x1}" y="17" width="${Math.max(4, x2 - x1)}" height="10" rx="5" fill="rgba(61, 224, 255, 0.35)" stroke="#3DE0FF" stroke-width="1.5" />
      <circle cx="${xm}" cy="22" r="5" fill="#3DE0FF" stroke="#0B0F1A" stroke-width="1.5" />
      <text x="${xm}" y="11" fill="#E6EDF7" font-size="10" font-weight="600" text-anchor="middle">${group.meanSatisfaction} (${group.ciLow}–${group.ciHigh})</text>
    `;
  }

  return `
    <div class="chart-wrap">
      <svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="Satisfaction range for ${escapeAttr(group.label)}">
        <line x1="${padX}" y1="22" x2="${width - padX}" y2="22" stroke="#24304D" stroke-width="2" />
        ${ticks}
        ${dataLayer}
      </svg>
    </div>
  `;
}

function escapeAttr(str) {
  return String(str || '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}
