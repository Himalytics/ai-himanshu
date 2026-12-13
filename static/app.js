import { renderMarkdown } from "/static/markdown.js";
import { takeDraft, restoreDraft } from "/static/chat-state.js";
import {
  DISPLAY_KEY,
  SAVED_KEY,
  normalizeDisplay,
  filterProjects,
  toggleSelection,
  validSaved,
  parseRoute,
  featuredForFocus,
  adjacentProject,
} from "/static/ui-state.js";

const $ = (id) => document.getElementById(id);
const node = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
const icons = {
  arrow: "M5 19 19 5M5 5h14v14",
  search: "M21 21l-5-5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0",
  spark: "m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3",
  layers: "m12 3 10 5-10 5L2 8l10-5M2 12l10 5 10-5M2 16l10 5 10-5",
  check: "m5 12 4 4L19 6",
  chat: "M21 11a9 9 0 0 1-9 9H3l1.5-5A9 9 0 1 1 21 11ZM8 10h8M8 14h4",
  code: "m8 7-5 5 5 5m8-10 5 5-5 5m-3-12-2 14",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  bookmark: "M6 3h12v18l-6-4-6 4V3",
  compare: "M4 6h7v14H4V6Zm9-3h7v14h-7V3",
  grid: "M3 3h7v7H3V3Zm11 0h7v7h-7V3ZM3 14h7v7H3v-7Zm11 0h7v7h-7v-7",
  list: "M8 5h13M8 12h13M8 19h13M3 5h.1M3 12h.1M3 19h.1",
  close: "m6 6 12 12M6 18 18 6",
  sliders: "M4 7h8m4 0h4M4 17h3m4 0h9M12 4v6M7 14v6",
  print: "M6 9V3h12v6M6 17H3V9h18v8h-3M6 14h12v7H6v-7",
  plus: "M12 5v14M5 12h14",
  send: "M12 20V4m-6 6 6-6 6 6",
  copy: "M8 8h13v13H8V8ZM4 16H2V2h14v2",
  database:
    "M21 6c0 2-4 4-9 4S3 8 3 6s4-4 9-4 9 2 9 4ZM3 6v12c0 2 4 4 9 4s9-2 9-4V6M3 12c0 2 4 4 9 4s9-2 9-4",
  chart: "M4 3v18h18M8 16v-5m5 5V6m5 10v-8",
  flask: "M9 3h6m-5 0v6l-6 9a2 2 0 0 0 2 3h12a2 2 0 0 0 2-3l-6-9V3M7 15h10",
  home: "m3 10 9-7 9 7M5 9v12h5v-7h4v7h5V9",
  file: "M14 2H4v20h16V8l-6-6Zm0 0v6h6M8 12h8M8 16h6",
};
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(svg.namespaceURI, "path");
  path.setAttribute("d", icons[name] || icons.layers);
  svg.append(path);
  return svg;
}
function fillIcons(root = document) {
  root
    .querySelectorAll("[data-icon]")
    .forEach((n) => n.replaceChildren(icon(n.dataset.icon)));
}
function iconButton(name, label, cls = "icon-button") {
  const b = node("button", undefined, cls);
  b.type = "button";
  b.setAttribute("aria-label", label);
  b.title = label;
  b.append(icon(name));
  return b;
}
fillIcons();

function readStorage(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
}
function saveStorage(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    toast(
      "Your browser could not save this preference. It still applies for this visit.",
    );
  }
}
let display = normalizeDisplay(readStorage(DISPLAY_KEY, {}));
let portfolio,
  area = "All",
  savedOnly = false,
  saved = [],
  compared = [],
  selectedProject = null;
let history = [],
  transcript = [],
  busy = false,
  config = { mode: "public", ai_enabled: false };
let toastTimer;
function toast(text) {
  $("toast").textContent = text;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("toast").hidden = true), 3300);
}
function notice(text) {
  $("notice").textContent = text;
  $("notice").hidden = !text;
}
const colorScheme = matchMedia("(prefers-color-scheme: dark)");
function applyDisplay(persist = false) {
  const dark =
    display.theme === "dark" ||
    (display.theme === "system" && colorScheme.matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.dataset.palette = display.palette;
  document.documentElement.dataset.motion = display.motion;
  document.querySelector("meta[name=theme-color]").content = dark
    ? "#0a1020"
    : "#f6f8fc";
  document
    .querySelectorAll("[data-theme-choice]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(b.dataset.themeChoice === display.theme),
      ),
    );
  document
    .querySelectorAll("button[data-palette]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(b.dataset.palette === display.palette),
      ),
    );
  document
    .querySelectorAll("[data-layout]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(b.dataset.layout === display.layout),
      ),
    );
  $("all-projects").classList.toggle("list-layout", display.layout === "list");
  $("motion-toggle").setAttribute(
    "aria-checked",
    String(display.motion === "reduced"),
  );
  $("sources-toggle").setAttribute("aria-checked", String(display.sources));
  if (persist) saveStorage(DISPLAY_KEY, display);
}
colorScheme.addEventListener("change", () => applyDisplay());
applyDisplay();
const showDialog = (id) => {
  if (!$(id).open) $(id).showModal();
};
$("open-display").onclick = $("footer-display").onclick = () =>
  showDialog("display-dialog");
