import { copyFile, lstat, mkdir, rm, writeFile } from 'node:fs/promises';

const source = new URL('../static/', import.meta.url);
const output = new URL('./public/', import.meta.url);

// These are the only project files that can enter the static asset directory.
const assets = new Map([
  ['index.html', 'index.html'],
  ['app.js', 'static/app.js'],
  ['chat-state.js', 'static/chat-state.js'],
  ['theme.js', 'static/theme.js'],
  ['ui-state.js', 'static/ui-state.js'],
  ['markdown.js', 'static/markdown.js'],
  ['style.css', 'static/style.css'],
  ['portfolio.json', 'static/portfolio.json'],
  ['Himanshu_Jadaun_Resume.pdf', 'static/Himanshu_Jadaun_Resume.pdf'],
  ['favicon.svg', 'static/favicon.svg'],
]);

if (!(await lstat(new URL('../static', import.meta.url))).isDirectory()) {
  throw new Error('Expected a real static/ source directory.');
}
for (const name of assets.keys()) {
  if (!(await lstat(new URL(name, source))).isFile()) {
    throw new Error(`Expected a regular public asset: ${name}`);
  }
}
await rm(output, { recursive: true, force: true });
await mkdir(new URL('static/', output), { recursive: true });
for (const [name, destination] of assets) {
  await copyFile(new URL(name, source), new URL(destination, output));
}

await writeFile(new URL('_headers', output), `/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: same-origin
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'
`);
console.log(`Built ${assets.size} allowlisted public assets.`);

