// The lake: about text and career timeline. No three.js, so Node can test it.
import type { Point } from './world.ts';
import type { Project } from './project-data.ts';

/** Where the lake board stands, on the land between the path and the water. */
export const LAKE_BOARD_AT: Point = [-8, 20];
const REACH = 2.4;
export function nearLakeBoard(x: number, z: number): boolean {
  return Math.hypot(x - LAKE_BOARD_AT[0], z - LAKE_BOARD_AT[1]) < REACH;
}

/** Years of training and practice, counted as the portfolio site does. */
export function yearsOfPractice(year: number): number {
  return year - 2022 - 1;
}

/** Projects as a timeline, oldest first. Dates are YYYY-MM; malformed dates are left out. */
export function timeline(projects: Project[]) {
  return projects
    .filter((project) => /^\d{4}-\d{2}$/.test(project.completed_at))
    .slice()
    .sort((a, b) => a.completed_at.localeCompare(b.completed_at))
    .map((project) => ({ date: project.completed_at, title: project.title, role: project.role }));
}
