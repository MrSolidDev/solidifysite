# Solidify

Sitio público de Solidify construido con Vue 3, TypeScript, Vite y Vue Router.

## Rutas

- `/`: landing principal (productos desde la API; servicios y proceso desde `src/data/siteContent.ts`).
- `/projects`: catálogo de productos (API). Solo aparecen los publicados que ya tienen su dossier publicado.
- `/projects/:slug`: detalle de producto con su presentación (dossier) publicada.
- `/admin`: CMS de productos y dossiers.
- `/case-studies` y `/case-studies/:slug`: retiradas; redirigen a `/projects`.

## Dossiers

La presentación de cada producto o caso es un **dossier**: un HTML de láminas que se empaqueta con
`npm run dossier:pack` y se sube desde `/admin` → Dossiers. El formato, el flujo y las reglas están en
[`dossiers/README.md`](dossiers/README.md).

## Despliegue con Nginx

Vue Router usa history mode. Nginx debe devolver `index.html` para las rutas que no sean archivos físicos:

```nginx
location / {
    try_files $uri $uri/ /index.html;
}
```

Hay una configuración de referencia en `infra/nginx/solidify.conf.example`. Debe adaptarse al dominio, certificado y ubicación utilizados en el VPS.

El proxy Nginx del VPS y el Nginx del contenedor aceptan solicitudes de hasta 1 MB, salvo la carga de dossiers (`/api/admin/dossiers/upload`), que admite hasta 64 MB. **Ambos límites deben coincidir**: si el VPS conserva un límite menor, los paquetes grandes se rechazan antes de llegar a la API. Después de cambiar la configuración del VPS se debe validar y recargar Nginx con `sudo nginx -t && sudo systemctl reload nginx`.

Los dossiers se sirven en `/uploads/dossiers/` con una política de seguridad de contenido que impide ejecutar código y con caché permanente (cada versión vive en una carpeta que nunca cambia).

## API de contenido

El backend está en `api/` y expone documentación interactiva en `/docs`.

1. Copiar `.env.example` como `.env` y reemplazar todos los secretos.
2. Iniciar PostgreSQL y el API con `docker compose up -d --build`.
3. Compose aplicará automáticamente las migraciones antes de iniciar el API.
4. Cargar los productos iniciales con `docker compose exec api python -m scripts.seed`. El seed solo actúa sobre una base sin productos: nunca modifica lo que se administra desde `/admin`.

Endpoints públicos:

- `GET /api/projects` y `GET /api/projects/:slug` (incluyen el dossier publicado del producto)
- `GET /api/dossiers?kind=producto|caso` y `GET /api/dossiers/:slug`
- `GET /api/technologies`

## Panel administrativo

El CMS está disponible en `/admin`. Utiliza sesiones opacas almacenadas en PostgreSQL, cookie `HttpOnly`, protección CSRF y contraseñas Argon2. Las credenciales iniciales se toman de `SOLIDIFY_ADMIN_EMAIL` y `SOLIDIFY_ADMIN_PASSWORD`; el comando local crea o actualiza ese usuario automáticamente.

Con `.env.example`, las credenciales exclusivamente locales son `admin@solidify.local` y `change-me-locally`.

En producción es obligatorio establecer `SOLIDIFY_ENVIRONMENT=production` y cambiar `SOLIDIFY_ADMIN_PASSWORD` antes del despliegue. El panel tiene dos pestañas: **Productos** (datos del catálogo y tecnologías) y **Dossiers** (subir paquetes, revisar el reporte de validación, vista previa, historial de versiones, publicar, restaurar y despublicar).

El frontend consume `/api` por defecto. Durante `npm run dev`, Vite envía esas solicitudes a `http://127.0.0.1:8000`. Si el API vive en otro origen puede definirse `VITE_API_BASE_URL`, aunque en producción se recomienda conservar `/api` detrás de Nginx para evitar CORS adicional.

## Despliegue automático

El workflow de GitHub Actions construye las imágenes `web` y `api`, levanta PostgreSQL, aplica migraciones, ejecuta el seed (solo actúa en una base vacía) y valida el frontend, `/api/projects` y `/api/dossiers` a través del contenedor web. Antes del primer despliegue se debe crear manualmente `/opt/apps/solidifysite/.env` y aplicar en Nginx el proxy incluido en la configuración de referencia (`infra/nginx/solidify.conf.example`), incluido el bloque de carga de dossiers.

Para pruebas locales del backend:

```sh
cd api
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest
```

## Ejecución local automática

En Windows, el entorno completo puede iniciarse con:

```powershell
npm run local
```

El comando crea un `.env` local si todavía no existe y levanta la plataforma completa en contenedores:

- `web`: construye Vue con Node y sirve `dist` mediante Nginx.
- `api`: ejecuta FastAPI con Uvicorn.
- `db`: ejecuta `postgres:17-alpine`.
- `migrate`: aplica Alembic y termina.

Después ejecuta el seed y comprueba el frontend y los endpoints. El sitio queda disponible en `http://localhost:8080`.

El puerto publicado se controla con `SOLIDIFY_WEB_PORT` en `.env`. Si `8080` ya está ocupado, puede usarse por ejemplo `SOLIDIFY_WEB_PORT=8085`; el proxy Nginx del host debe apuntar al mismo puerto.

Para ejecutar además las pruebas del API (el build de producción ya ocurre dentro de `web`):

```powershell
npm run local:validate
```

Para apagar los contenedores sin borrar la base de datos local:

```powershell
npm run local:stop
```

## Identidad de marca

La identidad visual ("Aurora técnica") vive en dos lugares:

- **Tokens** en `src/App.vue` (`@theme` de Tailwind): colores `night`, `deep`, `surface`, `fg`, `muted`, `accent` (cian), `glow` (fucsia), `orchid`, `violet` y las fuentes `font-sans` (Inter) y `font-display` (Space Grotesk). El color primario de PrimeVue se define en `src/main.ts`.
- **Logo**: el lobo facetado se genera desde `tools/brand/build_brand.py`, que escribe `src/assets/brand/*.svg`, `public/favicon.svg` y `src/components/brand/BrandMark.vue`. Para modificar el lobo, editar la geometría del script y ejecutar:

```sh
python tools/brand/build_brand.py
```
