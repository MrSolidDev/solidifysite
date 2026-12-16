<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import PublicLayout from '@/layouts/PublicLayout.vue'
import DossierViewer from '@/components/DossierViewer.vue'
import { useApiResource } from '@/composables/useApiResource'
import { usePageTitle } from '@/composables/usePageTitle'
import { listDossiers } from '@/services/dossiers'

const route = useRoute()
// La lista ya trae todo lo que necesita el visor; con ella se pasa de un trabajo a otro sin esperar.
const { data: dossiers, loading, error, reload } = useApiResource(listDossiers)
const index = computed(() => dossiers.value?.findIndex((item) => item.slug === route.params.slug) ?? -1)
const dossier = computed(() => dossiers.value?.[index.value])
const next = computed(() => {
  const items = dossiers.value ?? []
  return items.length > 1 && index.value >= 0 ? items[(index.value + 1) % items.length] : undefined
})
/** Lámina inicial (?lamina=4), para abrir o compartir una parte concreta. */
const start = computed(() => (Number.parseInt(String(route.query.lamina), 10) || 1) - 1)
usePageTitle(() => dossier.value?.name)
</script>

<template>
  <PublicLayout>
    <section class="pt-28 pb-20">
      <div class="section-wrap">
        <div v-if="loading" class="glass-card aspect-video animate-pulse rounded-3xl" role="status" aria-label="Cargando presentación"></div>
        <template v-else-if="dossier">
          <div class="flex items-center justify-between gap-5 text-sm">
            <RouterLink :to="{ name: 'work' }" class="text-white/60 hover:text-accent"><i class="pi pi-arrow-left mr-2"></i>Todo el trabajo</RouterLink>
            <RouterLink v-if="next" :to="{ name: 'work-detail', params: { slug: next.slug } }" class="text-white/60 hover:text-accent">Siguiente: {{ next.name }}<i class="pi pi-arrow-right ml-2"></i></RouterLink>
          </div>
          <div class="mt-4 mb-5 flex flex-wrap items-end justify-between gap-5">
            <div class="flex flex-wrap items-baseline gap-x-5 gap-y-1">
              <h1 class="text-4xl font-bold tracking-tight">{{ dossier.name }}</h1>
              <p class="text-lg text-white/75">{{ dossier.tagline }}</p>
            </div>
            <div class="flex flex-wrap gap-3 text-sm">
              <a :href="dossier.pdf_url" :download="`${dossier.slug}.pdf`" class="rounded-full border border-white/15 px-5 py-2.5 text-white/80 hover:border-white/35">Descargar PDF <i class="pi pi-download ml-1 text-xs"></i></a>
              <RouterLink :to="{ hash: '#contacto' }" class="rounded-full bg-accent px-5 py-2.5 font-semibold text-night hover:bg-accent-soft">Agenda una demo</RouterLink>
            </div>
          </div>

          <DossierViewer :key="dossier.slug" :dossier="dossier" :start="start" />

          <div class="mt-10 grid gap-8 border-t border-white/8 pt-8 md:grid-cols-[1.4fr_1fr]">
            <p class="muted text-lg leading-8">{{ dossier.description }}</p>
            <dl class="space-y-4 text-sm">
              <div v-if="dossier.status"><dt class="text-white/55">Estado</dt><dd class="mt-1">{{ dossier.status }}</dd></div>
              <div v-if="dossier.audience"><dt class="text-white/55">Para quién</dt><dd class="mt-1">{{ dossier.audience }}</dd></div>
              <div v-if="dossier.stack.length"><dt class="text-white/55">Tecnología</dt><dd class="mt-1">{{ dossier.stack.join(' · ') }}</dd></div>
            </dl>
          </div>
        </template>
        <div v-else class="py-20 text-center">
          <h1 class="section-title">Presentación no disponible</h1>
          <p v-if="error" class="muted mt-5">{{ error }}</p>
          <button v-if="error" class="mt-5 text-sm font-semibold text-accent" @click="reload">Intentar de nuevo</button>
          <RouterLink :to="{ name: 'work' }" class="mt-7 block text-accent">Ver todo el trabajo</RouterLink>
        </div>
      </div>
    </section>
  </PublicLayout>
</template>
