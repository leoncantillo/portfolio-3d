// Skill groups from the portfolio API: parsing only, no data imports, so Node can test it.
import { MONITOR_SPOTS } from './cave-data.ts';
export const SKILLS_URL = 'https://portfolio-api-e7k1.onrender.com/api/skills';

export interface SkillGroup { title: string; modifier: string; skills: { label: string }[] }

const isObject = (value: unknown): value is Record<string, unknown> => value !== null && typeof value === 'object';

/** Keeps only groups with a title and labelled skills; anything malformed is dropped. */
export function parseSkills(body: unknown): SkillGroup[] {
  const list = isObject(body) && Array.isArray(body.skills) ? body.skills : [];
  return list
    .filter((group): group is Record<string, unknown> => isObject(group) && typeof group.title === 'string')
    .map((group) => ({
      title: group.title as string,
      modifier: typeof group.modifier === 'string' ? group.modifier : '',
      skills: (Array.isArray(group.skills) ? group.skills : [])
        .filter((skill): skill is { label: string } => isObject(skill) && typeof skill.label === 'string'),
    }))
    .filter((group) => group.skills.length > 0);
}

/** Where to stand for each group: in front of the cave's monitors. */
export const CAVE_STACKS = MONITOR_SPOTS;
const REACH = 1.5;

/** Nearest monitor within reach of (x, z), or null. */
export function nearStack(x: number, z: number): number | null {
  let best: number | null = null;
  let bestDistance = REACH;
  CAVE_STACKS.forEach(([sx, sz], index) => {
    const distance = Math.hypot(x - sx, z - sz);
    if (distance < bestDistance) { bestDistance = distance; best = index; }
  });
  return best;
}
