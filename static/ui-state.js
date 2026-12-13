export const DISPLAY_KEY = "ai-himanshu-display-v2";
export const SAVED_KEY = "ai-himanshu-saved-projects-v2";
export function normalizeDisplay(p = {}) {
  p = p && typeof p === "object" ? p : {};
  return {
    theme: ["dark", "light", "system"].includes(p.theme) ? p.theme : "dark",
    palette: p.palette === "violet" ? "violet" : "cyan",
    motion: p.motion === "reduced" ? "reduced" : "auto",
    layout: p.layout === "list" ? "list" : "grid",
    sources: p.sources === true,
  };
}
export function projectGroup(p) {
  const s = p.status.toLowerCase();
  if (/in progress|backlog|ongoing|recurring/.test(s)) return "progress";
  if (
    /complete|hosted|poc complete|documented contribution|documented analysis/.test(
      s,
    )
  )
    return "delivered";
  return "prototype";
}
export function filterProjects(
  projects,
  {
    query = "",
    area = "All",
    kind = "All",
    status = "All",
    savedOnly = false,
    saved = [],
    sort = "featured",
  } = {},
) {
  const q = query.toLowerCase().trim();
  const matches = projects.filter(
    (p) =>
      (area === "All" || p.area === area) &&
      (kind === "All" || p.kind === kind) &&
      (status === "All" || projectGroup(p) === status) &&
      (!savedOnly || saved.includes(p.id)) &&
      `${p.title} ${p.summary} ${p.stack.join(" ")} ${p.kind}`
        .toLowerCase()
        .includes(q),
  );
  return matches.sort((a, b) =>
    sort === "name"
      ? a.title.localeCompare(b.title)
      : sort === "area"
        ? a.area.localeCompare(b.area) || a.title.localeCompare(b.title)
        : Number(!!b.featured) - Number(!!a.featured),
  );
}
export function toggleSelection(ids, id, max = 3) {
  if (ids.includes(id)) return ids.filter((x) => x !== id);
  if (ids.length >= max) return ids;
  return [...ids, id];
}
export function validSaved(value, projects) {
  return Array.isArray(value)
    ? [
        ...new Set(
          value.filter(
            (x) => typeof x === "string" && projects.some((p) => p.id === x),
          ),
        ),
      ]
    : [];
}

// These helpers use only reviewed project data and allowlisted hash routes.
export function parseRoute(hash, projects = []) {
  const [page, id, ...extra] = String(hash).replace(/^#/, "").split("/");
  const allowed = ["about", "projects", "resume", "ask"];
  const valid = allowed.includes(page) ? page : "about";
  return {
    page: valid,
    project:
      valid === "projects" && !extra.length
        ? projects.find((p) => p.id === id) || null
        : null,
  };
}
export function featuredForFocus(projects, focus = "All") {
  const matching =
    focus === "All"
      ? projects.filter((p) => p.featured)
      : projects.filter((p) => p.area === focus);
  return [...matching]
    .sort((a, b) => Number(!!b.featured) - Number(!!a.featured))
    .slice(0, 4);
}
export function adjacentProject(projects, id, direction) {
  const index = projects.findIndex((p) => p.id === id);
  if (index < 0 || !projects.length) return null;
  return projects[
    (index + (direction < 0 ? -1 : 1) + projects.length) % projects.length
  ];
}