document.querySelectorAll("[data-theme-choice]").forEach(
  (b) =>
    (b.onclick = () => {
      display.theme = b.dataset.themeChoice;
      applyDisplay(true);
    }),
);
document.querySelectorAll("button[data-palette]").forEach(
  (b) =>
    (b.onclick = () => {
      display.palette = b.dataset.palette;
      applyDisplay(true);
    }),
);
document.querySelectorAll("[data-layout]").forEach(
  (b) =>
    (b.onclick = () => {
      display.layout = b.dataset.layout;
      applyDisplay(true);
    }),
);
$("motion-toggle").onclick = () => {
  display.motion = display.motion === "reduced" ? "auto" : "reduced";
  applyDisplay(true);
};
$("sources-toggle").onclick = () => {
  display.sources = !display.sources;
  applyDisplay(true);
};
document
  .querySelectorAll("[data-close]")
  .forEach((b) => (b.onclick = () => $(b.dataset.close).close()));
document.querySelectorAll("dialog").forEach((d) =>
  d.addEventListener("click", (e) => {
    if (e.target !== d) return;
    const r = d.getBoundingClientRect();
    if (
      e.clientX < r.left ||
      e.clientX > r.right ||
      e.clientY < r.top ||
      e.clientY > r.bottom
    )
      d.close();
  }),
);

function closeMenu() {
  const menu = $("mobile-menu");
  $("main-nav").classList.remove("open");
  menu.setAttribute("aria-expanded", "false");
  menu.setAttribute("aria-label", "Open navigation");
}
$("mobile-menu").onclick = () => {
  const open = $("mobile-menu").getAttribute("aria-expanded") !== "true";
  $("main-nav").classList.toggle("open", open);
  $("mobile-menu").setAttribute("aria-expanded", String(open));
  $("mobile-menu").setAttribute(
    "aria-label",
    open ? "Close navigation" : "Open navigation",
  );
};
document.addEventListener("click", (e) => {
  if (!e.target.closest(".site-header")) closeMenu();
});
let projectReturnHash = "#projects",
  projectTrigger = null,
  ignoreProjectClose = false;
function route() {
  $("toast").hidden = true;
  clearTimeout(toastTimer);
  const { page, project } = parseRoute(
    location.hash,
    portfolio?.projects || [],
  );
  document.querySelectorAll(".page").forEach((n) => (n.hidden = n.id !== page));
  document.querySelectorAll("[data-nav]").forEach((n) => {
    n.classList.toggle("active", n.dataset.nav === page);
    if (n.dataset.nav === page) n.setAttribute("aria-current", "page");
    else n.removeAttribute("aria-current");
  });
  document.title = project
    ? `${project.title} — Himanshu Jadaun`
    : {
        about: "Himanshu Jadaun — Data, systems & applied AI",
        projects: "Projects — Himanshu Jadaun",
        resume: "Résumé — Himanshu Jadaun",
        ask: "Ask AI Himanshu — A conversation with context",
      }[page];
  closeMenu();
  if (project) renderProjectDetail(project);
  else if ($("project-dialog").open) {
    ignoreProjectClose = true;
    $("project-dialog").close();
  }
  window.scrollTo({ top: 0, behavior: "instant" });
}
window.addEventListener("hashchange", route);
window.addEventListener("popstate", route);
$("project-dialog").addEventListener("close", () => {
  if (ignoreProjectClose) {
    ignoreProjectClose = false;
    return;
  }
  if (parseRoute(location.hash, portfolio?.projects || []).project) {
    historyRouteReplace(projectReturnHash);
    route();
    if (projectTrigger?.isConnected && projectTrigger.getClientRects().length)
      projectTrigger.focus({ preventScroll: true });
  }
});
function historyRouteReplace(hash) {
  window.history.replaceState(null, "", hash);
}

const paths = {
  public: [
    [
      "A good question",
      "A GOOD QUESTION",
      "A visitor asks about professional experience, a project, or a technical decision.",
    ],
    [
      "Reviewed evidence",
      "REVIEWED EVIDENCE",
      "The hosted app retrieves from curated public summaries. Private memories and employer assets are excluded.",
    ],
    [
      "Hosted generation",
      "HOSTED GENERATION",
      "Cloudflare Workers AI uses the selected public context. Reviewed certification-status questions use a fixed evidence lookup.",
    ],
    [
      "Answers with sources",
      "ANSWERS WITH SOURCES",
      "Answers include source excerpts. When inference is unavailable, matching evidence can still be shown. Citations help review a claim; they do not prove it.",
    ],
  ],
  local: [
    [
      "An owner’s question",
      "AN OWNER’S QUESTION",
      "The private local companion provides an authenticated workspace for reviewed knowledge and conversations.",
    ],
    [
      "SQLite / FTS5",
      "REVIEWED LOCAL KNOWLEDGE",
      "Reviewed records live in SQLite. FTS5 retrieves relevant passages; private records stay outside the public export.",
    ],
    [
      "Ollama + Qwen3",
      "LOCAL GENERATION",
      "The local mode uses Qwen3 through Ollama on the computer running the application. It does not need a paid OpenAI API call.",
    ],
    [
      "Citations + review",
      "CITATIONS + REVIEW",
      "The companion presents source excerpts and preserves uncertainty about undocumented results or credentials.",
    ],
  ],
};
let activePath = "public",
  activeNode = 1;
