<script setup lang="ts">
import WorkGallery from '@/components/WorkGallery.vue'
</script>

<template>
  <section class="section-space">
    <div class="section-wrap">
      <p class="eyebrow mb-4">Trabajo</p>
      <h2 class="section-title mb-12 max-w-3xl">Lo que ya construimos.</h2>
      <WorkGallery heading="h3" :limit="4" />
    </div>
  </section>
</template>
