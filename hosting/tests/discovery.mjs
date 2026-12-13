import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import {
  parseRoute,
  featuredForFocus,
  adjacentProject,
} from "../../static/ui-state.js";
const p = JSON.parse(
  await readFile(new URL("../../static/portfolio.json", import.meta.url)),
);
test("only reviewed project IDs open a case study through a hash route", () => {
  const route = parseRoute("#projects/uxlens", p.projects);
  assert.equal(route.page, "projects");
  assert.equal(route.project.id, "uxlens");
  for (const hash of [
    "#projects/unknown",
    "#projects/<script>",
    "#projects/uxlens/extra",
    "#ask/uxlens",
  ])
    assert.equal(parseRoute(hash, p.projects).project, null);
  assert.equal(parseRoute("#unknown", p.projects).page, "about");
});
test("home work focus curates at most four relevant projects without altering their evidence", () => {
  const before = JSON.stringify(p.projects);
  assert.equal(featuredForFocus(p.projects).length, 4);
  for (const area of new Set(p.projects.map((x) => x.area))) {
    const selected = featuredForFocus(p.projects, area);
    assert.ok(selected.length > 0 && selected.length <= 4);
    assert.ok(selected.every((x) => x.area === area && p.projects.includes(x)));
  }
  assert.deepEqual(featuredForFocus(p.projects, "Unknown"), []);
  assert.equal(JSON.stringify(p.projects), before);
});
test("case-study navigation wraps predictably across reviewed projects", () => {
  assert.equal(
    adjacentProject(p.projects, p.projects[0].id, -1),
    p.projects.at(-1),
  );
  assert.equal(
    adjacentProject(p.projects, p.projects.at(-1).id, 1),
    p.projects[0],
  );
  assert.equal(adjacentProject(p.projects, "unknown", 1), null);
  assert.equal(adjacentProject([], "unknown", 1), null);
});