function renderPath() {
  const p = paths[activePath];
  p.forEach((n, i) => ($("node-" + i).textContent = n[0]));
  $("map-detail-label").textContent = p[activeNode][1];
  $("map-detail-text").textContent = p[activeNode][2];
  document
    .querySelectorAll("[data-path]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.path === activePath)),
    );
  document
    .querySelectorAll("[data-node]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(Number(b.dataset.node) === activeNode),
      ),
    );
  document.querySelector(".visual-corner").textContent =
    activePath === "public" ? "01 / 02" : "02 / 02";
}
document.querySelectorAll("[data-path]").forEach(
  (b) =>
    (b.onclick = () => {
      activePath = b.dataset.path;
      renderPath();
    }),
);
document.querySelectorAll("[data-node]").forEach(
  (b) =>
    (b.onclick = () => {
      activeNode = Number(b.dataset.node);
      renderPath();
    }),
);
renderPath();

function projectClass(p) {
  return (
    { "Applied AI": "ai", "Data Science": "science", Analytics: "analytics" }[
      p.area
    ] || "engineering"
  );
}
function projectIcon(p) {
  return (
    { "Applied AI": "spark", "Data Science": "flask", Analytics: "chart" }[
      p.area
    ] || "database"
  );
}
function renderTags(parent, items) {
  parent.replaceChildren(...items.map((t) => node("span", t)));
}
function toggleSaved(id) {
  saved = saved.includes(id) ? saved.filter((x) => x !== id) : [...saved, id];
  saveStorage(SAVED_KEY, saved);
  renderAllProjects();
}
function toggleCompared(id) {
  if (!compared.includes(id) && compared.length >= 3) {
    toast("Compare up to three projects. Remove one to add another.");
    return;
  }
  compared = toggleSelection(compared, id);
  renderAllProjects();
  renderCompareBar();
}
function projectCard(p) {
  const card = node("article", undefined, "project-card " + projectClass(p));
  card.dataset.project = p.id;
  const top = node("div", undefined, "card-top"),
    glyph = node("span", undefined, "project-glyph");
  glyph.append(icon(projectIcon(p)));
  const controls = node("div", undefined, "card-controls");
  const bookmark = iconButton(
    "bookmark",
    `${saved.includes(p.id) ? "Unsave" : "Save"} ${p.title}`,
  );
  bookmark.dataset.action = "save";
  bookmark.setAttribute("aria-pressed", String(saved.includes(p.id)));
  bookmark.onclick = () => toggleSaved(p.id);
  const compare = iconButton(
    "compare",
    `${compared.includes(p.id) ? "Remove from comparison:" : "Compare"} ${p.title}`,
  );
  compare.dataset.action = "compare";
  compare.setAttribute("aria-pressed", String(compared.includes(p.id)));
  compare.onclick = () => toggleCompared(p.id);
  controls.append(bookmark, compare);
  top.append(
    glyph,
    node(
      "span",
      String(portfolio.projects.indexOf(p) + 1).padStart(2, "0"),
      "card-number",
    ),
    controls,
  );
  const h = node("h3", undefined, "project-title"),
    title = node("button", p.title);
  title.type = "button";
  title.onclick = () => openProject(p);
  h.append(title);
  const tags = node("div", undefined, "tags");
  renderTags(tags, p.stack.slice(0, 4));
  const foot = node("div", undefined, "card-footer"),
    detail = node("button", "Explore project", "card-detail");
  detail.type = "button";
  detail.setAttribute("aria-label", `Explore ${p.title}`);
  detail.append(icon("arrow"));
  detail.onclick = () => openProject(p);
  foot.append(node("span", p.status, "status-badge"), detail);
  card.append(
    top,
    node("div", `${p.area} / ${p.kind}`, "card-scope"),
    h,
    node("p", p.summary, "card-summary"),
    tags,
    foot,
  );
  return card;
}
function renderProjects() {
  if (!portfolio) return;
  const projects = filterProjects(portfolio.projects, {
    query: $("project-search").value,
    area,
    kind: $("kind-filter").value,
    status: $("status-filter").value,
    savedOnly,
    saved,
    sort: $("sort-projects").value,
  });
  $("all-projects").replaceChildren(...projects.map(projectCard));
  $("no-projects").hidden = projects.length > 0;
  $("project-count").textContent =
    `${projects.length} of ${portfolio.projects.length} projects & studies${savedOnly ? " · Saved projects" : ""} · Reviewed December 5, 2026`;
  $("saved-count").textContent = saved.length;
  $("saved-filter").setAttribute("aria-pressed", String(savedOnly));
}
function renderAllProjects() {
  if (!portfolio) return;
  const active = document.activeElement,
    card = active?.closest("[data-project]");
  const focus =
    card && active.dataset.action
      ? {
          container: card.parentElement.id,
          id: card.dataset.project,
          action: active.dataset.action,
        }
      : null;
  renderProjects();
  renderFocusedProjects();
  if (focus) {
    const replacement = $(focus.container).querySelector(
      `[data-project="${CSS.escape(focus.id)}"] [data-action="${focus.action}"]`,
    );
    (replacement || $("saved-filter")).focus({ preventScroll: true });
  }
}
function resetFilters() {
  area = "All";
  savedOnly = false;
  $("project-search").value = "";
  $("kind-filter").value = "All";
  $("status-filter").value = "All";
  $("sort-projects").value = "featured";
  document
    .querySelectorAll("[data-filter]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.filter === "All")),
    );
  renderProjects();
}
$("reset-filters").onclick = $("empty-reset").onclick = resetFilters;
$("project-search").oninput = renderProjects;
for (const id of ["kind-filter", "status-filter", "sort-projects"])
  $(id).onchange = renderProjects;
