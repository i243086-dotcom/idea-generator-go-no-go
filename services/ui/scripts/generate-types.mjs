import { compileFromFile } from 'json-schema-to-typescript';
import { mkdir, writeFile } from 'node:fs/promises';
const names = ['StudentProfile', 'ProfileUpdate', 'ValidateInput', 'RunStart', 'RunRecord', 'VerdictResult', 'RunEvent', 'LoginResponse', 'SearchResponse', 'DiscoverResponse'];
await mkdir(new URL('../src/generated/', import.meta.url), { recursive: true });
for (const name of names) {
  const input = new URL(`../../../schemas/json/${name}.json`, import.meta.url);
  const ts = await compileFromFile(input.pathname.replace(/^\/([A-Za-z]:)/, '$1'), { bannerComment: '/* Generated from canonical schemas/json; run npm run generate:types. */' });
  await writeFile(new URL(`../src/generated/${name}.ts`, import.meta.url), ts);
}
console.log('TypeScript types generated from canonical JSON Schemas');
