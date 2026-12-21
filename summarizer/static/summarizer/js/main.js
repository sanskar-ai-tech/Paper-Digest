(function () {
  const root = document.documentElement;
  const saved = localStorage.getItem("paperdigest-theme");
  if (saved) root.dataset.theme = saved;
  const button = document.getElementById("theme-toggle");
  if (button) button.addEventListener("click", function () {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("paperdigest-theme", root.dataset.theme);
  });
})();
