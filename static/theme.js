// Apply display preferences before CSS paints. No conversation content is stored.
(() => {
  let p = {};
  try {
    p =
      JSON.parse(localStorage.getItem("ai-himanshu-display-v2") || "{}") || {};
  } catch {}
  const theme = ["dark", "light", "system"].includes(p.theme)
    ? p.theme
    : "dark";
  const dark =
    theme === "dark" ||
    (theme === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.dataset.palette =
    p.palette === "violet" ? "violet" : "cyan";
  document.documentElement.dataset.motion =
    p.motion === "reduced" ? "reduced" : "auto";
})();
