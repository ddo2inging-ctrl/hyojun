const STORAGE_KEY = "intro:theme";

function $(selector, root = document) {
  return root.querySelector(selector);
}

function $all(selector, root = document) {
  return Array.from(root.querySelectorAll(selector));
}

function setTheme(theme) {
  if (theme === "light") document.documentElement.setAttribute("data-theme", "light");
  else document.documentElement.removeAttribute("data-theme");

  const chip = $("[data-theme-toggle]");
  if (chip) {
    const icon = chip.querySelector(".chip__icon");
    const text = chip.querySelector(".chip__text");
    const isLight = theme === "light";
    if (icon) icon.textContent = isLight ? "☀" : "☾";
    if (text) text.textContent = isLight ? "라이트" : "다크";
  }
}

function getInitialTheme() {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved === "light" || saved === "dark") return saved;
  return window.matchMedia?.("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

function showToast(message) {
  const toast = $(".toast");
  if (!toast) return;
  const msg = toast.querySelector(".toast__msg");
  if (msg) msg.textContent = message;
  toast.hidden = false;
  toast.animate(
    [
      { transform: "translateX(-50%) translateY(8px)", opacity: 0 },
      { transform: "translateX(-50%) translateY(0)", opacity: 1 },
    ],
    { duration: 180, easing: "ease-out", fill: "forwards" },
  );

  window.clearTimeout(showToast._t);
  showToast._t = window.setTimeout(() => {
    toast.animate(
      [
        { transform: "translateX(-50%) translateY(0)", opacity: 1 },
        { transform: "translateX(-50%) translateY(8px)", opacity: 0 },
      ],
      { duration: 180, easing: "ease-in", fill: "forwards" },
    );
    window.setTimeout(() => (toast.hidden = true), 190);
  }, 1800);
}

function setupThemeToggle() {
  const theme = getInitialTheme();
  setTheme(theme);

  const btn = $("[data-theme-toggle]");
  if (!btn) return;
  btn.addEventListener("click", () => {
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    const next = isLight ? "dark" : "light";
    localStorage.setItem(STORAGE_KEY, next);
    setTheme(next);
    showToast(`${next === "light" ? "라이트" : "다크"} 모드로 전환했어요.`);
  });
}

async function copyText(value) {
  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = value;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand("copy");
    ta.remove();
    return ok;
  }
}

function setupCopyButtons() {
  $all("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const value = btn.getAttribute("data-copy") || "";
      if (!value) return;
      const ok = await copyText(value);
      showToast(ok ? "이메일을 복사했어요." : "복사에 실패했어요.");
    });
  });
}

function setupReveal() {
  const targets = $all(".reveal");
  if (!targets.length) return;

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add("isVisible");
            io.unobserve(e.target);
          }
        });
      },
      { threshold: 0.12 },
    );
    targets.forEach((el) => io.observe(el));
  } else {
    targets.forEach((el) => el.classList.add("isVisible"));
  }
}

function setupHeaderElevate() {
  const header = $("[data-elevate]");
  if (!header) return;
  const onScroll = () => {
    header.classList.toggle("isElevated", window.scrollY > 6);
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
}

function setupActiveNav() {
  const links = $all(".nav__link").filter((a) => a.getAttribute("href")?.startsWith("#"));
  const map = new Map(
    links
      .map((a) => {
        const id = a.getAttribute("href")?.slice(1);
        const el = id ? document.getElementById(id) : null;
        return el ? [el, a] : null;
      })
      .filter(Boolean),
  );

  const sections = Array.from(map.keys());
  if (!sections.length) return;

  const setActive = (activeEl) => {
    links.forEach((a) => a.classList.remove("isActive"));
    const a = map.get(activeEl);
    if (a) a.classList.add("isActive");
  };

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (visible) setActive(visible.target);
      },
      { rootMargin: "-20% 0px -65% 0px", threshold: [0.1, 0.2, 0.3, 0.4, 0.5] },
    );
    sections.forEach((s) => io.observe(s));
  } else {
    setActive(sections[0]);
  }
}

function setupMobileNav() {
  const toggle = $(".nav__toggle");
  const menu = $(".nav__menu");
  if (!toggle || !menu) return;

  const setOpen = (open) => {
    menu.classList.toggle("isOpen", open);
    toggle.setAttribute("aria-expanded", String(open));
  };

  toggle.addEventListener("click", () => setOpen(!menu.classList.contains("isOpen")));
  $all(".nav__link", menu).forEach((a) => {
    a.addEventListener("click", () => setOpen(false));
  });

  document.addEventListener("click", (e) => {
    if (!menu.classList.contains("isOpen")) return;
    const t = e.target;
    if (t instanceof Node && !menu.contains(t) && !toggle.contains(t)) setOpen(false);
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") setOpen(false);
  });
}

function setupYear() {
  const y = $("[data-year]");
  if (y) y.textContent = String(new Date().getFullYear());
}

setupThemeToggle();
setupCopyButtons();
setupReveal();
setupHeaderElevate();
setupActiveNav();
setupMobileNav();
setupYear();

