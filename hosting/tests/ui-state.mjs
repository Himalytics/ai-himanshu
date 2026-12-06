import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  normalizeDisplay,
  projectGroup,
  filterProjects,
  toggleSelection,
  validSaved,
} from "../../static/ui-state.js";
const projects = JSON.parse(
  await readFile(
    new URL("../../static/portfolio.json", import.meta.url),
    "utf8",
  ),
).projects;

test("display preferences accept only supported values and never coerce strings to switches", () => {
  assert.deepEqual(normalizeDisplay(null), {
    theme: "dark",
    palette: "cyan",
    motion: "auto",
    layout: "grid",
    sources: false,
  });
  assert.deepEqual(
    normalizeDisplay({
      theme: "invalid",
      palette: "pink",
      motion: true,
      layout: "x",
      sources: "true",
    }),
    normalizeDisplay(),
  );
  assert.deepEqual(
    normalizeDisplay({
      theme: "system",
      palette: "violet",
      motion: "reduced",
      layout: "list",
      sources: true,
    }),
    {
      theme: "system",
      palette: "violet",
      motion: "reduced",
      layout: "list",
      sources: true,
    },
  );
});
test("combined project filters preserve project scope and sort without mutating source data", () => {
  const original = projects.map((p) => p.id);
  const matches = filterProjects(projects, {
    query: "python",
    area: "Applied AI",
    kind: "Personal",
    status: "delivered",
    sort: "name",
  });
  assert.ok(matches.length > 0);
  assert.ok(
    matches.every(
      (p) =>
        p.area === "Applied AI" &&
        p.kind === "Personal" &&
        projectGroup(p) === "delivered",
    ),
  );
  assert.deepEqual(
    matches.map((p) => p.title),
    matches.map((p) => p.title).toSorted((a, b) => a.localeCompare(b)),
  );
  assert.deepEqual(
    projects.map((p) => p.id),
    original,
  );
  assert.equal(
    filterProjects(projects, { query: "no such project" }).length,
    0,
  );
});
test("saved project filters cannot expose arbitrary stored content or unknown IDs", () => {
  const ids = validSaved(
    ["ai-himanshu", "ai-himanshu", "unknown", null, { id: "uxlens" }],
    projects,
  );
  assert.deepEqual(ids, ["ai-himanshu"]);
  assert.deepEqual(validSaved({ unexpected: true }, projects), []);
  assert.deepEqual(
    filterProjects(projects, { savedOnly: true, saved: ids }).map((p) => p.id),
    ids,
  );
});
test("comparison is capped at three projects and a selected project can always be removed", () => {
  let ids = [];
  for (const id of ["a", "b", "c", "d"]) ids = toggleSelection(ids, id);
  assert.deepEqual(ids, ["a", "b", "c"]);
  assert.deepEqual(toggleSelection(ids, "b"), ["a", "c"]);
  assert.deepEqual(toggleSelection(toggleSelection(ids, "b"), "d"), [
    "a",
    "c",
    "d",
  ]);
});
test("status filtering separates ongoing work from documented delivery and academic prototypes", () => {
  assert.equal(projectGroup({ status: "In progress" }), "progress");
  assert.equal(projectGroup({ status: "Hosted demo" }), "delivered");
  assert.equal(projectGroup({ status: "Academic prototype" }), "prototype");
});
