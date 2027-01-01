# León's Village

Portafolio 3D explorable de León Cantillo. Estado: la **plaza** tiene su estilo en revisión; la **cueva** tiene su modelo en revisión; las demás zonas siguen en blockout.

```bash
npm install
npm run dev     # http://localhost:5173/portfolio-3d/
npm test        # geometría del mapa: caminos, zonas y límites
npm run build
```

Controles: WASD o flechas, Shift para correr, Q/E o arrastrar para girar la cámara. En pantallas táctiles: joystick (a fondo corre), arrastrar para girar y pellizcar para acercar. En escritorio, rueda o `+`/`-` para el zoom. El minimapa (o `M`) se amplía para marcar un destino.

Parámetros para revisar: `?x=31&z=-2` (aparecer en un punto), `?yaw=1.5` (cámara), `?hour=18.5` (hora del día; por defecto, la hora local del visitante), `?webgpu` (probar WebGPU; por defecto WebGL2).

Entrada: pantalla de carga (`src/boot.ts`) y un círculo que se abre al empezar (`src/intro.ts`). `?skip` la omite; `?explore`, `?x=`, `?walk` y `?zoom` también.

Modo explorador: `?explore` abre una cámara libre para revisar el terreno sin mover a León. WASD vuela, E/Q sube y baja, Shift acelera, arrastrar mira y la rueda avanza; en el celular, joystick, ▲▼ y pellizcar. El panel salta a cada zona, muestra las colisiones, da las coordenadas del punto central, copia el enlace de la vista y deja a León en ese punto. `?explore=x,y,z,tx,ty,tz` abre una vista concreta. El sitio no lo enlaza, pero no es secreto: solo permite mirar. Desde la consola: `explorer.look(x, y, z, tx, ty, tz)` y `explorer.solids(true)`.

- `src/explore.ts`: modo explorador. `src/world.ts`: mapa (zonas, caminos, río, límites). `src/scenery.ts`: terreno y volúmenes. `src/layout.ts` y `src/plaza.ts`: objetos de la plaza. `src/toon.ts`, `src/grass.ts`, `src/environment.ts`: estilo, grama y luz. `src/leon.ts`: personaje. `src/cave.ts` y `src/cave-data.ts`: la cueva. `src/mountain.ts` y `src/mountain-scenery.ts`: la montaña, sus senderos y el río. `src/dock.ts`: el muelle.
- `assets-src/leon_fiel.blend`: fuente del modelo. `npm run model` genera `src/assets/leon.glb` y `plaza.glb` (necesita Blender).
- El repositorio es público, así que el modelo de León se puede descargar.
- Cada fusión a `main` publica el sitio en GitHub Pages (`.github/workflows/deploy.yml`).
