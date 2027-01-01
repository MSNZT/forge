(() => {
  const key = "forge-theme";
  const root = document.documentElement;
  const read = () => {
    try { return localStorage.getItem(key) === "dark" ? "dark" : "light" }
    catch { return "light" }
  };
  const apply = theme => {
    root.dataset.theme = theme;
    root.style.colorScheme = theme;
    const button = document.getElementById("theme");
    if (!button) return;
    button.setAttribute("aria-pressed", String(theme === "dark"));
    button.title = theme === "dark" ? "Светлая тема" : "Тёмная тема";
    button.setAttribute("aria-label", theme === "dark" ? "Включить светлую тему" : "Включить тёмную тему");
  };
  apply(read());
  const ready = () => {
    const button = document.getElementById("theme");
    if (!button) return;
    apply(read());
    button.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      try { localStorage.setItem(key, next) } catch {}
      apply(next);
    });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready);
  else ready();
})();
