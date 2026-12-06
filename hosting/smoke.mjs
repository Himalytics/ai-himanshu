import assert from 'node:assert/strict';

const origin = new URL(process.argv[2] ?? 'https://ai-himanshu.himalytics.workers.dev');

async function request(path, options = {}) {
  const response = await fetch(new URL(path, origin), {
    ...options,
    signal: AbortSignal.timeout(60_000),
  });
  assert.equal(response.status, 200, `${path} returned HTTP ${response.status}`);
  return response;
}

const checks = {
  async homepage() {
    const response = await request('/');
    assert.match(response.headers.get('content-type') ?? '', /^text\/html\b/i);
    const html = await response.text();
    assert.match(html, /<title>Himanshu Jadaun/);
    assert.match(html, /src="\/static\/app\.js"/);
  },
  async resume() {
    const response = await request('/static/Himanshu_Jadaun_Resume.pdf');
    assert.match(response.headers.get('content-type') ?? '', /^application\/pdf\b/i);
    const pdf = Buffer.from(await response.arrayBuffer());
    assert.equal(pdf.subarray(0, 5).toString(), '%PDF-');
    assert.match(pdf.subarray(-1024).toString(), /%%EOF\s*$/);
  },
  async chat() {
    const response = await request('/api/chat', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ question: 'What retrieval approach did UXLens use?' }),
    });
    const result = await response.json();
    assert.equal(result.kind, 'generated', `Expected generated chat, received ${result.kind}`);
    assert.ok(typeof result.answer === 'string' && result.answer.trim(), 'Generated answer is empty');
    assert.ok(result.sources?.some(source => source.record_id === 'uxlens'), 'Missing UXLens source');
  },
};

for (const [name, check] of Object.entries(checks)) {
  try {
    await check();
    console.log(`PASS ${name}`);
  } catch (error) {
    console.error(`FAIL ${name}: ${error.message}${error.cause ? ` (${error.cause.message})` : ''}`);
    process.exitCode = 1;
  }
}
