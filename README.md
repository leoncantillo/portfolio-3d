# León's Village

Portafolio 3D explorable de León Cantillo. Estado: la **plaza** tiene su estilo en revisión; las demás zonas siguen en blockout.

```bash
npm install
npm run dev     # http://localhost:5173/portfolio-3d/
npm test        # geometría del mapa: caminos, zonas y límites
npm run build
```

Controles: WASD o flechas, Shift para correr, Q/E o arrastrar para girar la cámara. En pantallas táctiles: joystick (a fondo corre), arrastrar para girar y pellizcar para acercar. En escritorio, rueda o `+`/`-` para el zoom. El minimapa (o `M`) se amplía para marcar un destino.

Parámetros para revisar: `?x=31&z=-2` (aparecer en un punto), `?yaw=1.5` (cámara), `?hour=18.5` (hora del día; por defecto, la hora local del visitante), `?webgpu` (probar WebGPU; por defecto WebGL2).

- `src/world.ts`: mapa (zonas, caminos, río, límites). `src/scenery.ts`: terreno y volúmenes. `src/layout.ts` y `src/plaza.ts`: objetos de la plaza. `src/toon.ts`, `src/grass.ts`, `src/environment.ts`: estilo, grama y luz. `src/leon.ts`: personaje.
- `assets-src/leon_fiel.blend`: fuente del modelo. `npm run model` genera `src/assets/leon.glb` y `plaza.glb` (necesita Blender).
- El repositorio es público, así que el modelo de León se puede descargar.
- Cada fusión a `main` publica el sitio en GitHub Pages (`.github/workflows/deploy.yml`).