$("saved-filter").onclick = () => {
  savedOnly = !savedOnly;
  renderProjects();
};
document.querySelectorAll("[data-filter]").forEach(
  (b) =>
    (b.onclick = () => {
      area = b.dataset.filter;
      document
        .querySelectorAll("[data-filter]")
        .forEach((n) => n.setAttribute("aria-pressed", String(n === b)));
      renderProjects();
    }),
);
function setProjectLink(id, url) {
  const link = $(id);
  let valid = false;
  try {
    valid = new URL(url).protocol === "https:";
  } catch {}
  link.hidden = !valid;
  if (valid) link.href = url;
  else link.removeAttribute("href");
}
function openProject(p) {
  if (!parseRoute(location.hash, portfolio.projects).project) {
    projectReturnHash = location.hash || "#about";
    projectTrigger = document.activeElement;
    window.history.pushState(null, "", `#projects/${encodeURIComponent(p.id)}`);
  } else historyRouteReplace(`#projects/${encodeURIComponent(p.id)}`);
  route();
}
function renderProjectDetail(p) {
  const changed = selectedProject?.id !== p.id;
  selectedProject = p;
  $("detail-title").textContent = p.title;
  $("detail-kind").textContent =
    `${p.area.toUpperCase()} / ${p.kind.toUpperCase()}`;
  for (const field of ["status", "summary", "approach", "result"])
    $("detail-" + field).textContent = p[field];
  renderTags($("detail-stack"), p.stack);
  setProjectLink("detail-repo", p.repository_url);
  setProjectLink("detail-live", p.deployment_url);
  $("detail-source").textContent =
    "Reviewed professional profile, December 5, 2026. " +
    (p.kind === "Professional"
      ? "Employer work is described at a public portfolio level. Private code and internal assets are excluded."
      : "Scope and limitations reflect the reviewed project history.");
  $("detail-position").textContent =
    `${portfolio.projects.indexOf(p) + 1} / ${portfolio.projects.length}`;
  if (changed) selectDetail("result");
  showDialog("project-dialog");
}
$("ask-project").onclick = () => {
  if (!selectedProject) return;
  $("project-dialog").close();
  location.hash = "ask";
  $("question").value =
    `Tell me about Himanshu’s ${selectedProject.title} project, his contribution, and its current scope. Cite sources.`;
  requestAnimationFrame(() => $("question").focus());
};
function renderCompareBar() {
  const projects = compared.map((id) =>
    portfolio.projects.find((p) => p.id === id),
  );
  $("compare-bar").hidden = !projects.length;
  $("compare-count").textContent = `${projects.length} of 3 selected`;
  $("compare-names").textContent = projects.map((p) => p.title).join(" · ");
  $("open-compare").disabled = projects.length < 2;
}
$("clear-compare").onclick = () => {
  compared = [];
  renderCompareBar();
  renderAllProjects();
};
$("open-compare").onclick = () => {
  const projects = compared.map((id) =>
    portfolio.projects.find((p) => p.id === id),
  );
  const table = node("table"),
    head = node("thead"),
    tr = node("tr");
  const caption = node("caption", "Compare selected projects", "sr-only");
  tr.append(node("th", "Project"));
  projects.forEach((p) => tr.append(node("th", p.title)));
  tr.querySelectorAll("th").forEach((n) => (n.scope = "col"));
  head.append(tr);
  table.append(caption, head);
  const body = node("tbody");
  for (const [label, field] of [
    ["Discipline", "area"],
    ["Scope", "kind"],
    ["Status", "status"],
    ["Purpose", "summary"],
    ["Approach", "approach"],
    ["Results & limits", "result"],
    ["Stack", "stack"],
  ]) {
    const row = node("tr"),
      heading = node("th", label);
    heading.scope = "row";
    row.append(heading);
    projects.forEach((p) =>
      row.append(
        node("td", Array.isArray(p[field]) ? p[field].join(" · ") : p[field]),
      ),
    );
    body.append(row);
  }
  table.append(body);
  $("comparison").replaceChildren(table);
  showDialog("compare-dialog");
};

