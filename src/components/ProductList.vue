<script setup lang="ts">
import { useApiResource } from '@/composables/useApiResource'
import { listProjects } from '@/services/projects'

/** Nivel del título de cada producto, según la página donde se muestra la lista. */
withDefaults(defineProps<{ heading?: 'h2' | 'h3' }>(), { heading: 'h2' })

const { data: projects, loading, error, reload } = useApiResource(listProjects)
</script>

<template>
  <div v-if="loading" class="glass-card h-[28rem] animate-pulse lg:h-[26rem] rounded-3xl" role="status" aria-label="Cargando productos"></div>
  <div v-else-if="error" class="glass-card rounded-3xl p-8 text-center"><p class="text-white/75">{{ error }}</p><button class="mt-5 text-sm font-semibold text-accent" @click="reload">Intentar de nuevo</button></div>
  <div v-else-if="projects?.length" class="grid gap-6" :class="{ 'md:grid-cols-2': projects.length > 1 }">
    <RouterLink
      v-for="project in projects"
      :key="project.id"
      :to="{ name: 'project-detail', params: { slug: project.slug } }"
      class="glass-card group grid overflow-hidden rounded-3xl transition hover:-translate-y-1 hover:border-accent/40"
      :class="projects.length === 1 ? 'lg:grid-cols-[1.25fr_.75fr] lg:items-center' : 'content-start'"
    >
      <img v-if="project.dossier" :src="project.dossier.cover_url" alt="" class="aspect-video w-full object-cover" loading="lazy" />
      <div class="p-7 sm:p-9">
        <component :is="heading" class="text-3xl font-semibold">{{ project.name }}</component>
        <p v-if="project.tagline" class="mt-3 text-lg text-white/80">{{ project.tagline }}</p>
        <p v-if="project.short_description" class="muted mt-4 leading-7">{{ project.short_description }}</p>
        <span class="mt-7 inline-flex items-center gap-2 text-sm font-semibold text-accent">Conocer el producto <i class="pi pi-arrow-right transition group-hover:translate-x-1"></i></span>
      </div>
    </RouterLink>
  </div>
  <p v-else class="muted">Próximamente publicaremos nuevos productos.</p>
</template>
