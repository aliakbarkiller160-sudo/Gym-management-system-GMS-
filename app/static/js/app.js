document.addEventListener("click", (event) => {
  const toggle = event.target.closest("[data-toggle]");
  if (toggle) {
    document.querySelector(toggle.dataset.toggle)?.classList.toggle("hidden");
  }
  const dismiss = event.target.closest("[data-dismiss]");
  if (dismiss) {
    dismiss.parentElement.remove();
  }
});

document.addEventListener("submit", (event) => {
  const message = event.target.dataset.confirm;
  if (message && !window.confirm(message)) {
    event.preventDefault();
  }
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
