<script setup lang="ts">
import PublicLayout from '@/layouts/PublicLayout.vue'
import WorkGallery from '@/components/WorkGallery.vue'
</script>

<template>
  <PublicLayout>
    <section class="section-space pt-36">
      <div class="section-wrap">
        <p class="eyebrow mb-4">Trabajo</p>
        <h1 class="section-title mb-10 max-w-3xl">Tecnología construida para operar en el mundo real.</h1>
        <WorkGallery />
      </div>
    </section>
  </PublicLayout>
</template>
