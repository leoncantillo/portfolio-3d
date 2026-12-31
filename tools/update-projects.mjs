// Refreshes the projects snapshot from the public API: node tools/update-projects.mjs
import { writeFile } from 'node:fs/promises';

const API_URL = 'https://portfolio-api-e7k1.onrender.com/api/projects';
const response = await fetch(API_URL, { signal: AbortSignal.timeout(90_000) });
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const { projects } = await response.json();
if (!Array.isArray(projects) || projects.length === 0) throw new Error('The API returned no projects');
await writeFile(new URL('../src/data/projects.json', import.meta.url), `${JSON.stringify({ projects }, null, 2)}\n`);
console.log(`${projects.length} projects written to src/data/projects.json`);
