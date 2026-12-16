<template>
  <RouterView />
</template>

<style>
@import "tailwindcss";
@import "tailwindcss-primeui";
@import "@fontsource-variable/inter";
@import "@fontsource-variable/space-grotesk";

/* Identidad "Aurora técnica": tokens de marca disponibles como utilidades (bg-night, text-accent, font-display...). */
@theme {
  --font-sans: "Inter Variable", ui-sans-serif, system-ui, sans-serif;
  --font-display: "Space Grotesk Variable", "Inter Variable", ui-sans-serif, system-ui, sans-serif;

  --color-night: #0a0b14;
  --color-deep: #0e1020;
  --color-surface: #13152a;
  --color-fg: #eeebff;
  --color-muted: #a6a3c2;
  --color-accent: #22e4e8;
  --color-accent-soft: #8af3f5;
  --color-glow: #e879f9;
  --color-glow-soft: #f5b8fd;
  --color-orchid: #c084fc;
  --color-violet: #7c3aed;
}

:root {
  color-scheme: dark;
  font-family: var(--font-sans);
  background: var(--color-night);
  color: var(--color-fg);
  scroll-behavior: smooth;
}

* { box-sizing: border-box; }
body { margin: 0; min-width: 320px; background: var(--color-night); }
/* En la capa base para que las utilidades de color (text-night, text-accent) sí apliquen a los enlaces. */
@layer base { a { color: inherit; text-decoration: none; } }
button, a { -webkit-tap-highlight-color: transparent; }
h1, h2, h3, h4, h5, h6 { font-family: var(--font-display); }

.site-shell {
  min-height: 100vh;
  overflow: clip; /* recorta sin anular position: sticky */
  background:
    radial-gradient(circle at 85% 6%, rgba(124, 58, 237, .20), transparent 30rem),
    radial-gradient(circle at 8% 42%, rgba(232, 121, 249, .07), transparent 26rem),
    var(--color-night);
}

.section-wrap { width: min(1180px, calc(100% - 2rem)); margin-inline: auto; }
.section-space { padding-block: clamp(5rem, 9vw, 8rem); scroll-margin-top: 5rem; }
.eyebrow { color: var(--color-accent); font-size: .75rem; font-weight: 600; letter-spacing: .2em; text-transform: uppercase; }
.display-title { font-family: var(--font-display); font-size: clamp(2.25rem, 5vw, 4.8rem); line-height: 1.03; letter-spacing: -.045em; font-weight: 700; }
.section-title { font-family: var(--font-display); font-size: clamp(2rem, 4vw, 3.5rem); line-height: 1.08; letter-spacing: -.04em; font-weight: 700; }
.text-highlight { color: var(--color-orchid); }
.muted { color: var(--color-muted); }
.glass-card { background: rgba(19, 21, 42, .72); border: 1px solid rgba(255,255,255,.09); backdrop-filter: blur(14px); }
.accent-line { width: 3.5rem; height: 2px; background: linear-gradient(90deg, var(--color-accent), var(--color-orchid)); }
.wordmark { font-family: var(--font-display); font-weight: 700; letter-spacing: -.035em; line-height: 1; }

@media (max-width: 640px) {
  .section-wrap { width: min(100% - 1.25rem, 1180px); }
}
</style>