function renderResume() {
  const p = portfolio;
  $("resume-summary").textContent = p.summary;
  $("credentials").textContent = p.learning || p.credentials;
  $("experience").replaceChildren(
    ...p.experience.map((e) => {
      const item = node("details", undefined, "experience");
      item.open = true;
      const summary = node("summary");
      summary.append(
        node("h3", e.role),
        node("p", e.company, "company"),
        node("p", e.dates, "date"),
      );
      const list = node("ul");
      list.append(...e.bullets.map((s) => node("li", s)));
      item.append(summary, list);
      return item;
    }),
  );
  $("education").replaceChildren(
    ...p.education.map((e) => {
      const item = node("article", undefined, "education");
      item.append(
        node("h3", e.degree),
        node("p", e.school, "school"),
        node("p", e.status, "date"),
        node("p", e.detail),
      );
      return item;
    }),
  );
  $("skills").replaceChildren(
    ...p.skills.map((s) => {
      const group = node("div", undefined, "skill-group");
      group.append(node("h3", s.label));
      const chips = node("div", undefined, "skill-chips");
      s.items.forEach((skill) => {
        const b = node("button", skill);
        b.type = "button";
        b.title = `Find projects using ${skill}`;
        b.onclick = () => {
          resetFilters();
          $("project-search").value = skill;
          renderProjects();
          location.hash = "projects";
          requestAnimationFrame(() => $("project-search").focus());
        };
        chips.append(b);
      });
      group.append(chips);
      return group;
    }),
  );
}
$("experience").addEventListener(
  "toggle",
  () => {
    const entries = [...$("experience").querySelectorAll("details")];
    const open = entries.length > 0 && entries.every((d) => d.open);
    $("resume-detail").setAttribute("aria-expanded", String(open));
    $("resume-detail").textContent = open
      ? "Condense experience"
      : "Expand experience";
  },
  true,
);
$("resume-detail").onclick = () => {
  const open = $("resume-detail").getAttribute("aria-expanded") !== "true";
  $("experience")
    .querySelectorAll("details")
    .forEach((d) => (d.open = open));
  $("resume-detail").setAttribute("aria-expanded", String(open));
  $("resume-detail").textContent = open
    ? "Condense experience"
    : "Expand experience";
};
let beforePrintState;
window.addEventListener("beforeprint", () => {
  beforePrintState = [...$("experience").querySelectorAll("details")].map(
    (d) => d.open,
  );
  $("experience")
    .querySelectorAll("details")
    .forEach((d) => (d.open = true));
});
window.addEventListener("afterprint", () => {
  if (beforePrintState)
    $("experience")
      .querySelectorAll("details")
      .forEach((d, i) => (d.open = beforePrintState[i]));
});
$("print-resume").onclick = () => window.print();

let commands = [],
  commandIndex = 0;
function commandItems() {
  const q = $("command-search").value.trim().toLowerCase();
  const pages = [
    ["Overview", "about", "home"],
    ["Projects", "projects", "grid"],
    ["Résumé", "resume", "file"],
    ["Ask AI Himanshu", "ask", "spark"],
  ].map(([title, page, glyph]) => ({
    title,
    type: "Page",
    glyph,
    run: () => {
      location.hash = page;
    },
  }));
  const projects = (portfolio?.projects || []).map((p) => ({
    title: p.title,
    type: p.area,
    glyph: projectIcon(p),
    run: () => {
      location.hash = "projects";
      openProject(p);
    },
  }));
  return [...pages, ...projects]
    .filter((c) => `${c.title} ${c.type}`.toLowerCase().includes(q))
    .slice(0, 10);
}
function highlightCommand() {
  const options = $("command-results").querySelectorAll("[role=option]");
  options.forEach((b, i) =>
    b.setAttribute("aria-selected", String(i === commandIndex)),
  );
  if (options[commandIndex]) {
    $("command-search").setAttribute(
      "aria-activedescendant",
      options[commandIndex].id,
    );
    options[commandIndex].scrollIntoView({ block: "nearest" });
  } else $("command-search").removeAttribute("aria-activedescendant");
}
function runCommand(index) {
  const command = commands[index];
  if (!command) return;
  $("command-dialog").close();
  command.run();
}
function renderCommands() {
  commands = commandItems();
  commandIndex = 0;
  $("command-results").replaceChildren(
    ...commands.map((c, i) => {
      const b = node("div", undefined, "command-option");
      b.id = "command-" + i;
      b.setAttribute("role", "option");
      b.setAttribute("aria-selected", String(i === 0));
      b.append(icon(c.glyph), node("span", c.title), node("span", c.type));
      b.onpointermove = () => {
        commandIndex = i;
        highlightCommand();
      };
      b.onclick = () => runCommand(i);
      return b;
    }),
  );
  if (!commands.length)
    $("command-results").append(
      node("p", "No matching pages or projects.", "command-empty"),
    );
  highlightCommand();
}
function openCommands() {
  $("command-search").value = "";
  showDialog("command-dialog");
  renderCommands();
  $("command-search").focus();
}
$("open-command").onclick = openCommands;
$("command-search").oninput = renderCommands;
$("command-search").onkeydown = (e) => {
  if (["ArrowDown", "ArrowUp"].includes(e.key)) {
    e.preventDefault();
    if (commands.length)
      commandIndex =
        (commandIndex + (e.key === "ArrowDown" ? 1 : -1) + commands.length) %
        commands.length;
    highlightCommand();
  } else if (e.key === "Enter") {
    e.preventDefault();
    runCommand(commandIndex);
  }
};
document.addEventListener("keydown", (e) => {
  const editing =
    e.target.matches("input,textarea,select") || e.target.isContentEditable;
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    if ($("command-dialog").open) $("command-dialog").close();
    else if (!document.querySelector("dialog[open]")) openCommands();
  }
  if (
    e.key === "/" &&
    !editing &&
    !e.ctrlKey &&
    !e.metaKey &&
    !document.querySelector("dialog[open]") &&
    !$("projects").hidden
  ) {
    e.preventDefault();
    $("project-search").focus();
  }
  if (e.key === "Escape") closeMenu();
});

