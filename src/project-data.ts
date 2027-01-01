// Project types, parsing and links. No data imports, so Node can test it.
export const API_URL = 'https://portfolio-api-e7k1.onrender.com/api/projects';
/** Relative media paths (projects/…) belong to the portfolio site. */
export const MEDIA_BASE = 'https://leoncantillo.github.io/portfolio/';

export interface Media { src: string; alt?: string; type?: string }
/** A project's text in another language; the last two lists follow the order of gallery and links. */
export interface ProjectText {
  title: string;
  brief_description: string;
  complete_description: string;
  role: string;
  architecture: string;
  impact: string;
  challenges: string[];
  learnings: string[];
  featured_alt: string;
  gallery_alts: string[];
  link_labels: string[];
}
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
  translations?: { en?: ProjectText };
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

const isTextList = (value: unknown) => Array.isArray(value) && value.every(isText);

/** The English text, or null when it is missing or incomplete. */
export function englishText({ translations }: Project): ProjectText | null {
  const en: unknown = isObject(translations) ? translations.en : null;
  return isObject(en)
    && ['title', 'brief_description', 'complete_description', 'role', 'architecture', 'impact', 'featured_alt'].every((key) => isText(en[key]))
    && ['challenges', 'learnings', 'gallery_alts', 'link_labels'].every((key) => isTextList(en[key]))
    ? en as unknown as ProjectText : null;
}

/** The project in the chosen language; it stays in Spanish when it has no translation. */
export function inLanguage(project: Project, language: 'es' | 'en'): Project {
  const text = language === 'en' ? englishText(project) : null;
  if (!text) return project;
  const { featured_alt, gallery_alts, link_labels, ...fields } = text;
  return {
    ...project,
    ...fields,
    featured: { ...project.featured, alt: featured_alt },
    gallery: project.gallery.map((media, i) => ({ ...media, alt: gallery_alts[i] ?? media.alt })),
    links: project.links.map((link, i) => ({ ...link, label: link_labels[i] ?? link.label })),
  };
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
