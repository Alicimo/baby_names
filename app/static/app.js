document.querySelectorAll(".vote-grid form").forEach((form) => {
  form.addEventListener("submit", () => {
    document.querySelectorAll(".vote-card").forEach((button) => {
      button.disabled = true;
    });
    form.querySelector(".vote-card").classList.add("is-selected");
  });
});

window.addEventListener("pageshow", () => {
  document.querySelectorAll(".vote-card").forEach((button) => {
    button.disabled = false;
    button.classList.remove("is-selected");
  });
});
