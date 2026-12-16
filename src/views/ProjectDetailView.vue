<script setup lang="ts">
import { watch } from 'vue'
import { useRoute } from 'vue-router'
import PublicLayout from '@/layouts/PublicLayout.vue'
import { useApiResource } from '@/composables/useApiResource'
import { usePageTitle } from '@/composables/usePageTitle'
import { getProject } from '@/services/projects'

const route = useRoute()
const { data: project, loading, error, reload } = useApiResource((signal) => getProject(String(route.params.slug), signal))
usePageTitle(() => project.value?.name)
watch(() => route.params.slug, () => reload())
</script>

<template>
  <PublicLayout>
    <section v-if="loading" class="section-space pt-36"><div class="section-wrap"><div class="glass-card h-96 animate-pulse rounded-3xl"></div></div></section>
    <section v-else-if="project" class="section-space pt-36">
      <div class="section-wrap">
        <RouterLink :to="{ name: 'projects' }" class="text-sm text-white/55 hover:text-accent"><i class="pi pi-arrow-left mr-2"></i>Todos los productos</RouterLink>
        <div class="mt-10 grid gap-12 lg:grid-cols-[1.1fr_.9fr] lg:items-start">
          <div>
            <p class="eyebrow">Producto Solidify</p>
            <h1 class="display-title mt-5">{{ project.name }}</h1>
            <p v-if="project.tagline" class="mt-6 max-w-2xl text-xl leading-9 text-white/75">{{ project.tagline }}</p>
            <p v-if="project.short_description" class="muted mt-6 max-w-2xl text-base leading-8">{{ project.short_description }}</p>
          </div>
          <aside class="glass-card rounded-3xl p-7 sm:p-9">
            <p class="text-sm font-semibold uppercase tracking-widest text-accent">Información del producto</p>
            <dl class="mt-6 divide-y divide-white/8">
              <div v-if="project.status" class="flex items-center justify-between gap-5 py-4 first:pt-0"><dt class="text-sm text-white/45">Estado</dt><dd><span class="rounded-full border border-white/10 px-3 py-1.5 text-xs text-white/70">{{ project.status }}</span></dd></div>
              <div v-if="project.technologies.length" class="py-4"><dt class="text-sm text-white/45">Tecnologías</dt><dd class="mt-3 flex flex-wrap gap-2"><span v-for="technology in project.technologies" :key="technology.id" class="rounded-lg bg-white/5 px-3 py-1.5 text-xs text-white/65">{{ technology.name }}</span></dd></div>
            </dl>
            <div v-if="project.project_url || project.repository_url" class="flex flex-wrap gap-3 border-t border-white/8 pt-6 text-sm"><a v-if="project.project_url" :href="project.project_url" target="_blank" rel="noopener noreferrer" class="rounded-full bg-accent px-4 py-2 font-semibold text-night">Visitar producto <i class="pi pi-arrow-up-right ml-1 text-xs"></i></a><a v-if="project.repository_url" :href="project.repository_url" target="_blank" rel="noopener noreferrer" class="rounded-full border border-white/12 px-4 py-2 text-white/75">Repositorio <i class="pi pi-github ml-1"></i></a></div>
          </aside>
        </div>

        <section v-if="project.dossier" class="mt-16" aria-labelledby="presentacion">
          <div class="flex flex-wrap items-end justify-between gap-5">
            <div><p class="eyebrow">Presentación</p><h2 id="presentacion" class="mt-3 text-3xl font-semibold">Conoce {{ project.name }}</h2></div>
            <div class="flex flex-wrap gap-3 text-sm">
              <a :href="project.dossier.entry_url" target="_blank" rel="noopener" class="rounded-full bg-accent px-5 py-2.5 font-semibold text-night">Ver presentación <i class="pi pi-arrow-up-right ml-1 text-xs"></i></a>
              <a :href="project.dossier.pdf_url" :download="`${project.slug}.pdf`" class="rounded-full border border-white/15 px-5 py-2.5 text-white/80 hover:border-white/35">Descargar PDF <i class="pi pi-download ml-1 text-xs"></i></a>
            </div>
          </div>
          <a :href="project.dossier.entry_url" target="_blank" rel="noopener" class="group mt-7 block overflow-hidden rounded-3xl border border-white/10 bg-white/[.03]">
            <img :src="project.dossier.cover_url" :alt="`Portada de la presentación de ${project.name}`" class="aspect-video w-full object-cover transition duration-500 group-hover:scale-[1.01]" />
          </a>
          <p class="mt-3 text-sm text-white/45">{{ project.dossier.slide_count }} láminas · se adapta a celular</p>
        </section>
        <section v-else class="glass-card mt-16 rounded-3xl p-8 text-center">
          <p class="text-white/70">La presentación de {{ project.name }} estará disponible pronto.</p>
          <RouterLink :to="{ hash: '#contacto' }" class="mt-4 inline-block text-sm font-semibold text-accent">Solicita una demostración <i class="pi pi-arrow-right ml-1 text-xs"></i></RouterLink>
        </section>
      </div>
    </section>
    <section v-else class="section-space pt-36 text-center"><div class="section-wrap"><h1 class="section-title">Producto no disponible</h1><p class="muted mt-5">{{ error }}</p><button class="mt-5 text-sm font-semibold text-accent" @click="reload">Intentar de nuevo</button><br><RouterLink :to="{ name: 'projects' }" class="mt-7 inline-block text-white/60">Volver a productos</RouterLink></div></section>
  </PublicLayout>
</template>
