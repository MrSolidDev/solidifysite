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
    return { top: 0 }
  },
})

router.afterEach((to) => setPageTitle(to.meta.title))

export default router
