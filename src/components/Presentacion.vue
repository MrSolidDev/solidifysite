<script setup lang="ts">
import BrandMark from '@/components/brand/BrandMark.vue'
</script>

<template>
  <section class="section-wrap pt-32 pb-16 lg:pt-36">
    <div class="grid items-center gap-12 lg:grid-cols-[1.15fr_.85fr]">
      <div v-animateonscroll="{ enterClass: 'animate-enter fade-in-10 slide-in-from-b-8 animate-duration-700' }">
        <p class="eyebrow mb-6 text-orchid!">Software · Integraciones · Experiencias</p>
        <h1 class="display-title max-w-4xl">
          Convertimos procesos complejos en
          <span class="text-highlight">soluciones digitales claras.</span>
        </h1>
        <p class="muted mt-7 max-w-2xl text-lg leading-8">
          Solidify diseña software empresarial, integraciones y experiencias interactivas que conectan personas, información y operación.
        </p>
        <div class="mt-9 flex flex-col gap-3 sm:flex-row">
          <RouterLink :to="{ name: 'projects' }" class="rounded-full bg-accent px-6 py-3.5 text-center font-semibold text-night transition hover:-translate-y-0.5 hover:bg-accent-soft">Explorar productos <i class="pi pi-arrow-up-right ml-2 text-sm"></i></RouterLink>
          <RouterLink :to="{ name: 'home', hash: '#servicios' }" class="rounded-full border border-white/15 px-6 py-3.5 text-center font-medium transition hover:border-white/35 hover:bg-white/5">Ver servicios</RouterLink>
        </div>
      </div>

      <div class="relative mx-auto grid aspect-square w-full max-w-md place-items-center" aria-hidden="true">
        <div class="absolute inset-0 rounded-full border border-white/10"></div>
        <div class="absolute inset-[11%] rounded-full border border-dashed border-white/10"></div>
        <div class="absolute inset-[18%] rounded-full bg-violet/20 blur-3xl"></div>
        <BrandMark class="relative w-[82%]" />
      </div>
    </div>
  </section>
</template>
