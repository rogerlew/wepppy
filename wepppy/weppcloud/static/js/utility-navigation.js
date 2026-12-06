document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  const menu = document.querySelector('details[name="interfaces-navigation"][open]');
  if (menu) {
    menu.open = false;
    menu.querySelector("summary").focus();
  }
});
