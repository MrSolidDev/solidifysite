<script setup lang="ts">
import PublicLayout from '@/layouts/PublicLayout.vue'
import { useApiResource } from '@/composables/useApiResource'
import { listProjects } from '@/services/projects'

const { data: projects, loading, error, reload } = useApiResource(listProjects)
</script>

<template>
  <PublicLayout>
    <section class="section-space pt-36">
      <div class="section-wrap">
        <p class="eyebrow mb-4">Productos Solidify</p>
        <h1 class="display-title max-w-4xl">Tecnología construida para operar en el mundo real.</h1>
        <p class="muted mt-6 max-w-2xl text-lg leading-8">Explora nuestras soluciones, sus capacidades y los escenarios donde generan valor.</p>

        <div v-if="loading" class="mt-14 grid gap-6 md:grid-cols-2" aria-label="Cargando productos">
          <div v-for="item in 2" :key="item" class="glass-card h-72 animate-pulse rounded-3xl"></div>
        </div>
        <div v-else-if="error" class="glass-card mt-14 rounded-3xl p-8 text-center"><p class="text-white/75">{{ error }}</p><button class="mt-5 text-sm font-semibold text-accent" @click="reload">Intentar de nuevo</button></div>
        <div v-else-if="projects?.length" class="mt-14 grid gap-6 md:grid-cols-2">
          <RouterLink
            v-for="project in projects"
            :key="project.id"
            :to="{ name: 'project-detail', params: { slug: project.slug } }"
            class="glass-card group overflow-hidden rounded-3xl transition hover:-translate-y-1 hover:border-accent/40"
          >
            <img v-if="project.dossier" :src="project.dossier.cover_url" :alt="`Presentación de ${project.name}`" class="aspect-video w-full border-b border-white/8 object-cover" loading="lazy" />
            <div class="p-7 sm:p-9">
            <div class="flex items-start justify-between gap-5">
              <i v-if="!project.dossier" class="pi pi-box text-3xl text-accent"></i><span v-else></span>
              <span v-if="project.status" class="rounded-full border border-white/10 px-3 py-1 text-xs text-white/55">{{ project.status }}</span>
            </div>
            <h2 class="mt-10 text-3xl font-semibold">{{ project.name }}</h2>
            <p class="muted mt-4 leading-7">{{ project.short_description }}</p>
            <span class="mt-8 inline-flex items-center gap-2 text-sm font-semibold text-accent">
              Conocer el producto <i class="pi pi-arrow-right transition group-hover:translate-x-1"></i>
            </span>
            </div>
          </RouterLink>
        </div>
        <p v-else class="muted mt-14">Próximamente publicaremos nuevos productos.</p>
      </div>
    </section>
  </PublicLayout>
</template>
