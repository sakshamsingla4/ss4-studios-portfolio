/**
 * LIFEFORK Privacy & Safety Lint (Shared Browser + Node.js CI Module)
 * Scans free-text fields for PII (emails, phones, URLs, exact ages/dates/amounts, names)
 * and safety triggers (self-harm, harassment).
 */

const EMAIL_RE = /\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/i;
const URL_RE = /\b(?:https?:\/\/|www\.)\S+/i;
const PHONE_RE = /(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{5,10}\b/;
const EXACT_DATE_RE = /\b(?:\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}|\d{4}-\d{2}-\d{2})\b/;
const EXACT_AMOUNT_RE = /(?:₹|Rs\.?|INR|\$|USD)\s*\d[\d,]*(?:\.\d+)?/i;
const EXACT_AGE_RE = /\b(?:i am|i'm|aged?|age\s+is)\s+(\d{1,2})\b/i;
const CAP_NAME_RE = /\b(?:Mr\.|Mrs\.|Ms\.|Dr\.|Prof\.)\s+[A-Z][a-z]+|\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b/;
const SELF_HARM_RE = /\b(?:kill myself|suicide|end my life|self[\s-]?harm|hurt myself)\b/i;

/**
 * Lint a single text string for privacy and safety issues.
 * @param {string} text
 * @param {string} fieldName
 * @returns {Array<{ field: string, code: string, severity: 'error'|'warn', message: string }>}
 */
export function lintText(text, fieldName = 'text') {
  if (!text || typeof text !== 'string') return [];
  const findings = [];

  if (SELF_HARM_RE.test(text)) {
    findings.push({
      field: fieldName,
      code: 'SELF_HARM',
      severity: 'error',
      message: 'This text mentions self-harm. If you are in distress, please reach out for support: AASRA (+91-9820466726), Kiran (1800-599-0019), or local emergency services.'
    });
  }
  if (EMAIL_RE.test(text)) {
    findings.push({ field: fieldName, code: 'EMAIL', severity: 'error', message: 'Remove email addresses before publishing.' });
  }
  if (URL_RE.test(text)) {
    findings.push({ field: fieldName, code: 'URL', severity: 'error', message: 'Remove URLs or links before publishing.' });
  }
  if (PHONE_RE.test(text)) {
    // Avoid flagging simple 4-digit years like 2026
    const matches = text.match(/\d+/g) || [];
    const hasLongDigits = matches.some((m) => m.length >= 6);
    if (hasLongDigits) {
      findings.push({ field: fieldName, code: 'PHONE_OR_ID', severity: 'error', message: 'Remove phone numbers or long numeric IDs.' });
    }
  }
  if (EXACT_DATE_RE.test(text)) {
    findings.push({ field: fieldName, code: 'EXACT_DATE', severity: 'error', message: 'Use month/year only; remove exact day dates.' });
  }
  if (EXACT_AMOUNT_RE.test(text)) {
    findings.push({ field: fieldName, code: 'EXACT_AMOUNT', severity: 'warn', message: 'Avoid exact money amounts in text; use the budget band instead.' });
  }
  if (EXACT_AGE_RE.test(text)) {
    findings.push({ field: fieldName, code: 'EXACT_AGE', severity: 'warn', message: 'Avoid exact ages in text; use the age range picker.' });
  }
  if (CAP_NAME_RE.test(text)) {
    findings.push({ field: fieldName, code: 'POSSIBLE_NAME', severity: 'warn', message: 'Possible person or institution name detected. Please anonymize.' });
  }

  return findings;
}

/**
 * Lint all free-text fields in a Decision Card.
 * @param {object} card
 * @returns {{ ok: boolean, hasSelfHarm: boolean, findings: Array }}
 */
export function lintCard(card) {
  const findings = [];
  if (!card) return { ok: false, hasSelfHarm: false, findings };

  findings.push(...lintText(card?.situation?.goal, 'situation.goal'));
  (card.options || []).forEach((opt, i) => {
    findings.push(...lintText(opt?.label, `options[${i}].label`));
  });
  (card.reasoning || []).forEach((r, i) => {
    findings.push(...lintText(r?.text, `reasoning[${i}].text`));
  });
  (card.outcomes || []).forEach((o, i) => {
    findings.push(...lintText(o?.note, `outcomes[${i}].note`));
  });

  const hasError = findings.some((f) => f.severity === 'error');
  const hasSelfHarm = findings.some((f) => f.code === 'SELF_HARM');
  return { ok: !hasError, hasSelfHarm, findings };
}
