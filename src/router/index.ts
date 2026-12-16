import { nextTick } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { setPageTitle } from '@/composables/usePageTitle'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
  }
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: () => import('@/views/HomeView.vue') },
    { path: '/trabajo', name: 'work', component: () => import('@/views/WorkView.vue'), meta: { title: 'Trabajo' } },
    { path: '/trabajo/:slug', name: 'work-detail', component: () => import('@/views/WorkDetailView.vue') },
    // Direcciones anteriores: el catálogo de productos y los casos de éxito ahora viven en /trabajo.
    { path: '/projects', redirect: { name: 'work' } },
    { path: '/projects/:slug', redirect: (to) => ({ name: 'work-detail', params: { slug: to.params.slug } }) },
    { path: '/case-studies/:slug?', redirect: () => ({ name: 'work', params: {} }) },
    { path: '/admin', name: 'admin', component: () => import('@/views/admin/AdminView.vue'), meta: { title: 'Administración' } },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFoundView.vue'), meta: { title: 'Página no encontrada' } },
  ],
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, top: 80, behavior: 'smooth' }
    return { top: 0, behavior: 'instant' }
  },
})

router.afterEach((to) => setPageTitle(to.meta.title))

// Al abrir una presentación, su miniatura crece hasta volverse el visor. Los navegadores sin
// View Transitions (o con movimiento reducido) simplemente cambian de página.
let pageRendered: (() => void) | null = null
router.beforeResolve((to, from) => {
  if (to.name !== 'work-detail' || !from.name || to.path === from.path) return
  if (!document.startViewTransition || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  return new Promise<void>((resolve) => {
    document.startViewTransition(() => {
      resolve()
      return new Promise<void>((done) => { pageRendered = done })
    })
  })
})
router.afterEach(async () => {
  if (!pageRendered) return
  const done = pageRendered
  pageRendered = null
  await nextTick()
  // Margen para que la vista pinte la lista de dossiers, que ya está en memoria.
  window.setTimeout(done, 60)
})

export default router
