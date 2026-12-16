# Dossiers Solidify · formato v1

Un dossier es la presentación de un producto o caso de éxito: un `index.html` con láminas de 1280 × 720 que
se ve igual en el sitio, en PDF y en el celular (en pantallas angostas las láminas se acomodan en una columna).

```
dossiers/
  _template/      plantilla base (no se publica)
  duit/           un dossier por producto o caso, con su slug como nombre de carpeta
    index.html
    dossier.css   copia exacta de la plantilla; no se edita
    fonts/        fuentes .woff2
    img/          capturas e imágenes
```

## Flujo

1. `npm run dossier:new -- mi-producto --name "Mi producto"` crea `dossiers/mi-producto/` desde la plantilla.
2. Edita `index.html`: metadatos, colores y láminas. Pon las capturas en `img/`. Ábrelo en el navegador
   para revisarlo y achica la ventana para ver la versión de celular.
3. `npm run dossier:pack -- dossiers/mi-producto` revisa el formato y genera en `dist-dossiers/`:
   - `mi-producto.zip`: lo que se sube en /admin.
   - `mi-producto/`: el contenido del ZIP (dossier, `dossier.pdf`, `cover.webp`, `thumbs/`, `manifest.json`).
   - `mi-producto-movil.jpg`: la página completa como se ve en un celular, para revisarla.

Si el comando reporta errores no genera nada. Los avisos no bloquean, pero revísalos.

Opciones de `dossier:pack`:

| Opción | Para qué |
| --- | --- |
| `--check` | Solo revisa; no genera archivos. |
| `--sync-css` | Reemplaza el `dossier.css` del dossier por el de la plantilla vigente. |
| `--out <carpeta>` | Carpeta de salida (por defecto `dist-dossiers/`). |

La carpeta puede estar en cualquier lado, por ejemplo dentro del repositorio del producto:
`npm run dossier:pack -- ../duit/docs/dossier`.

Necesita Edge o Chrome instalado. Si no los encuentra, indica la ruta con la variable `DOSSIER_BROWSER`.

## Reglas

### Metadatos

Van en el `<head>` y alimentan la galería del sitio:

| Meta | Obligatoria | Ejemplo |
| --- | --- | --- |
| `solidify:format` | sí | `1` |
| `solidify:slug` | sí | `duit` (minúsculas, números y guiones; es la URL) |
| `solidify:kind` | sí | `producto` o `caso` |
| `solidify:name` | sí | `Duit` |
| `solidify:tagline` | sí | `Cada entrada cuenta.` |
| `solidify:accent` | recomendada | `#713cf0` (color de la tarjeta en la galería) |
| `solidify:status` | recomendada | `Producto disponible` |
| `solidify:stack` | no | `Vue 3, TypeScript, FastAPI` (separado por comas) |
| `solidify:tags` | no | `Software empresarial, Pagos` |
| `solidify:audience` | no | `Gimnasios, estudios y centros deportivos` |

También se piden `<title>` y `<meta name="description">` (resumen al compartir el enlace).

### Láminas

- Cada lámina es un `<section class="slide" data-title="…">` hijo directo de `<body>`. `data-title` es el nombre
  que aparece en el índice del visor.
- La primera lámina es la portada: su imagen se usa como portada del producto en la galería.
- Nada se puede salir de los 1280 × 720 de la lámina ni del ancho de la pantalla en celular.
- Deja un espacio antes de cada `<br>` en los títulos: en celular el salto se oculta.

### Contenido permitido

- Solo HTML y CSS. **Sin JavaScript**: ni `<script>`, ni atributos `on…=`, ni `javascript:`. El sitio muestra el
  dossier en un marco que no ejecuta código.
- Sin `<iframe>`, `<object>`, `<embed>`, `<form>`, `<base>` ni `<meta http-equiv>`.
- Todo recurso es local y con ruta relativa: nada de fuentes de Google ni imágenes de otros sitios. Los enlaces
  `<a href="https://…">` sí se permiten.
