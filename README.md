# León's Village

Portafolio 3D explorable de León Cantillo. Estado: **blockout** (volúmenes provisionales para validar recorrido y escala).

```bash
npm install
npm run dev     # http://localhost:5173/portfolio-3d/
npm test        # geometría del mapa: caminos, zonas y límites
npm run build
```

Controles: WASD o flechas, Shift para correr, Q/E o arrastrar para girar la cámara.

Parámetros para revisar: `?x=31&z=-2` (aparecer en un punto), `?yaw=1.5` (cámara), `?webgl` (forzar WebGL2).

- `src/world.ts`: mapa (zonas, caminos, río, límites). `src/scenery.ts`: volúmenes. `src/leon.ts`: personaje.
- `assets-src/leon_fiel.blend`: fuente del modelo. `npm run model` genera `src/assets/leon.glb` (necesita Blender).
- El repositorio es público, así que el modelo de León se puede descargar.
- No publicar el sitio sin aprobación.
