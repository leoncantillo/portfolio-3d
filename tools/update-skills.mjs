// Refreshes the skills snapshot from the public API: node tools/update-skills.mjs
import { writeFile } from 'node:fs/promises';

const API_URL = 'https://portfolio-api-e7k1.onrender.com/api/skills';
const response = await fetch(API_URL, { signal: AbortSignal.timeout(90_000) });
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const { skills } = await response.json();
if (!Array.isArray(skills) || skills.length === 0) throw new Error('The API returned no skills');
await writeFile(new URL('../src/data/skills.json', import.meta.url), `${JSON.stringify({ skills }, null, 2)}\n`);
console.log(`${skills.length} groups written to src/data/skills.json`);
