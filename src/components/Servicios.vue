<script setup lang="ts">
import { services } from '@/data/siteContent'
</script>

<template>
  <section class="section-space border-y border-white/6 bg-white/[.025]">
    <div class="section-wrap">
      <p class="eyebrow mb-4">Servicios</p>
      <h2 class="section-title max-w-3xl">Construimos, conectamos y hacemos evolucionar tu operación.</h2>

      <div class="mt-12 grid gap-5 md:grid-cols-2">
        <article v-for="service in services" :id="`servicio-${service.id}`" :key="service.id" class="glass-card rounded-3xl p-7 sm:p-8">
          <div class="flex items-center gap-4">
            <span class="grid size-12 shrink-0 place-items-center rounded-xl bg-accent/10 text-lg text-accent"><i :class="service.icon"></i></span>
            <h3 class="text-xl font-semibold">{{ service.title }}</h3>
          </div>
          <p class="muted mt-5 leading-7">{{ service.description }}</p>
          <ul class="mt-5 flex flex-wrap gap-2 text-xs text-white/70">
            <li v-for="item in service.deliverables" :key="item" class="rounded-full border border-white/12 px-3 py-1.5">{{ item }}</li>
          </ul>
        </article>
      </div>
    </div>
  </section>
</template>
