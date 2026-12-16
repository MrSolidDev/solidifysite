<script setup lang="ts">
import WorkDeck from '@/components/WorkDeck.vue'
import { useApiResource } from '@/composables/useApiResource'
import { listDossiers } from '@/services/dossiers'

const { data: dossiers, loading, error, reload } = useApiResource(listDossiers)
</script>

<template>
  <section class="section-space">
    <div class="section-wrap text-center">
      <p class="eyebrow mb-4">Trabajo</p>
      <h2 class="section-title">Lo que ya construimos.</h2>

      <div class="mt-10 min-h-[25rem] sm:min-h-[33rem]">
        <div v-if="loading" class="glass-card mx-auto aspect-video w-[min(78vw,35rem)] animate-pulse rounded-2xl" role="status" aria-label="Cargando trabajos"></div>
        <div v-else-if="error"><p class="text-white/75">{{ error }}</p><button class="mt-5 text-sm font-semibold text-accent" @click="reload">Intentar de nuevo</button></div>
        <WorkDeck v-else-if="dossiers?.length" :dossiers="dossiers" />
        <p v-else class="muted">Próximamente publicaremos nuestros trabajos.</p>
      </div>
    </div>
  </section>
</template>
