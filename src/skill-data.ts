// Skill groups from the portfolio API: parsing only, no data imports, so Node can test it.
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