- Archivos: `.html` (solo `index.html`), `.css`, `.woff2`, `.woff`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.svg`,
  `.gif`, `.avif`. Nombres en minúsculas, sin espacios.
- Máximo 8 MB por archivo y 40 MB por dossier.
- `manifest.json`, `dossier.pdf`, `cover.webp` y `thumbs/` están reservados para lo que genera el empaquetado.

## Identidad de cada producto

`dossier.css` no se edita. Lo propio de cada producto va en el `<style>` de su `index.html`, solo con variables:

```css
:root {
  --accent: #713cf0;     /* color principal */
  --accent-2: #a33cf3;   /* inicio del degradado */
  --accent-3: #405cff;   /* fin del degradado */
  --dark: #071127;       /* fondo de láminas oscuras */
  --font-display: "Manrope", sans-serif;
  --font-body: "Manrope", sans-serif;
  --display-weight: 800;
}
```

Para otra fuente, agrega su `@font-face` en ese mismo `<style>` con los archivos en `fonts/`.
Las fuentes de la plantilla (Inter y Space Grotesk) son las de Solidify.

## Componentes

| Clase | Uso |
| --- | --- |
| `slide--dark` | Lámina oscura (portada, cierre, secciones de impacto). |
| `slide--center` | Centra el contenido a lo alto. |
| `slide-footer` | Pie con texto a la izquierda y `<span class="num">` para el número de lámina. |
| `brand`, `brand--lg` | Logo + nombre + "by Solidify". |
| `eyebrow`, `lead`, `statement`, `grad-text`, `display`, `note` | Tipografía. |
| `note--corner` | Nota fija en la esquina inferior (en celular baja al final). |
| `split`, `split--even`, `split--text-wide`, `split--media-wide` | Texto + imagen a dos columnas. |
| `stack` | Columna con separación. |
| `grid grid--2` … `grid--5` | Rejilla de tarjetas. |
| `cols` | Columnas libres: `style="--cols: 1.6fr 1fr; --cols-mobile: 1fr 1fr"`. Un hijo con `wide` ocupa todo el ancho en celular. |
| `card` + `ico` | Tarjeta con ícono SVG. |
| `chips` / `chip` | Etiquetas. |
| `ul.points` | Lista con palomitas. |
| `shot` | Captura con barra de navegador; `style="--ratio: 660 / 440"` fija la proporción. |
| `shot img.crop` | Recorte de una captura 16:10: `style="--x: .185; --y: .19; --z: 1.25"` (desplazamiento y zoom). |
| `shot--plain`, `shot--tilt` | Captura sin barra / inclinada. |
| `shots` | Dos capturas encimadas en columna. |
| `phone`, `phones` | Capturas de celular con marco. |
| `steps` / `step` + `n` | Pasos numerados. |
| `table.matrix` con `yes`, `no`, `partial` | Tabla de permisos o comparación. |

`dossiers/_template/index.html` trae un ejemplo de cada tipo de lámina y `dossiers/duit/index.html` es un dossier completo.

## Cambios al formato

Si cambias `_template/dossier.css`, actualiza cada dossier con `npm run dossier:pack -- dossiers/<slug> --sync-css`
y revisa que siga sin errores. Un cambio que rompa dossiers existentes es un formato nuevo (`solidify:format` 2).
Las reglas de revisión están en `tools/dossier/lib/rules.mjs` y su copia del servidor en `api/app/dossier_package.py`:
si cambias una, cambia la otra.

## Publicación en el sitio

El servidor vuelve a revisar el ZIP al recibirlo: las mismas reglas de contenido, que el ZIP no tenga rutas peligrosas
(`../`, enlaces simbólicos, archivos cifrados), límites de tamaño, y que cada archivo coincida con la huella que
guardó `dossier:pack` en `manifest.json`. Si editas algo después de empaquetar, vuelve a correr el comando.

Cada carga crea una **versión nueva** (v1, v2…) sin publicar, con su propia carpeta. Desde ahí se puede revisar,
publicar, volver a publicar una versión anterior (restaurar) o borrarla. Subir el mismo contenido dos veces se rechaza.
Si existe un proyecto con el mismo slug, el dossier se liga a él automáticamente.

| Método y ruta | Para qué |
| --- | --- |
| `POST /api/admin/dossiers/upload` | Sube el ZIP (`file`, `note` opcional, `publish=true` para publicar de una vez). |
| `GET /api/admin/dossiers` | Dossiers con todas sus versiones. |
| `POST /api/admin/dossiers/{id}/publish` | Publica o restaura una versión (`{"version_id": …}`). |
| `POST /api/admin/dossiers/{id}/unpublish` | Lo retira de la galería. |
| `PATCH /api/admin/dossiers/{id}` | Proyecto ligado, destacado y orden. |
| `DELETE /api/admin/dossiers/{id}/versions/{version_id}` | Borra una versión (no la publicada). |
| `DELETE /api/admin/dossiers/{id}` | Borra el dossier con todas sus versiones. |
| `GET /api/dossiers?kind=producto` | Galería pública (solo publicados). |
| `GET /api/dossiers/{slug}` | Datos públicos de un dossier: URLs del HTML, PDF, portada y miniaturas. |

Los archivos se sirven en `/uploads/dossiers/…` con una política de seguridad que impide ejecutar código aunque
alguien abra el HTML directamente, y con caché permanente porque una versión nunca cambia.
