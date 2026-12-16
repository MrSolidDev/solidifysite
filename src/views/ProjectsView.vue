<script setup lang="ts">
import PublicLayout from '@/layouts/PublicLayout.vue'
import ProductList from '@/components/ProductList.vue'
</script>

<template>
  <PublicLayout>
    <section class="section-space pt-36">
      <div class="section-wrap">
        <p class="eyebrow mb-4">Productos</p>
        <h1 class="display-title max-w-4xl">Tecnología construida para operar en el mundo real.</h1>
        <p class="muted mt-6 mb-14 max-w-2xl text-lg leading-8">Conoce cada producto y revisa su presentación completa.</p>
        <ProductList />
      </div>
    </section>
  </PublicLayout>
</template>
