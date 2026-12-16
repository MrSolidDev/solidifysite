<script setup lang="ts">
import { computed, ref } from 'vue'
import WorkDeck from '@/components/WorkDeck.vue'
import { useApiResource } from '@/composables/useApiResource'
import { listDossiers } from '@/services/dossiers'

const { data: dossiers, loading, error, reload } = useApiResource(listDossiers)
const selected = ref(0)
const dossier = computed(() => dossiers.value?.[selected.value])
</script>

<template>
  <section class="section-space">
    <div class="section-wrap text-center">
      <p class="eyebrow mb-4">Trabajo</p>
      <h2 class="section-title">Míralo por dentro.</h2>

      <div v-if="dossiers && dossiers.length > 1" class="mt-8 flex flex-wrap justify-center gap-2" role="group" aria-label="Elegir desarrollo">
        <button
          v-for="(item, index) in dossiers"
          :key="item.slug"
          class="rounded-full border px-5 py-2.5 text-sm font-semibold transition"
          :class="index === selected ? 'border-accent bg-accent text-night' : 'border-white/15 text-white/75 hover:border-white/35'"
          :aria-pressed="index === selected"
          @click="selected = index"
        >{{ item.name }}</button>
      </div>

      <div class="mt-10 min-h-[22rem] sm:min-h-[34rem]">
        <div v-if="loading" class="glass-card mx-auto aspect-video w-[min(78vw,35rem)] animate-pulse rounded-2xl" role="status" aria-label="Cargando trabajos"></div>
        <div v-else-if="error"><p class="text-white/75">{{ error }}</p><button class="mt-5 text-sm font-semibold text-accent" @click="reload">Intentar de nuevo</button></div>
        <template v-else-if="dossier">
          <WorkDeck :key="dossier.slug" :dossier="dossier" />
          <h3 class="mt-8 text-3xl font-semibold">{{ dossier.name }}</h3>
          <p class="mt-2 text-lg text-white/75">{{ dossier.tagline }}</p>
          <RouterLink :to="{ name: 'work-detail', params: { slug: dossier.slug } }" class="mt-6 inline-flex items-center gap-2 rounded-full bg-accent px-6 py-3.5 font-semibold text-night transition hover:-translate-y-0.5 hover:bg-accent-soft">Ver presentación <i class="pi pi-arrow-right text-sm"></i></RouterLink>
        </template>
        <p v-else class="muted">Próximamente publicaremos nuestros trabajos.</p>
      </div>
    </div>
  </section>
</template>
