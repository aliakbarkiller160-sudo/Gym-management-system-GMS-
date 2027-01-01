const sidebar = document.getElementById("sidebar");
const backdrop = document.getElementById("sidebar-backdrop");

function setSidebar(open) {
  if (!sidebar) return;
  sidebar.classList.toggle("-translate-x-full", !open);
  backdrop?.classList.toggle("hidden", !open);
}

function dismissToast(toast) {
  if (!toast || toast.classList.contains("leaving")) return;
  toast.classList.add("leaving");
  toast.addEventListener("animationend", () => toast.remove(), { once: true });
}

document.addEventListener("click", (event) => {
  if (event.target.closest("[data-sidebar-open]")) setSidebar(true);
  if (event.target.closest("[data-sidebar-close]")) setSidebar(false);

  const toggle = event.target.closest("[data-toggle]");
  if (toggle) {
    document.querySelector(toggle.dataset.toggle)?.classList.toggle("hidden");
  }
  const dismiss = event.target.closest("[data-dismiss]");
  if (dismiss) {
    dismissToast(dismiss.closest(".toast") || dismiss.parentElement);
  }
  const reveal = event.target.closest("[data-reveal]");
  if (reveal) {
    const input = reveal.parentElement.querySelector("[data-password]");
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    reveal.textContent = show ? "Hide" : "Show";
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") setSidebar(false);
  const typing = event.target.closest("input, textarea, select, [contenteditable]");
  if (typing || event.ctrlKey || event.metaKey || event.altKey) return;
  const target = document.querySelector(`[data-hotkey="${event.key}"]`);
  if (target) {
    event.preventDefault();
    target.focus();
  }
});

document.addEventListener("submit", (event) => {
  const message = event.target.dataset.confirm;
  if (message && !window.confirm(message)) {
    event.preventDefault();
  }
});

document.querySelectorAll('[data-toast="auto"]').forEach((toast) => {
  setTimeout(() => dismissToast(toast), 4500);
});

document.querySelectorAll("form[data-autosubmit]").forEach((form) => {
  let timer;
  form.addEventListener("change", (event) => {
    if (!event.target.matches("[data-debounce]")) form.requestSubmit();
  });
  form.querySelectorAll("[data-debounce]").forEach((input) => {
    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => form.requestSubmit(), 400);
    });
  });
});
