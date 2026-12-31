// Project types, parsing and links. No data imports, so Node can test it.
export const API_URL = 'https://portfolio-api-e7k1.onrender.com/api/projects';
/** Relative media paths (projects/…) belong to the portfolio site. */
export const MEDIA_BASE = 'https://leoncantillo.github.io/portfolio/';

export interface Media { src: string; alt?: string; type?: string }
export interface Project {
  slug: string;
  title: string;
  brief_description: string;
  complete_description: string;
  role: string;
  architecture: string;
  impact: string;
  completed_at: string;
  featured: Media;
  gallery: Media[];
  tech: { label: string }[];
  links: { label?: string; url?: string }[];
  challenges: string[];
  learnings: string[];
}

const isObject = (value: unknown): value is Record<string, unknown> => value !== null && typeof value === 'object';
const isText = (value: unknown) => typeof value === 'string';

/** Keeps only what the workshop shows; anything malformed is dropped rather than rendered. */
export function parseProjects(body: unknown): Project[] {
  const list = isObject(body) && Array.isArray(body.projects) ? body.projects : [];
  return list.filter((item): item is Project => isObject(item)
    && ['slug', 'title', 'completed_at'].every((key) => isText(item[key]))
    && isObject(item.featured) && isText(item.featured.src)
    && Array.isArray(item.gallery) && item.gallery.every((media) => isObject(media) && isText(media.src))
    && Array.isArray(item.tech) && Array.isArray(item.links)
    && Array.isArray(item.challenges) && Array.isArray(item.learnings));
}

/** Only web addresses become links: nothing else can run from a project sheet. */
export function safeHref(url: string | undefined): string | null {
  if (!url) return null;
  try {
    const parsed = new URL(url);
    return parsed.protocol === 'https:' || parsed.protocol === 'http:' ? parsed.href : null;
  } catch {
    return null;
  }
}
