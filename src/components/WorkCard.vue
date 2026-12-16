<script setup lang="ts">
import { computed, ref } from 'vue'
import type { PublicDossier } from '@/types/content'

const props = defineProps<{ dossier: PublicDossier; wide?: boolean }>()

/** Lámina que se previsualiza al mover el mouse sobre la portada; null muestra la portada. */
const preview = ref<number | null>(null)
const previewSlide = computed(() => (preview.value === null ? null : props.dossier.slides[preview.value]))

function scrub(event: PointerEvent) {
  if (event.pointerType !== 'mouse' || props.dossier.slides.length < 2) return
  const box = (event.currentTarget as HTMLElement).getBoundingClientRect()
  const position = Math.min(Math.max((event.clientX - box.left) / box.width, 0), 0.999)
  preview.value = Math.floor(position * props.dossier.slides.length)
}

function preloadSlides(event: PointerEvent) {
  if (event.pointerType === 'mouse') props.dossier.slides.forEach((slide) => { new Image().src = slide.thumb_url })
}
</script>

<template>
  <RouterLink
    :to="{ name: 'work-detail', params: { slug: dossier.slug } }"
    class="glass-card group grid overflow-hidden rounded-3xl transition hover:border-accent/40"
    :class="wide ? 'lg:grid-cols-[1.25fr_.75fr] lg:items-center' : 'content-start'"
  >
    <div class="relative aspect-video overflow-hidden bg-deep" :style="{ viewTransitionName: `dossier-${dossier.slug}` }" @pointerenter="preloadSlides" @pointermove="scrub" @pointerleave="preview = null">
      <img :src="dossier.cover_url" alt="" class="size-full object-cover" loading="lazy" />
      <template v-if="previewSlide">
        <img :src="previewSlide.thumb_url" alt="" class="absolute inset-0 size-full object-cover" />
        <div class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-night/90 to-transparent px-4 pt-10 pb-3" aria-hidden="true">
          <span class="text-xs font-medium text-white">{{ previewSlide.title }}</span>
          <div class="mt-2 flex gap-1"><span v-for="(slide, index) in dossier.slides" :key="slide.index" class="h-0.5 flex-1 rounded-full" :class="index === preview ? 'bg-accent' : 'bg-white/30'"></span></div>
        </div>
      </template>
    </div>
    <div class="p-6 sm:p-8">
      <h2 class="text-2xl font-semibold sm:text-3xl">{{ dossier.name }}</h2>
      <p class="mt-2 text-lg text-white/80">{{ dossier.tagline }}</p>
      <p v-if="wide && dossier.description" class="muted mt-4 leading-7">{{ dossier.description }}</p>
      <ul v-if="dossier.tags.length" class="mt-5 flex flex-wrap gap-2 text-xs text-white/70"><li v-for="tag in dossier.tags" :key="tag" class="rounded-full border border-white/12 px-3 py-1.5">{{ tag }}</li></ul>
      <span class="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-accent">Ver presentación <i class="pi pi-arrow-right transition group-hover:translate-x-1"></i></span>
    </div>
  </RouterLink>
</template>
