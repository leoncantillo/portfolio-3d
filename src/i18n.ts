// Interface languages. Project text comes from the API, in both languages (see project-data.ts).
export type Language = 'es' | 'en';

export const STRINGS = {
  es: {
    'help.keys': 'WASD o flechas: caminar · Shift: correr · Q/E o arrastrar: mirar · Rueda o +/-: zoom · M: mapa · Enter: ver',
    'help.touch': 'Joystick: caminar (a fondo, correr) · Arrastra para mirar · Pellizca para acercar',
    'zone.default': 'Bosque',
    'zone.plaza': 'La plaza', 'zone.cave': 'La cueva', 'zone.workshop': 'El taller', 'zone.refuge': 'El refugio', 'zone.dock': 'El muelle',
    // One word each, for the signpost and the map board.
    'place.plaza': 'Plaza', 'place.cave': 'Cueva', 'place.workshop': 'Taller', 'place.refuge': 'Refugio', 'place.dock': 'Muelle',
    'map.here1': 'Usted', 'map.here2': 'está aquí', 'map.open': 'Abrir el mapa', 'map.close': 'Cerrar el mapa',
    'skills.title': 'Habilidades', 'skills.server': 'Servidor', 'skills.client': 'Cliente', 'skills.tools': 'Herramientas',
    'project.sheet': 'Ficha del proyecto', 'project.challenges': 'Retos', 'project.learnings': 'Aprendizajes',
    'project.language': '',
    'gallery.title': 'Galería del proyecto', 'gallery.previous': 'Imagen anterior', 'gallery.next': 'Imagen siguiente',
    'gallery.show': 'Mostrar imagen {number}', 'stick': 'Joystick para caminar',
    'loading': 'Cargando…',
    'intro.start': 'Empezar a explorar',
    'boot.subtitle': 'Portafolio de León Cantillo', 'boot.loading': 'Preparando el pueblo…',
    'boot.classic': 'Ver el portafolio clásico', 'boot.retry': 'Reintentar',
    'boot.failed': 'No se pudo cargar el pueblo', 'boot.failedDetail': 'Revisa tu conexión y vuelve a intentarlo, o visita el portafolio clásico.',
    'boot.nowebgl': 'Este navegador no puede mostrar el mundo 3D', 'boot.nowebglDetail': 'Necesita WebGL 2. Todo el contenido está en el portafolio clásico.',
    'prompt.project': 'Ver «{title}» (Enter)',
    'prompt.skills': 'Ver habilidades (Enter)', 'prompt.enter': 'Entrar (Enter)', 'prompt.leave': 'Salir de la cueva (Enter)', 'prompt.door': 'Abrir la puerta (Enter)',
    'prompt.contact': 'Ver contacto (Enter)',
    'prompt.about': 'Ver sobre mí (Enter)',
    'prompt.settings': 'Ajustes (Enter)',
    'close': 'Cerrar',
    'sign.contact': 'Contacto', 'sign.about': 'Sobre mí',
    'cave.notice': 'No desconectar.\nProbablemente\nestá funcionando.',
    'contact.title': 'Contacto', 'contact.copy': 'Copiar', 'contact.copied': '¡Copiado!',
    'contact.copyFailed': 'No se pudo: selecciona el correo',
    'contact.mail': 'Correo', 'contact.linkedin': 'LinkedIn', 'contact.github': 'GitHub',
    'contact.github2': 'GitHub (cuenta secundaria)', 'contact.cv': 'Curriculum',
    'about.title': 'Sobre mí',
    'about.text': 'Soy desarrollador backend con más de {years} años de formación y práctica: arquitectura, lógica de negocio, APIs REST y modelado de datos relacionales. También manejo React en el frontend cuando el proyecto lo requiere.',
    'about.timeline': 'Trayectoria', 'about.cv': 'Ver curriculum',
    'settings.title': 'Ajustes',
    'settings.language': 'Idioma',
    'settings.time': 'Hora del ambiente',
    'settings.timeAuto': 'Automática (hora actual)',
    'settings.timeManual': 'Manual',
    'settings.hour': 'Hora',
    'hint.settings': 'La configuración está en el kiosco del PC',
  },
  en: {
    'help.keys': 'WASD or arrows: walk · Shift: run · Q/E or drag: look around · Wheel or +/-: zoom · M: map · Enter: view',
    'help.touch': 'Joystick: walk (push fully to run) · Drag to look · Pinch to zoom',
    'zone.default': 'Forest',
    'zone.plaza': 'The plaza', 'zone.cave': 'The cave', 'zone.workshop': 'The workshop', 'zone.refuge': 'The refuge', 'zone.dock': 'The dock',
    'place.plaza': 'Plaza', 'place.cave': 'Cave', 'place.workshop': 'Workshop', 'place.refuge': 'Refuge', 'place.dock': 'Dock',
    'map.here1': 'You are', 'map.here2': 'here', 'map.open': 'Open the map', 'map.close': 'Close the map',
    'skills.title': 'Skills', 'skills.server': 'Server', 'skills.client': 'Client', 'skills.tools': 'Tools',
    'project.sheet': 'Project details', 'project.challenges': 'Challenges', 'project.learnings': 'Learnings',
    'project.language': 'Project details are written in Spanish.',
    'gallery.title': 'Project gallery', 'gallery.previous': 'Previous image', 'gallery.next': 'Next image',
    'gallery.show': 'Show image {number}', 'stick': 'Joystick to walk',
    'loading': 'Loading…',
    'intro.start': 'Start exploring',
    'boot.subtitle': 'León Cantillo’s portfolio', 'boot.loading': 'Getting the village ready…',
    'boot.classic': 'View the classic portfolio', 'boot.retry': 'Try again',
    'boot.failed': 'The village could not load', 'boot.failedDetail': 'Check your connection and try again, or visit the classic portfolio.',
    'boot.nowebgl': 'This browser cannot show the 3D world', 'boot.nowebglDetail': 'It needs WebGL 2. All the content is in the classic portfolio.',
    'prompt.project': 'View «{title}» (Enter)',
    'prompt.skills': 'View skills (Enter)', 'prompt.enter': 'Go inside (Enter)', 'prompt.leave': 'Leave the cave (Enter)', 'prompt.door': 'Open the door (Enter)',
    'prompt.contact': 'View contact (Enter)',
    'prompt.about': 'View about me (Enter)',
    'prompt.settings': 'Settings (Enter)',
    'close': 'Close',
    'sign.contact': 'Contact', 'sign.about': 'About me',
    'cave.notice': 'Do not unplug.\nIt is probably\nworking.',
    'contact.title': 'Contact', 'contact.copy': 'Copy', 'contact.copied': 'Copied!',
    'contact.copyFailed': 'Could not copy: select the address',
    'contact.mail': 'Email', 'contact.linkedin': 'LinkedIn', 'contact.github': 'GitHub',
    'contact.github2': 'GitHub (secondary account)', 'contact.cv': 'Resume',
    'about.title': 'About me',
    'about.text': 'I am a backend developer with more than {years} years of training and practice: architecture, business logic, REST APIs and relational data modelling. I also work with React on the frontend when a project needs it.',
    'about.timeline': 'Career timeline', 'about.cv': 'View resume',
    'settings.title': 'Settings',
    'settings.language': 'Language',
    'settings.time': 'Time of day',
    'settings.timeAuto': 'Automatic (current time)',
    'settings.timeManual': 'Manual',
    'settings.hour': 'Hour',
    'hint.settings': 'The settings are at the PC kiosk',
  },
} as const;

