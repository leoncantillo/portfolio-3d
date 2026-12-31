// Projects from the portfolio API, with a snapshot in the repo so the workshop opens at once.
import snapshot from './data/projects.json';
import { API_URL, parseProjects, type Project } from './project-data.ts';

export { MEDIA_BASE, safeHref, type Media, type Project } from './project-data.ts';
const TIMEOUT_MS = 4000;

/** The snapshot, at once: the workshop never waits for the API. */
export function snapshotProjects(): Project[] {
  return parseProjects(snapshot);
}

/** Fetches the live list in the background; calls onLive only if it answers in time and is valid. */
export function refreshProjects(onLive: (projects: Project[]) => void, fetcher: typeof fetch = fetch) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  fetcher(API_URL, { signal: controller.signal })
    .then((response) => response.json())
    .then((body) => {
      const live = parseProjects(body);
      if (live.length > 0) onLive(live);
    })
    .catch(() => {
      // Offline, asleep or blocked: the snapshot stays.
    })
    .finally(() => clearTimeout(timer));
}
