<script setup lang="ts">
import { computed, ref } from 'vue'
import WorkCard from '@/components/WorkCard.vue'
import { useApiResource } from '@/composables/useApiResource'
import { listDossiers } from '@/services/dossiers'
import type { DossierKind, PublicDossier } from '@/types/content'

const { data: dossiers, loading, error, reload } = useApiResource(listDossiers)

type Filter = { id: string; label: string; match: (dossier: PublicDossier) => boolean }
const kindLabel: Record<DossierKind, string> = { producto: 'Productos', caso: 'Casos de éxito' }
const activeId = ref('todo')

/** Solo se ofrecen filtros que separan algo: se omiten los que incluirían todos los trabajos. */
const filters = computed<Filter[]>(() => {
  const items = dossiers.value ?? []
  const kinds = [...new Set(items.map((item) => item.kind))]
  const tags = [...new Set(items.flatMap((item) => item.tags))].sort((a, b) => a.localeCompare(b, 'es'))
  const options: Filter[] = [
    ...kinds.map((kind) => ({ id: `kind:${kind}`, label: kindLabel[kind], match: (item: PublicDossier) => item.kind === kind })),
    ...tags.map((tag) => ({ id: `tag:${tag}`, label: tag, match: (item: PublicDossier) => item.tags.includes(tag) })),
  ].filter((option) => !items.every(option.match))
  return options.length ? [{ id: 'todo', label: 'Todo', match: () => true }, ...options] : []
})
const visible = computed(() => {
  const items = dossiers.value ?? []
  const filter = filters.value.find((option) => option.id === activeId.value)
  return filter ? items.filter(filter.match) : items
})
</script>

<template>
  <div v-if="loading" class="glass-card h-[28rem] animate-pulse rounded-3xl lg:h-[26rem]" role="status" aria-label="Cargando trabajos"></div>
  <div v-else-if="error" class="glass-card rounded-3xl p-8 text-center"><p class="text-white/75">{{ error }}</p><button class="mt-5 text-sm font-semibold text-accent" @click="reload">Intentar de nuevo</button></div>
  <div v-else-if="dossiers?.length">
    <div v-if="filters.length" class="mb-8 flex flex-wrap gap-2" role="group" aria-label="Filtrar trabajos">
      <button
        v-for="filter in filters"
        :key="filter.id"
        class="rounded-full border px-4 py-2 text-sm transition"
        :class="filter.id === activeId ? 'border-accent bg-accent font-semibold text-night' : 'border-white/15 text-white/75 hover:border-white/35'"
        :aria-pressed="filter.id === activeId"
        @click="activeId = filter.id"
      >{{ filter.label }}</button>
    </div>
    <div class="grid gap-6" :class="{ 'md:grid-cols-2': dossiers.length > 1 }">
      <WorkCard v-for="dossier in visible" :key="dossier.slug" :dossier="dossier" :wide="dossiers.length === 1" />
    </div>
  </div>
  <p v-else class="muted">Próximamente publicaremos nuestros trabajos.</p>
</template>
