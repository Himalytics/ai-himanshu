import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import test from 'node:test';

test('the public package contains exactly the approved files from the main project', async () => {
  const output = new URL('../public/', import.meta.url);
  const source = new URL('../../static/', import.meta.url);
  const entries = await readdir(output);
  assert.deepEqual(entries.sort(), ['_headers', 'index.html', 'static']);
  const names = await readdir(new URL('static/', output));
  assert.deepEqual(names.sort(), [
    'Himanshu_Jadaun_Resume.pdf', 'app.js', 'chat-state.js', 'favicon.svg',
    'markdown.js', 'portfolio.json', 'style.css', 'theme.js', 'ui-state.js',
  ]);
  for (const name of names) {
    assert.deepEqual(await readFile(new URL('static/' + name, output)), await readFile(new URL(name, source)));
  }
  assert.deepEqual(await readFile(new URL('index.html', output)), await readFile(new URL('index.html', source)));
});

