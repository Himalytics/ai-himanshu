import test from "node:test";
import assert from "node:assert/strict";
import worker, { retrieve, credentialLookup } from "../src/worker.js";
import { takeDraft, restoreDraft } from "../../static/chat-state.js";
const request = (question, headers = {}) =>
  new Request("https://portfolio.example/api/chat", {
    method: "POST",
    headers: { "content-type": "application/json", ...headers },
    body: JSON.stringify({ question, mode: "represent" }),
  });
test("named project retrieval excludes unrelated projects", () => {
  for (const name of [
    "UXLens",
    "CarrierLens",
    "Wireless Entity Graph",
    "Genie",
  ]) {
    const results = retrieve("Describe " + name + " and its limitations.");
    assert.ok(results.length);
    assert.ok(
      results.every((x) => x.title.toLowerCase().includes(name.toLowerCase())),
    );
  }
});
test("credential lookup preserves evidence uncertainty and skips advice", () => {
  const result = credentialLookup("Which certifications has Himanshu earned?");
  assert.equal(result.kind, "source_lookup");
  assert.match(result.answer, /does not establish/);
  assert.ok(!result.answer.includes("AWS Solutions Architect"));
  assert.match(
    credentialLookup("Summarize his credential status.").answer,
    /Historical preparation/,
  );
  assert.equal(
    credentialLookup("Which certification should he prepare for?"),
    null,
  );
});
test("credential status never invokes AI", async () => {
  let called = false;
  const r = await worker.fetch(request("What certifications has he earned?"), {
    AI: {
      run() {
        called = true;
        throw Error();
      },
    },
  });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).kind, "source_lookup");
  assert.equal(called, false);
});
test("AI input is bounded, source scoped, and non-thinking", async () => {
  let call;
  const r = await worker.fetch(request("Explain UXLens retrieval results."), {
    AI: {
      async run(...args) {
        call = args;
        return { response: "UXLens reports 80% Top-1 on ten scenarios. [S1]" };
      },
    },
  });
  assert.equal((await r.json()).kind, "generated");
  assert.equal(call[1].max_tokens, 550);
  assert.equal(call[1].chat_template_kwargs.enable_thinking, false);
  assert.ok(call[1].messages[0].content.includes("not the human"));
  assert.ok(!call[1].messages[0].content.includes("CarrierLens"));
});
test("quota failure leaves labeled evidence available", async () => {
  const r = await worker.fetch(request("Describe UXLens."), {
    AI: {
      async run() {
        throw Error("quota");
      },
    },
  });
  const result = await r.json();
  assert.equal(result.kind, "evidence");
  assert.equal(result.answer, null);
  assert.ok(result.sources.length);
  assert.match(result.warnings[0], /free allowance/);
});
test("unknown topic does not call a model", async () => {
  let called = false;
  const r = await worker.fetch(request("xylophonic quasar"), {
    AI: {
      run() {
        called = true;
      },
    },
  });
  assert.equal((await r.json()).kind, "evidence");
  assert.equal(called, false);
});
test("private routes are unavailable", async () => {
  for (const path of [
    "/studio",
    "/studio/assets/app.js",
    "/api/export",
    "/api/records",
    "/api/import/pdf",
  ])
    assert.equal(
      (await worker.fetch(new Request("https://portfolio.example" + path), {}))
        .status,
      404,
    );
});
test("cross-origin, blank, and oversized inputs rejected", async () => {
  assert.equal(
    (
      await worker.fetch(
        request("UXLens", { origin: "https://other.example" }),
        {},
      )
    ).status,
    403,
  );
  assert.equal((await worker.fetch(request(" "), {})).status, 400);
  assert.equal((await worker.fetch(request("a".repeat(2001)), {})).status, 400);
  assert.equal(
    (await worker.fetch(request("a".repeat(17000)), {})).status,
    413,
  );
});
test("static requests use assets binding", async () => {
  const r = await worker.fetch(new Request("https://portfolio.example/"), {
    ASSETS: { fetch: async () => new Response("portfolio") },
  });
  assert.equal(await r.text(), "portfolio");
});
test("composer clears at submit and protects newer draft", () => {
  const input = { value: " Explain UXLens " };
  assert.equal(takeDraft(input), "Explain UXLens");
  assert.equal(input.value, "");
  input.value = "My next question";
  restoreDraft(input, "Explain UXLens");
  assert.equal(input.value, "My next question");
});
test("failure restores empty composer; blank input stays", () => {
  const input = { value: "" };
  restoreDraft(input, "Prior question");
  assert.equal(input.value, "Prior question");
  input.value = "  ";
  assert.throws(() => takeDraft(input));
  assert.equal(input.value, "  ");
});
