/**
 * LIFEFORK Outcome Reminders (Phase 4)
 * Generates downloadable .ics calendar files for 1m, 1y, and 5y checkpoints
 * and triggers optional browser notifications for due check-ins.
 */
import { addMonthsYM } from './schema.js';

export function buildCheckpointsForCard(card) {
  const base = card.decidedAt || new Date().toISOString().slice(0, 7);
  const map = [
    { checkpoint: '1m', months: 1, label: '1-Month Check-in' },
    { checkpoint: '1y', months: 12, label: '1-Year Check-in' },
    { checkpoint: '5y', months: 60, label: '5-Year Check-in' }
  ];
  const recorded = new Set((card.outcomes || []).map((o) => o.checkpoint));
  return map.map((item) => ({
    ...item,
    dueAt: addMonthsYM(base, item.months),
    done: recorded.has(item.checkpoint)
  }));
}

export function generateICSForCard(card) {
  const checkpoints = buildCheckpointsForCard(card);
  const events = checkpoints.map((cp) => {
    const dt = cp.dueAt.replace('-', '') + '01T090000Z';
    return [
      'BEGIN:VEVENT',
      `UID:${card.id}-${cp.checkpoint}@lifefork`,
      `DTSTAMP:${dt}`,
      `DTSTART:${dt}`,
      `SUMMARY:LIFEFORK ${cp.label} (${card.id})`,
      `DESCRIPTION:Record your honest outcome for "${card.situation.goal}" in LIFEFORK.`,
      'END:VEVENT'
    ].join('\r\n');
  }).join('\r\n');

  return [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//SS4 Studios//LIFEFORK//EN',
    events,
    'END:VCALENDAR'
  ].join('\r\n');
}

export async function requestNotificationPermission() {
  if (typeof Notification === 'undefined') return 'unsupported';
  if (Notification.permission === 'granted') return 'granted';
  return await Notification.requestPermission();
}

export function notifyDueCards(dueCount) {
  if (typeof Notification === 'undefined' || Notification.permission !== 'granted' || dueCount <= 0) return;
  new Notification('LIFEFORK Outcome Check-in', {
    body: `You have ${dueCount} decision checkpoint(s) ready for an outcome update.`
  });
}
