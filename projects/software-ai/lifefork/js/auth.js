/**
 * LIFEFORK Mandatory Google Sign-In & Auth Adapter
 * Preserves PR-1 & PR-5: Google profile info (name, email, avatar) is NEVER stored
 * in public Decision Cards. Only an opaque SHA-256 owner hash is persisted.
 */
import { CONFIG } from './config.js';

const AUTH_SESSION_KEY = 'lifefork_auth_session_v1';

export function getAuthSession() {
  try {
    return JSON.parse(localStorage.getItem(AUTH_SESSION_KEY) || 'null');
  } catch {
    return null;
  }
}

export function isSignedIn() {
  return Boolean(getAuthSession()?.opaqueOwnerHash);
}

export function isAdmin() {
  const session = getAuthSession();
  const allowed = (CONFIG.admin?.adminEmails || []).map((e) => String(e).trim().toLowerCase()).filter(Boolean);
  if (!session || allowed.length === 0) return false;
  return Boolean(session.email && allowed.includes(session.email.toLowerCase()));
}

/**
 * Decode JWT payload without verifying signature (client-side sub extraction).
 * For production backend verification, send the raw credential token to CONFIG.registry.backendUrl.
 */
function parseJwtPayload(token) {
  const base64Url = token.split('.')[1];
  const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
  const json = decodeURIComponent(
    atob(base64).split('').map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2)).join('')
  );
  return JSON.parse(json);
}

/**
 * Render the official Google Identity Services button into `containerEl`
 * when CONFIG.auth.googleClientId is configured.
 */
export function renderGoogleSignInButton(containerEl, onSuccess) {
  const clientId = CONFIG.auth.googleClientId;
  if (!clientId || !containerEl) return false;

  const tryInit = () => {
    if (!window.google?.accounts?.id) return false;
    window.google.accounts.id.initialize({
      client_id: clientId,
      callback: async (response) => {
        const payload = parseJwtPayload(response.credential);
        // Hash Google's stable `sub` ID; never store name, email, or picture in cards
        const opaqueOwnerHash = await hashString(`google_${payload.sub}`);
        const session = {
          provider: 'google',
          opaqueOwnerHash,
          email: (payload.email || '').toLowerCase(),
          signedInAt: new Date().toISOString().slice(0, 7)
        };
        localStorage.setItem(AUTH_SESSION_KEY, JSON.stringify(session));
        onSuccess(session);
      }
    });
    window.google.accounts.id.renderButton(containerEl, {
      theme: 'filled_black',
      size: 'large',
      width: 280,
      text: 'continue_with'
    });
    return true;
  };

  if (!tryInit()) {
    const timer = setInterval(() => {
      if (tryInit()) clearInterval(timer);
    }, 250);
    setTimeout(() => clearInterval(timer), 8000);
  }
  return true;
}

/**
 * Local development fallback sign-in (only available when googleClientId is not yet set).
 */
export async function signInLocalDev() {
  const opaqueOwnerHash = await hashString(`dev_${Date.now()}`);
  const session = {
    provider: 'local-dev',
    opaqueOwnerHash,
    signedInAt: new Date().toISOString().slice(0, 7)
  };
  localStorage.setItem(AUTH_SESSION_KEY, JSON.stringify(session));
  return session;
}

export function signOut() {
  localStorage.removeItem(AUTH_SESSION_KEY);
  if (window.google?.accounts?.id) {
    window.google.accounts.id.disableAutoSelect();
  }
}

async function hashString(input) {
  if (typeof crypto !== 'undefined' && crypto.subtle) {
    const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(input));
    return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 24);
  }
  return `h_${Math.random().toString(36).slice(2, 14)}`;
}
