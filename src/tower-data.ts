// Tower data and reach: no three.js, so Node can test it.
import type { Point } from './world.ts';
import { safeHref } from './project-data.ts';
export { safeHref };

/** Where the board stands, at the foot of the tower. */
export const TOWER_AT: Point = [-1.5, -30];
const REACH = 2.4;

export const EMAIL = 'leonjob13@gmail.com';

export interface ContactLink { label: string; href: string; copy?: boolean }

/** Links shown in the tower. Only web addresses and the mail address are allowed. */
export const CONTACT_LINKS: ContactLink[] = [
  { label: 'Correo', href: `mailto:${EMAIL}`, copy: true },
  { label: 'LinkedIn', href: 'https://www.linkedin.com/in/leoncantillo/' },
  { label: 'GitHub', href: 'https://github.com/leoncantillo/' },
  { label: 'GitHub (cuenta secundaria)', href: 'https://github.com/ldcantillom/' },
  { label: 'Curriculum', href: 'https://cvmaker-web-ig7f.onrender.com/#/p/leon-cantillo' },
];

export function nearTower(x: number, z: number): boolean {
  return Math.hypot(x - TOWER_AT[0], z - TOWER_AT[1]) < REACH;
}

