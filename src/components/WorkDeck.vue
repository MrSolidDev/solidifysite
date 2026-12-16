<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { PublicDossier } from '@/types/content'

/** Carrusel 3D con las láminas de un dossier; al hacer clic en la del centro se abre la presentación ahí mismo. */
const props = defineProps<{ dossier: PublicDossier }>()

const AUTOPLAY_MS = 2800
const VISIBLE_SIDES = 3
const DRAG_THRESHOLD = 40

const root = ref<HTMLElement | null>(null)
const active = ref(0)
const playing = ref(!window.matchMedia('(prefers-reduced-motion: reduce)').matches)
const hovering = ref(false)
const inView = ref(false)
const total = computed(() => props.dossier.slides.length)

let timer: number | undefined
let observer: IntersectionObserver | null = null
let dragStart: number | null = null
let dragged = false

/** Distancia a la lámina activa por el camino más corto, para que el carrusel dé la vuelta. */
function offset(index: number) {
  const half = Math.floor(total.value / 2)
  return ((index - active.value + total.value + half) % total.value) - half
}

function cardStyle(index: number) {
  const distance = offset(index)
  const depth = Math.abs(distance)
  const side = Math.sign(distance)
  return {
    transform: `translateX(${side * (depth ? 34 + depth * 24 : 0)}%) translateZ(${depth * -130}px) rotateY(${side * -32}deg)`,
    opacity: depth > VISIBLE_SIDES ? 0 : 1,
    filter: depth ? `brightness(${0.62 - depth * 0.14})` : 'none',
    zIndex: 10 - depth,
    pointerEvents: depth > VISIBLE_SIDES ? 'none' as const : 'auto' as const,
    viewTransitionName: distance === 0 ? `dossier-${props.dossier.slug}` : 'none',
  }
}

function go(index: number) { active.value = (index + total.value) % total.value }
function choose(index: number) { playing.value = false; go(index) }

function onCardClick(event: MouseEvent, index: number) {
  if (!dragged && index === active.value) return
  event.preventDefault()
  if (!dragged) choose(index)
}

function onPointerDown(event: PointerEvent) { dragStart = event.clientX; dragged = false }
function onPointerUp(event: PointerEvent) {
  if (dragStart === null) return
  const distance = event.clientX - dragStart
  dragStart = null
  if (Math.abs(distance) < DRAG_THRESHOLD) return
  dragged = true
  choose(active.value + (distance < 0 ? 1 : -1))
}

watch([playing, hovering, inView, active], () => {
  window.clearTimeout(timer)
  if (playing.value && !hovering.value && inView.value) timer = window.setTimeout(() => go(active.value + 1), AUTOPLAY_MS)
})

onMounted(() => {
  observer = new IntersectionObserver(([entry]) => { inView.value = entry?.isIntersecting ?? false }, { threshold: 0.4 })
  if (root.value) observer.observe(root.value)
})
onBeforeUnmount(() => { window.clearTimeout(timer); observer?.disconnect() })
</script>

<template>
  <div
    ref="root"
    class="relative"
    role="group"
    :aria-label="`Láminas de ${dossier.name}`"
    @pointerenter="hovering = $event.pointerType === 'mouse'"
    @pointerleave="hovering = false"
    @focusin="hovering = true"
    @focusout="hovering = false"
  >
    <div class="absolute inset-x-[15%] top-[10%] h-[60%] rounded-full opacity-45 blur-[90px] transition-colors duration-700" :style="{ background: dossier.accent ?? 'var(--color-violet)' }" aria-hidden="true"></div>

    <div class="deck relative touch-pan-y select-none" @pointerdown="onPointerDown" @pointerup="onPointerUp" @pointercancel="dragStart = null" @dragstart.prevent>
      <RouterLink
        v-for="(slide, index) in dossier.slides"
        :key="slide.index"
        :to="{ name: 'work-detail', params: { slug: dossier.slug }, query: index ? { lamina: index + 1 } : {} }"
        class="deck-card group overflow-hidden rounded-2xl border border-white/15 bg-deep shadow-2xl shadow-black/60"
        :style="cardStyle(index)"
        :tabindex="index === active ? 0 : -1"
        :aria-hidden="index === active ? undefined : 'true'"
        :aria-label="`Abrir la presentación de ${dossier.name} en: ${slide.title}`"
        @click.capture="onCardClick($event, index)"
      >
        <img :src="index ? slide.thumb_url : dossier.cover_url" alt="" class="aspect-video w-full object-cover" />
        <span v-if="index === active" class="absolute inset-0 grid place-items-center bg-night/0 transition group-hover:bg-night/45 group-focus-visible:bg-night/45">
          <span class="scale-90 rounded-full bg-accent px-6 py-3 font-semibold text-night opacity-0 transition group-hover:scale-100 group-hover:opacity-100 group-focus-visible:scale-100 group-focus-visible:opacity-100">Abrir aquí <i class="pi pi-arrow-up-right ml-1 text-sm"></i></span>
        </span>
      </RouterLink>
    </div>

    <div class="relative mt-7 flex items-center justify-center gap-3">
      <button class="deck-button" aria-label="Lámina anterior" @click="choose(active - 1)"><i class="pi pi-chevron-left"></i></button>
      <p class="w-52 truncate text-center text-sm text-white/85">{{ dossier.slides[active]?.title }}</p>
      <button class="deck-button" aria-label="Lámina siguiente" @click="choose(active + 1)"><i class="pi pi-chevron-right"></i></button>
      <button class="deck-button" :aria-label="playing ? 'Pausar recorrido' : 'Reproducir recorrido'" @click="playing = !playing"><i :class="playing ? 'pi pi-pause' : 'pi pi-play'"></i></button>
    </div>
  </div>
</template>

<style scoped>
.deck { display: grid; place-items: center; perspective: 1300px; padding-block: 1rem; }
.deck-card { position: relative; display: block; grid-area: 1 / 1; width: min(78vw, 35rem); transition: transform .65s cubic-bezier(.2, .8, .2, 1), opacity .65s, filter .65s; }
.deck-button { display: grid; place-items: center; width: 2.5rem; height: 2.5rem; flex-shrink: 0; border-radius: 999px; border: 1px solid rgba(255, 255, 255, .15); transition: background-color .2s, color .2s; }
.deck-button:hover { background: var(--color-accent); color: var(--color-night); }
@media (prefers-reduced-motion: reduce) { .deck-card { transition: none; } }
</style>