export type Key = keyof typeof STRINGS.es;

const KEY = 'village.settings';

export function readSettings(): { language: Language; hour: number | null } {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? '{}');
    return {
      language: saved.language === 'en' ? 'en' : saved.language === 'es' ? 'es' : navigator.language.startsWith('en') ? 'en' : 'es',
      hour: typeof saved.hour === 'number' && saved.hour >= 0 && saved.hour < 24 ? saved.hour : null,
    };
  } catch {
    return { language: 'es', hour: null };
  }
}

export function writeSettings(settings: { language: Language; hour: number | null }) {
  localStorage.setItem(KEY, JSON.stringify(settings));
}

let current: Language = readSettings().language;

export const language = () => current;
export function setLanguage(next: Language) { current = next; }

/** A string in the current language, with {name} placeholders filled in. */
export function t(key: Key, values: Record<string, string | number> = {}): string {
  const text: string = STRINGS[current][key] ?? STRINGS.es[key];
  return text.replace(/\{(\w+)\}/g, (_, name) => String(values[name] ?? `{${name}}`));
}

/** Name of a skill group: translated for the groups we know, as the API wrote it for any other. */
export function skillTitle({ modifier, title }: { modifier: string; title: string }): string {
  const key = `skills.${modifier}`;
  return modifier !== 'title' && key in STRINGS.es ? t(key as Key) : title;
}

/** Fills the static page text marked with data-i18n (and aria-label with data-i18n-label). */
export function translatePage() {
  document.documentElement.lang = current;
  document.querySelectorAll<HTMLElement>('[data-i18n]').forEach((element) => {
    element.textContent = t(element.dataset.i18n as Key);
  });
  document.querySelectorAll<HTMLElement>('[data-i18n-label]').forEach((element) => {
    element.setAttribute('aria-label', t(element.dataset.i18nLabel as Key));
  });
}