async function api(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 190000);
  try {
    const response = await fetch(path, {
      cache: "no-store",
      ...options,
      signal: controller.signal,
    });
    let result;
    try {
      result = await response.json();
    } catch {
      throw Error(
        "The server returned an unreadable response. Please try again.",
      );
    }
    if (!response.ok)
      throw Error(
        typeof result.detail === "string"
          ? result.detail
          : "The request could not be completed.",
      );
    return result;
  } catch (e) {
    if (e.name === "AbortError")
      throw Error("The answer took too long. You can retry your question.");
    throw e;
  } finally {
    clearTimeout(timeout);
  }
}
function message(role, text) {
  const item = node("article", undefined, "message " + role);
  item.append(
    node("span", role === "user" ? "YOU" : "AI HIMANSHU", "message-name"),
    node("div", text, "answer"),
  );
  $("messages").append(item);
  return item;
}
function sourceBlock(s) {
  const block = node("div", undefined, "source");
  block.append(
    node("strong", `[${s.citation}] ${s.title}`),
    node("p", s.body),
    node("small", [s.source, s.updated].filter(Boolean).join(" · ")),
  );
  return block;
}
function openSource(s) {
  $("source-title").textContent = `[${s.citation}] ${s.title}`;
  $("source-content").replaceChildren(sourceBlock(s));
  showDialog("source-dialog");
}
function citations(answer, items) {
  const byId = new Map(items.map((s) => [s.citation, s]));
  const walker = document.createTreeWalker(answer, NodeFilter.SHOW_TEXT);
  const texts = [];
  let current;
  while ((current = walker.nextNode()))
    if (!current.parentElement.closest("code,pre,button")) texts.push(current);
  texts.forEach((t) => {
    const parts = [...t.textContent.matchAll(/\[(S\d+)\]/g)];
    if (!parts.some((m) => byId.has(m[1]))) return;
    const fragment = document.createDocumentFragment();
    let start = 0;
    for (const m of parts) {
      fragment.append(
        document.createTextNode(t.textContent.slice(start, m.index)),
      );
      const source = byId.get(m[1]);
      if (source) {
        const b = node("button", m[0], "citation");
        b.type = "button";
        b.setAttribute("aria-label", `Open source ${m[1]}: ${source.title}`);
        b.onclick = () => openSource(source);
        fragment.append(b);
      } else fragment.append(document.createTextNode(m[0]));
      start = m.index + m[0].length;
    }
    fragment.append(document.createTextNode(t.textContent.slice(start)));
    t.replaceWith(fragment);
  });
}
function sources(parent, items = []) {
  if (!items.length) return;
  const details = node("details", undefined, "sources");
  details.open = display.sources;
  details.append(
    node(
      "summary",
      `${items.length} source${items.length === 1 ? "" : "s"} behind this answer`,
    ),
  );
  for (const s of items) {
    const block = sourceBlock(s),
      open = node("button", "Open evidence panel", "source-open");
    open.type = "button";
    open.onclick = () => openSource(s);
    block.append(open);
    details.append(block);
  }
  parent.append(details);
}
function setBusy(value) {
  busy = value;
  $("send").disabled = value;
  $("new-chat").disabled = value;
  $("send").setAttribute(
    "aria-label",
    value ? "Waiting for answer" : "Send question",
  );
  $("chat-form").setAttribute("aria-busy", String(value));
}
async function send(question, retryPayload) {
  if (busy) return;
  setBusy(true);
  notice("");
  $("chat-welcome").hidden = true;
  const payload = retryPayload || {
    question,
    mode: "recruiter",
    history: history
      .slice(-6)
      .map((m) => ({ ...m, content: m.content.slice(0, 3000) })),
  };
  message("user", question);
  transcript.push({ role: "You", content: question });
  $("export-chat").disabled = false;
  const response = message(
    "assistant",
    config.ai_enabled
      ? "Reading the relevant sources…"
      : "Looking up reviewed evidence…",
  );
  response.classList.add("pending");
  const progress = setTimeout(() => {
    response.querySelector(".answer").textContent =
      "Still working through the context. You can write your next question while you wait.";
  }, 18000);
  response.scrollIntoView({ behavior: "smooth", block: "nearest" });
  try {
    const result = await api("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    clearTimeout(progress);
    response.classList.remove("pending");
    const answer = response.querySelector(".answer"),
      items = result.sources || [];
    let text;
    if (
      ["generated", "source_lookup"].includes(result.kind) &&
      typeof result.answer === "string"
    ) {
      text = result.answer;
      answer.classList.add("markdown");
      renderMarkdown(answer, text);
      citations(answer, items);
      response.querySelector(".message-name").textContent =
        result.kind === "source_lookup"
          ? "AI HIMANSHU · REVIEWED STATUS"
          : "AI HIMANSHU";
      history.push(
        { role: "user", content: question },
        { role: "assistant", content: text },
      );
      const actions = node("div", undefined, "answer-actions"),
        copy = node("button", undefined, "small-button");
      copy.type = "button";
      copy.append(icon("copy"), node("span", "Copy answer"));
      copy.onclick = async () => {
        try {
          await navigator.clipboard.writeText(text);
          toast("Answer copied.");
        } catch {
          toast("Copy was unavailable. Select the answer text to copy it.");
        }
      };
      actions.append(copy);
      response.append(actions);
    } else {
      text =
        "Here are the matching reviewed excerpts. This is an evidence lookup, not a generated AI answer.";
      answer.textContent = text;
    }
    sources(response, items);
    for (const warning of result.warnings || [])
      response.append(node("p", warning, "answer-warning"));
    transcript.push({
      role: "AI Himanshu",
      content: text,
      sources: items,
      warnings: result.warnings || [],
    });
  } catch (e) {
    clearTimeout(progress);
    response.classList.remove("pending");
    response.querySelector(".answer").textContent = e.message;
    restoreDraft($("question"), question);
    transcript.push({ role: "Request error", content: e.message });
    const retry = node("button", "Retry this question", "small-button");
    retry.type = "button";
    retry.onclick = () => {
      if (busy) return;
      if ($("question").value.trim() === question) $("question").value = "";
      retry.disabled = true;
      send(question, payload);
    };
    response.append(retry);
  } finally {
    clearTimeout(progress);
    setBusy(false);
    response.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}
$("chat-form").onsubmit = (e) => {
  e.preventDefault();
  if (busy) return;
  let question;
  try {
    question = takeDraft($("question"));
  } catch (e) {
    notice(e.message);
    return;
  }
  send(question);
};
$("question").onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    if (!busy) $("chat-form").requestSubmit();
  }
};
$("new-chat").onclick = () => {
  if (busy) return;
  history = [];
  transcript = [];
  $("messages").replaceChildren();
  $("chat-welcome").hidden = false;
  $("export-chat").disabled = true;
  notice("");
  $("question").focus();
};
$("export-chat").onclick = () => {
  const text =
    "# AI Himanshu conversation\n\nAn AI assistant, not Himanshu himself. Verify claims against the sources.\n\n" +
    transcript
      .map(
        (m) =>
          `## ${m.role}\n\n${m.content}\n\n` +
          (m.sources || [])
            .map(
              (s) =>
                `### [${s.citation}] ${s.title}\n\n${s.body}\n\n${[s.source, s.updated].filter(Boolean).join(" · ")}\n`,
            )
            .join("\n") +
          (m.warnings || []).map((w) => `Note: ${w}`).join("\n"),
      )
      .join("\n");
  const blob = new Blob([text], { type: "text/markdown;charset=utf-8" }),
    url = URL.createObjectURL(blob),
    link = node("a");
  link.href = url;
  link.download = "AI_Himanshu_Conversation.md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
async function connect() {
  try {
    config = await api("/api/config");
    $("studio-link").hidden = config.mode !== "private";
    const local = config.provider === "ollama";
    $("connection-status").textContent = config.ai_enabled
      ? local
        ? "Local AI · Ollama"
        : config.provider === "cloudflare"
          ? "Hosted AI · Cloudflare"
          : "AI · Source-grounded"
      : "Evidence lookup · No model calls";
    $("chat-disclosure").textContent =
      "An AI assistant, not Himanshu himself. Verify important claims against sources. " +
      (local
        ? "Local chat requests are processed on the machine running this app."
        : config.provider === "cloudflare"
          ? "Chat sends your question and selected public context to Cloudflare."
          : "Chat uses the configured model provider.") +
      " Conversations are kept in this browser tab, not saved by this app.";
    if (local && config.ai_enabled && config.local_status?.ready === false)
      $("connection-status").textContent =
        "Local model unavailable · Open Ollama";
  } catch {
    $("connection-status").textContent = "Chat connection unavailable";
  }
}

$("start-exploring").addEventListener("click", (e) => {
  e.preventDefault();
  const reduced =
    display.motion === "reduced" ||
    matchMedia("(prefers-reduced-motion: reduce)").matches;
  $("selected-work").scrollIntoView({
    behavior: reduced ? "instant" : "smooth",
    block: "start",
  });
  $("focus-controls").querySelector("button").focus({ preventScroll: true });
});
// A small number of purpose-driven interactions, with no new stored visitor data.
let workFocus = "All",
  spotlightIndex = 0,
  spotlightField = "summary";
const spotlightIds = ["ai-himanshu", "uxlens", "pricing-monitor"];
function tabsKeyboard(container, select) {
  const buttons = [...container.querySelectorAll('[role="tab"]')];
  container.addEventListener("keydown", (e) => {
    const i = buttons.indexOf(document.activeElement);
    if (i < 0) return;
    let next;
    if (e.key === "ArrowRight") next = (i + 1) % buttons.length;
    if (e.key === "ArrowLeft") next = (i - 1 + buttons.length) % buttons.length;
    if (e.key === "Home") next = 0;
    if (e.key === "End") next = buttons.length - 1;
    if (next === undefined) return;
    e.preventDefault();
    buttons[next].focus();
    select(buttons[next]);
  });
}
function selectDetail(field) {
  document.querySelectorAll("[data-detail]").forEach((b) => {
    const selected = b.dataset.detail === field;
    b.setAttribute("aria-selected", String(selected));
    b.tabIndex = selected ? 0 : -1;
    $("detail-panel-" + b.dataset.detail).hidden = !selected;
  });
}
document
  .querySelectorAll("[data-detail]")
  .forEach((b) => (b.onclick = () => selectDetail(b.dataset.detail)));
tabsKeyboard($("detail-tabs"), (b) => selectDetail(b.dataset.detail));
function renderSpotlight(announce = false) {
  if (!portfolio) return;
  const p = portfolio.projects.find(
    (p) => p.id === spotlightIds[spotlightIndex],
  );
  $("spotlight-title").textContent = p.title;
  $("spotlight-count").textContent =
    `${String(spotlightIndex + 1).padStart(2, "0")} / 03`;
  $("spotlight-kind").textContent = p.kind;
  $("spotlight-status").textContent = p.status;
  $("spotlight-stage-label").textContent = p.area.toUpperCase();
  $("spotlight-symbol").replaceChildren(icon(projectIcon(p)));
  document.querySelector(".work-spotlight").dataset.discipline =
    projectClass(p);
  document.querySelector(".stage-caption").textContent = [
    "QUESTION → EVIDENCE → CLARITY",
    "INTERFACE PROBLEM → HCI GUIDANCE → REVIEW",
    "EXTERNAL PRICES → REFERENCE MATCH → DELIVERY",
  ][spotlightIndex];
  $("spotlight-copy").textContent = p[spotlightField];
  $("spotlight-panel").setAttribute(
    "aria-labelledby",
    "spotlight-tab-" + spotlightField,
  );
  document.querySelectorAll("[data-story]").forEach((b) => {
    const selected = b.dataset.story === spotlightField;
    b.setAttribute("aria-selected", String(selected));
    b.tabIndex = selected ? 0 : -1;
  });
  if (announce)
    $("spotlight-announcement").textContent =
      `Featured project ${spotlightIndex + 1} of 3: ${p.title}. ${p.status}.`;
}
document.querySelectorAll("[data-story]").forEach(
  (b) =>
    (b.onclick = () => {
      spotlightField = b.dataset.story;
      renderSpotlight();
    }),
);
tabsKeyboard($("spotlight-tabs"), (b) => {
  spotlightField = b.dataset.story;
  renderSpotlight();
});
for (const [id, step] of [
  ["spotlight-prev", -1],
  ["spotlight-next", 1],
])
  $(id).onclick = () => {
    spotlightIndex =
      (spotlightIndex + step + spotlightIds.length) % spotlightIds.length;
    spotlightField = "summary";
    renderSpotlight(true);
  };
$("spotlight-open").onclick = () => {
  if (portfolio)
    openProject(
      portfolio.projects.find((p) => p.id === spotlightIds[spotlightIndex]),
    );
};
function renderFocusedProjects() {
  if (!portfolio) return;
  const projects = featuredForFocus(portfolio.projects, workFocus);
  $("featured-projects").replaceChildren(...projects.map(projectCard));
  $("focus-description").textContent =
    workFocus === "All"
      ? "Four starting points across the work. Every case study includes its current scope."
      : `${projects.length} starting points in ${workFocus.toLowerCase()}. Explore a case study for the approach, results and limitations.`;
  $("focus-explore").firstChild.textContent =
    workFocus === "All"
      ? "Explore all projects "
      : `All ${workFocus.toLowerCase()} projects `;
}
document.querySelectorAll("[data-focus]").forEach(
  (b) =>
    (b.onclick = () => {
      workFocus = b.dataset.focus;
      document
        .querySelectorAll("[data-focus]")
        .forEach((n) => n.setAttribute("aria-pressed", String(n === b)));
      renderFocusedProjects();
    }),
);
$("focus-explore").addEventListener("click", () => {
  resetFilters();
  area = workFocus;
  document
    .querySelectorAll("[data-filter]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.filter === area)),
    );
  renderProjects();
});
for (const [id, direction] of [
  ["previous-project", -1],
  ["next-project", 1],
])
  $(id).onclick = () => {
    const p = adjacentProject(
      portfolio.projects,
      selectedProject.id,
      direction,
    );
    if (p) {
      openProject(p);
      $("project-dialog").scrollTop = 0;
      $("detail-title").focus({ preventScroll: true });
    }
  };
$("share-project").onclick = async () => {
  if (!selectedProject) return;
  const url = new URL(location.href);
  url.hash = `projects/${encodeURIComponent(selectedProject.id)}`;
  try {
    await navigator.clipboard.writeText(url.href);
    toast("Project link copied. It opens this case study directly.");
  } catch {
    toast(
      "Clipboard unavailable. You can copy this project’s URL from your address bar.",
    );
  }
};
let scrollFrame = false;
window.addEventListener(
  "scroll",
  () => {
    if (scrollFrame) return;
    scrollFrame = true;
    requestAnimationFrame(() => {
      $("back-top").hidden = window.scrollY < 700;
      scrollFrame = false;
    });
  },
  { passive: true },
);
$("back-top").onclick = () => {
  const reduced =
    display.motion === "reduced" ||
    matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top: 0, behavior: reduced ? "instant" : "smooth" });
  document
    .querySelector(".page:not([hidden]) h1")
    ?.focus({ preventScroll: true });
};
document.querySelectorAll(".page h1").forEach((h) => (h.tabIndex = -1));
route();
api("/static/portfolio.json")
  .then((p) => {
    portfolio = p;
    saved = validSaved(readStorage(SAVED_KEY, []), p.projects);
    $("project-total").textContent = p.projects.length;
    $("discipline-total").textContent = new Set(
      p.projects.map((p) => p.area),
    ).size;
    $("all-count").textContent = p.projects.length;
    $("project-provenance").textContent = p.provenance;
    renderAllProjects();
    renderResume();
    renderSpotlight();
    route();
  })
  .catch((e) => notice("Portfolio content could not load. " + e.message));
connect();
