// Contact data and reach: no three.js, so Node can test it.
import { CV_URL } from './site-links.ts';
import type { Point } from './world.ts';
import { safeHref } from './project-data.ts';
export { safeHref };

/** Where the board stands, at the end of the dock, where the boats arrive. */
export const CONTACT_AT: Point = [2.2, 43.5];
const REACH = 2.4;

export const EMAIL = 'leonjob13@gmail.com';

import type { Key } from './i18n.ts';

export interface ContactLink { labelKey: Key; href: string; copy?: boolean }

/** Links shown at the dock. Only web addresses and the mail address are allowed. */
export const CONTACT_LINKS: ContactLink[] = [
  { labelKey: 'contact.mail', href: `mailto:${EMAIL}`, copy: true },
  { labelKey: 'contact.linkedin', href: 'https://www.linkedin.com/in/leoncantillo/' },
  { labelKey: 'contact.github', href: 'https://github.com/leoncantillo/' },
  { labelKey: 'contact.github2', href: 'https://github.com/ldcantillom/' },
  { labelKey: 'contact.cv', href: CV_URL },
];

export function nearContact(x: number, z: number): boolean {
  return Math.hypot(x - CONTACT_AT[0], z - CONTACT_AT[1]) < REACH;
}

