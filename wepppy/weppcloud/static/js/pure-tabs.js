// Activate the Pure tabset macro on pages that import this module.
for (const list of document.querySelectorAll("[data-tabset] > [role=tablist]")) {
  const tabs = Array.from(list.querySelectorAll(":scope > [role=tab]"));
  function select(tab) {
    for (const item of tabs) {
      const active = tab === item;
      const panel = document.getElementById(item.getAttribute("aria-controls"));
      item.tabIndex = active ? 0 : -1;
      item.setAttribute("aria-selected", String(active));
      item.classList.toggle("is-active", active);
      panel.classList.toggle("is-active", active);
      panel.hidden = !active;
    }
    tab.focus();
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => select(tab));
    tab.addEventListener("keydown", event => {
      let next;
      switch (event.key) {
        case "ArrowLeft": next = (index + tabs.length - 1) % tabs.length; break;
        case "ArrowRight": next = (index + 1) % tabs.length; break;
        case "Home": next = 0; break;
        case "End": next = tabs.length - 1; break;
        default: return;
      }
      event.preventDefault();
      select(tabs[next]);
    });
  });
}
