<script setup lang="ts">
import BrandMark from '@/components/brand/BrandMark.vue'

const capabilities = [
  { icon: 'pi pi-code', title: 'Producto digital', text: 'De la idea a producción' },
  { icon: 'pi pi-link', title: 'Integración empresarial', text: 'SAP, AWS, APIs y datos' },
  { icon: 'pi pi-sparkles', title: 'Experiencia interactiva', text: 'Software, contenido y sensores' },
]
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

    <ul class="glass-card mt-16 grid gap-6 rounded-3xl p-7 sm:p-8 md:grid-cols-3">
      <li v-for="item in capabilities" :key="item.title" class="flex items-center gap-4">
        <span class="grid size-12 shrink-0 place-items-center rounded-xl bg-orchid/15 text-orchid"><i :class="item.icon"></i></span>
        <div><b class="block font-semibold">{{ item.title }}</b><small class="muted text-sm">{{ item.text }}</small></div>
      </li>
    </ul>
  </section>
</template>
