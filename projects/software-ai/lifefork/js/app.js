/**
 * LIFEFORK Application Bootstrap, Mandatory Auth Gate & Client-Side Router
 */
import { CONFIG } from './config.js';
import { initStorage, listCards, saveCard } from './storage.js';
import { fetchPublicIndex, flushOutbox } from './registry.js';
import { loadLanguage } from './i18n.js';
import { getAuthSession, isAdmin, isSignedIn, renderGoogleSignInButton, signInLocalDev, signOut } from './auth.js';
import { renderExplore } from './views/explore.js';
import { renderCreate } from './views/create.js';
import { renderCardView } from './views/card.js';
import { renderForkView } from './views/fork.js';
import { renderOutcomesView } from './views/outcomes.js';
import { renderMyCardsView } from './views/my-cards.js';
import { renderMethodView } from './views/method.js';
import { renderModerationView } from './views/moderation.js';
import { renderBiasReportView } from './views/bias-report.js';
import { renderProfileView } from './views/profile.js';

let allCards = [];
let currentRoute = 'explore';
let routeParams = {};

async function loadAllCards() {
  const local = await listCards();
  if (local.length === 0) {
    try {
      const res = await fetch('./data/seed-cards.json');
      if (res.ok) {
        const seeds = await res.json();
        for (const s of seeds) await saveCard(s);
      }
    } catch { /* offline or test env */ }
  }
  const refreshedLocal = await listCards();
  const publicIndex = await fetchPublicIndex();
  const byId = new Map();
  for (const c of publicIndex) byId.set(c.id, c);
  for (const c of refreshedLocal) byId.set(c.id, c);
  allCards = Array.from(byId.values());
  return allCards;
}

function navigate(route, params = {}) {
  currentRoute = route;
  routeParams = params;
  document.querySelectorAll('.bottom-nav .nav-item').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.route === route);
  });
  renderCurrentRoute();
  window.scrollTo({ top: 0 });
}

function renderAuthGate(main) {
  const nav = document.querySelector('.bottom-nav');
  if (nav) nav.style.display = 'none';

  const hasClientId = Boolean(CONFIG.auth.googleClientId);
  main.innerHTML = `
    <section class="panel" style="max-width:480px;margin:2rem auto;text-align:center;">
      <div class="brand-logo" style="width:48px;height:48px;font-size:1.2rem;margin:0 auto 0.75rem;">LF</div>
      <h2>Sign in to LIFEFORK</h2>
      <p style="color:var(--text-muted);">
        Google Sign-In is required to access LIFEFORK, sync your Decision Cards, and protect outcome ownership.
      </p>
      <div class="notice" style="text-align:left;">
        <strong>Privacy Guarantee:</strong> Your Google name, email, and photo are <strong>never</strong> stored in any Decision Card. Only an anonymous owner hash is used.
      </div>
      ${hasClientId ? `
        <div id="google-signin-slot" style="display:flex;justify-content:center;margin:1.25rem 0;"></div>
      ` : `
        <div class="notice notice-warn" style="text-align:left;">
          <strong>Setup needed for live Google OAuth:</strong> Paste your Google Web Client ID into <code>CONFIG.auth.googleClientId</code> in <code>js/config.js</code>.
        </div>
        <button id="dev-signin-btn" type="button" class="btn btn-primary" style="width:100%;">
          Continue with Local Dev Session
        </button>
      `}
    </section>
  `;

  if (hasClientId) {
    renderGoogleSignInButton(main.querySelector('#google-signin-slot'), () => {
      updateAuthButton();
      renderCurrentRoute();
    });
  } else {
    main.querySelector('#dev-signin-btn')?.addEventListener('click', async () => {
      await signInLocalDev();
      updateAuthButton();
      renderCurrentRoute();
    });
  }
}

function renderCurrentRoute() {
  const main = document.getElementById('app-main');
  if (!isSignedIn()) {
    renderAuthGate(main);
    return;
  }

  const nav = document.querySelector('.bottom-nav');
  if (nav) nav.style.display = 'flex';

  const ctx = {
    cards: allCards,
    cardId: routeParams.id,
    onCardsChanged: loadAllCards,
    onAuthChanged: () => {
      updateAuthButton();
      renderCurrentRoute();
    },
    navigate
  };

  switch (currentRoute) {
    case 'explore': return renderExplore(main, ctx);
    case 'create': return renderCreate(main, ctx);
    case 'card': return renderCardView(main, ctx);
    case 'fork': return renderForkView(main, ctx);
    case 'outcomes': return renderOutcomesView(main, ctx);
    case 'my-cards': return renderMyCardsView(main, ctx);
    case 'method': return renderMethodView(main, ctx);
    case 'admin':
    case 'moderation': return renderModerationView(main, ctx);
    case 'bias-report': return renderBiasReportView(main, ctx);
    case 'profile': return renderProfileView(main, ctx);
    default: return renderExplore(main, ctx);
  }
}

function updateAuthButton() {
  const btn = document.getElementById('auth-btn');
  const label = document.getElementById('auth-btn-label');
  const profileBtn = document.getElementById('profile-btn');
  const adminBtn = document.getElementById('admin-btn');
  if (!btn || !label) return;
  const session = getAuthSession();
  if (session) {
    btn.style.display = 'inline-flex';
    label.textContent = 'Sign out';
    btn.onclick = () => {
      signOut();
      updateAuthButton();
      renderCurrentRoute();
    };
    if (profileBtn) {
      profileBtn.style.display = 'inline-flex';
      profileBtn.onclick = () => navigate('profile');
    }
    if (adminBtn) {
      if (isAdmin()) {
        adminBtn.style.display = 'inline-flex';
        adminBtn.onclick = () => navigate('admin');
      } else {
        adminBtn.style.display = 'none';
      }
    }
  } else {
    btn.style.display = 'none';
    if (profileBtn) profileBtn.style.display = 'none';
    if (adminBtn) adminBtn.style.display = 'none';
  }
}

async function init() {
  await initStorage();
  await loadLanguage('en');
  await loadAllCards();
  await flushOutbox();

  document.querySelectorAll('[data-route]').forEach((btn) => {
    btn.addEventListener('click', () => navigate(btn.dataset.route));
  });
  document.querySelectorAll('[data-nav]').forEach((link) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      navigate(link.dataset.nav);
    });
  });

  const langSelect = document.getElementById('lang-select');
  if (langSelect) {
    langSelect.addEventListener('change', async (e) => {
      await loadLanguage(e.target.value);
      renderCurrentRoute();
    });
  }

  updateAuthButton();
  renderCurrentRoute();

  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
}

init().catch((err) => {
  console.error('LIFEFORK init error:', err);
  const main = document.getElementById('app-main');
  if (main) {
    main.innerHTML = `<div class="panel"><div class="notice notice-bad">Startup error: ${err?.message || err}</div></div>`;
  }
});
