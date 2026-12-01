(function (global) {
  const LOGIN_PATH = "/login";
  const PROTECTED_PAGES = new Set(["/home", "/budget", "/progress", "/track", "/notifications", "/account", "/welcome"]);
  let authenticated = false;
  let currentEmail = "";
  let authReady = false;
  const authReadyWaiters = [];
  let tokenRefreshTimer = null;

  const TOKEN_REFRESH_MS = 60 * 60 * 1000;

  function isLoginPage() {
    return global.location.pathname === LOGIN_PATH;
  }

  function loginUrl(nextPath) {
    const next = encodeURIComponent(
      nextPath || global.location.pathname + global.location.search + global.location.hash
    );
    return `${LOGIN_PATH}?next=${next}`;
  }

  function clearClientCaches() {
    try {
      const keys = [];
      for (let index = 0; index < sessionStorage.length; index += 1) {
        const key = sessionStorage.key(index);
        if (key && key.startsWith("sbp:cache:")) keys.push(key);
      }
      for (const key of keys) sessionStorage.removeItem(key);
    } catch {
      /* ignore */
    }
  }

  function installFetchCredentials() {
    const nativeFetch = global.fetch.bind(global);
    global.fetch = function patchedFetch(input, init = {}) {
      const url = typeof input === "string" ? input : input.url;
      const options = { ...init };
      if (url.startsWith("/api/")) {
        options.credentials = "include";
      }
      return nativeFetch(input, options);
    };
  }

  async function refreshSession() {
    try {
      const response = await global.fetch("/api/auth/me");
      if (!response.ok) {
        authenticated = false;
        currentEmail = "";
        return false;
      }
      const data = await response.json();
      authenticated = Boolean(data.authenticated);
      currentEmail = authenticated ? (data.email || "") : "";
      return authenticated;
    } catch {
      authenticated = false;
      currentEmail = "";
      return false;
    }
  }

  async function refreshSessionToken({ silent = true } = {}) {
    if (!authenticated) return false;
    try {
      const response = await global.fetch("/api/auth/refresh", {
        method: "POST",
        credentials: "include",
      });
      if (!response.ok) {
        if (response.status === 401) {
          authenticated = false;
          currentEmail = "";
          updateNav();
          applySavePanels();
          global.dispatchEvent(
            new CustomEvent("sbp:auth-ready", {
              detail: { authenticated: false, email: "" },
            })
          );
        }
        return false;
      }
      const data = await response.json();
      authenticated = Boolean(data.authenticated);
      return authenticated;
    } catch {
      if (!silent) authenticated = false;
      return false;
    }
  }

  function msUntilNextHour() {
    const now = new Date();
    const next = new Date(now);
    next.setMinutes(0, 0, 0);
    next.setHours(next.getHours() + 1);
    return Math.max(0, next.getTime() - now.getTime());
  }

  function scheduleSilentTokenRefresh() {
    if (tokenRefreshTimer) {
      clearTimeout(tokenRefreshTimer);
      tokenRefreshTimer = null;
    }
    if (!authenticated) return;

    const tick = async () => {
      await refreshSessionToken({ silent: true });
      if (authenticated) {
        tokenRefreshTimer = global.setTimeout(tick, TOKEN_REFRESH_MS);
      }
    };

    tokenRefreshTimer = global.setTimeout(tick, msUntilNextHour());
  }

  function isAuthenticated() {
    return authenticated;
  }

  async function logout() {
    try {
      await global.fetch("/api/auth/logout", { method: "POST" });
    } catch {
      /* ignore */
    }
    authenticated = false;
    currentEmail = "";
    clearClientCaches();
    if (tokenRefreshTimer) {
      clearTimeout(tokenRefreshTimer);
      tokenRefreshTimer = null;
    }
    global.location.href = LOGIN_PATH;
  }

  function isProtectedPage() {
    return PROTECTED_PAGES.has(global.location.pathname);
  }

  /** Guest-visible nav links — same on every page (see updateNav). */
  const PUBLIC_NAV = [
    { href: LOGIN_PATH, icon: "login", i18n: "nav.signin", signIn: true },
    { href: "/plan", icon: "calculate", i18n: "nav.plan", alsoActive: ["/"] },
    { href: "/pricing", icon: "sell", i18n: "nav.pricing" },
    { href: "/ideas", icon: "savings", i18n: "nav.ideas" },
    { href: "/suggestions", icon: "lightbulb", i18n: "nav.suggestions" },
  ];

  function navText(i18nKey) {
    return window.SbpI18n?.t(i18nKey) || i18nKey;
  }

  function linkIsActive(spec) {
    const path = global.location.pathname;
    if (spec.signIn) return isLoginPage();
    if (path === spec.href) return true;
    return (spec.alsoActive || []).includes(path);
  }

  const AUTH_NAV_HREFS = new Set(["/home", "/budget", "/progress", "/track", "/notifications", "/account"]);

  function createPublicNavLink(spec) {
    const link = document.createElement("a");
    link.href = spec.href;
    if (spec.signIn) {
      link.setAttribute("data-nav-signin", "true");
      link.classList.add("nav-sign-in");
    }
    link.classList.toggle("active", linkIsActive(spec));
    link.innerHTML = `<span class="material-symbols-outlined" aria-hidden="true">${spec.icon}</span><span data-i18n="${spec.i18n}">${navText(spec.i18n)}</span>`;
    return link;
  }

  /** Rebuild guest links on every page — one Sign in, always includes Suggestions. */
  function ensureStandardNav() {
    const nav = document.querySelector(".nav");
    if (!nav) return;

    const authLinks = [];
    for (const child of [...nav.children]) {
      if (child.tagName !== "A") continue;
      const href = child.getAttribute("href") || "";
      if (child.hasAttribute("data-auth-required") || AUTH_NAV_HREFS.has(href)) {
        authLinks.push(child);
        child.remove();
        continue;
      }
      child.remove();
    }

    const authByHref = new Map(authLinks.map((link) => [link.getAttribute("href"), link]));
    const authOrder = ["/home", "/budget", "/progress", "/track"];
    const orderedAuth = [];
    for (const href of authOrder) {
      const link = authByHref.get(href);
      if (link) orderedAuth.push(link);
    }
    for (const link of authLinks) {
      if (!orderedAuth.includes(link)) orderedAuth.push(link);
    }

    const fragment = document.createDocumentFragment();
    for (const link of orderedAuth) fragment.appendChild(link);
    for (const spec of PUBLIC_NAV) fragment.appendChild(createPublicNavLink(spec));
    nav.appendChild(fragment);
  }

  function updateNav() {
    const nav = document.querySelector(".nav");
    if (!nav) return;

    ensureStandardNav();

    nav.querySelector("[data-auth-logout]")?.remove();

    for (const link of nav.querySelectorAll("[data-auth-required]")) {
      link.hidden = !authenticated;
    }

    for (const link of nav.querySelectorAll("[data-nav-signin]")) {
      link.hidden = authenticated;
    }
  }

  const ensureNavPricing = ensureStandardNav;

  function applySavePanels() {
    const savePanels = document.querySelectorAll("[data-auth-save-panel]");
    for (const panel of savePanels) {
      if (authenticated) {
        panel.hidden = false;
        panel.classList.remove("is-guest-hidden");
      } else {
        panel.hidden = true;
        panel.classList.add("is-guest-hidden");
      }
    }

    const guestNotes = document.querySelectorAll("[data-auth-guest-note]");
    for (const note of guestNotes) {
      note.hidden = authenticated;
    }
  }

  function whenAuthReady(fn) {
    if (authReady) {
      Promise.resolve().then(fn);
      return;
    }
    authReadyWaiters.push(fn);
  }

  function flushAuthReadyWaiters() {
    const waiters = authReadyWaiters.splice(0, authReadyWaiters.length);
    for (const fn of waiters) {
      try {
        fn();
      } catch {
        /* ignore */
      }
    }
  }

  async function initAuth() {
    await refreshSession();

    // Protected routes are already gated server-side; avoid client redirect loops.
    updateNav();
    applySavePanels();
    authReady = true;
    global.dispatchEvent(
      new CustomEvent("sbp:auth-ready", {
        detail: { authenticated, email: currentEmail },
      })
    );
    global.SbpI18n?.syncAccountChrome?.({
      detail: { authenticated, email: currentEmail },
    });
    flushAuthReadyWaiters();
    if (authenticated) {
      scheduleSilentTokenRefresh();
    }
  }

  installFetchCredentials();

  global.SbpAuth = {
    refreshSession,
    refreshSessionToken,
    isAuthenticated,
    currentEmail() {
      return currentEmail;
    },
    whenAuthReady,
    logout,
    clearClientCaches,
    isLoginPage,
    loginUrl,
    ensureStandardNav,
    ensureNavPricing,
    get authReady() {
      return authReady;
    },
  };

  function onDomReady() {
    ensureStandardNav();
    initAuth();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", onDomReady);
  } else {
    onDomReady();
  }
})(window);
