<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { RouteLocationRaw } from 'vue-router'
import BrandMark from '@/components/brand/BrandMark.vue'
import type { PublicDossier } from '@/types/content'

/**
 * Carrusel 3D de desarrollos: una tarjeta por dossier publicado y, al final, una invitación a contacto.
 * La tarjeta del centro va mostrando sus láminas; al hacer clic se abre la presentación en la que se ve.
 */
const props = defineProps<{ dossiers: PublicDossier[] }>()

const PREVIEW_MS = 2800
const VISIBLE_SIDES = 2
const DRAG_THRESHOLD = 40
/** Con menos tarjetas no alcanza para rodear la del centro: el carrusel tiene principio y fin. */
const MIN_LOOP = 5

const root = ref<HTMLElement | null>(null)
const active = ref(0)
const preview = ref(0)
const playing = ref(!window.matchMedia('(prefers-reduced-motion: reduce)').matches)
const paused = ref(false)
const inView = ref(false)

/** Los dossiers más la tarjeta de contacto (null). */
const items = computed<Array<PublicDossier | null>>(() => [...props.dossiers, null])
const total = computed(() => items.value.length)
const loops = computed(() => total.value >= MIN_LOOP)
const current = computed(() => items.value[active.value] ?? null)
const currentSlide = computed(() => current.value?.slides[preview.value])
const previewUrl = computed(() => (preview.value ? currentSlide.value?.thumb_url : current.value?.cover_url))

let timer: number | undefined
let observer: IntersectionObserver | null = null
let dragStart: number | null = null
let dragged = false

function offset(index: number) {
  if (!loops.value) return index - active.value
  const half = Math.floor(total.value / 2)
  return ((index - active.value + total.value + half) % total.value) - half
}

function cardStyle(index: number) {
  const distance = offset(index)
  const depth = Math.abs(distance)
  const side = Math.sign(distance)
  const hidden = depth > VISIBLE_SIDES
  const dossier = items.value[index]
  return {
    transform: `translateX(${side * (depth ? 34 + depth * 24 : 0)}%) translateZ(${depth * -130}px) rotateY(${side * -32}deg)`,
    opacity: hidden ? 0 : 1,
    filter: depth ? `brightness(${0.68 - depth * 0.16})` : 'none',
    zIndex: 10 - depth,
    pointerEvents: hidden ? 'none' as const : 'auto' as const,
    viewTransitionName: dossier && !depth ? `dossier-${dossier.slug}` : 'none',
  }
}

function target(index: number): RouteLocationRaw {
  const dossier = items.value[index]
  if (!dossier) return { name: 'home', hash: '#contacto' }
  const slide = index === active.value ? preview.value : 0
  return { name: 'work-detail', params: { slug: dossier.slug }, query: slide ? { lamina: slide + 1 } : {} }
}

function go(index: number) {
  active.value = loops.value ? (index + total.value) % total.value : Math.min(Math.max(index, 0), total.value - 1)
}

function onCardClick(event: MouseEvent, index: number) {
  if (!dragged && index === active.value) return
  event.preventDefault()
  if (!dragged) go(index)
}

function onPointerDown(event: PointerEvent) { dragStart = event.clientX; dragged = false }
function onPointerUp(event: PointerEvent) {
  if (dragStart === null) return
  const distance = event.clientX - dragStart
  dragStart = null
  if (Math.abs(distance) < DRAG_THRESHOLD) return
  dragged = true
  go(active.value + (distance < 0 ? 1 : -1))
}

watch(active, () => { preview.value = 0 })
watch([playing, paused, inView, active, preview], () => {
  window.clearTimeout(timer)
  const slides = current.value?.slides ?? []
  if (!playing.value || paused.value || !inView.value || slides.length < 2) return
  const next = (preview.value + 1) % slides.length
  const url = slides[next]?.thumb_url
  if (url) new Image().src = url
  timer = window.setTimeout(() => { preview.value = next }, PREVIEW_MS)
})

onMounted(() => {
  observer = new IntersectionObserver(([entry]) => { inView.value = entry?.isIntersecting ?? false }, { threshold: 0.4 })
  if (root.value) observer.observe(root.value)
})
onBeforeUnmount(() => { window.clearTimeout(timer); observer?.disconnect() })
</script>

<template>
  <div ref="root" class="relative" role="group" aria-label="Nuestros desarrollos">
    <div class="absolute inset-x-[15%] top-[5%] h-[55%] rounded-full opacity-45 blur-[90px] transition-colors duration-700" :style="{ background: current?.accent ?? 'var(--color-violet)' }" aria-hidden="true"></div>

    <div
      class="deck relative touch-pan-y select-none"
      @pointerenter="paused = $event.pointerType === 'mouse'"
      @pointerleave="paused = false"
      @focusin="paused = true"
      @focusout="paused = false"
      @pointerdown="onPointerDown"
      @pointerup="onPointerUp"
      @pointercancel="dragStart = null"
      @dragstart.prevent
    >
      <RouterLink
        v-for="(dossier, index) in items"
        :key="dossier?.slug ?? 'contacto'"
        :to="target(index)"
        class="deck-card group aspect-video overflow-hidden rounded-2xl border bg-deep shadow-2xl shadow-black/60"
        :class="dossier ? 'border-white/15' : 'border-dashed border-accent/50'"
        :style="cardStyle(index)"
        :tabindex="index === active ? 0 : -1"
        :aria-hidden="index === active ? undefined : 'true'"
        :aria-label="dossier ? `Abrir la presentación de ${dossier.name}` : 'Cuéntanos tu proyecto'"
        @click.capture="onCardClick($event, index)"
      >
        <template v-if="dossier">
          <img :src="dossier.cover_url" alt="" class="absolute inset-0 size-full object-cover" />
          <template v-if="index === active">
            <Transition name="slide-fade"><img v-if="preview" :key="preview" :src="previewUrl" alt="" class="absolute inset-0 size-full object-cover" /></Transition>
            <span class="absolute inset-0 grid place-items-center transition group-hover:bg-night/45 group-focus-visible:bg-night/45">
              <span class="scale-90 rounded-full bg-accent px-6 py-3 font-semibold text-night opacity-0 transition group-hover:scale-100 group-hover:opacity-100 group-focus-visible:scale-100 group-focus-visible:opacity-100">Abrir presentación <i class="pi pi-arrow-up-right ml-1 text-sm"></i></span>
            </span>
          </template>
        </template>
        <span v-else class="absolute inset-0 grid place-content-center justify-items-center gap-3 p-6">
          <BrandMark class="w-16 sm:w-24" />
          <span class="font-display text-lg font-semibold sm:text-2xl">Tu proyecto puede ser el siguiente</span>
        </span>
      </RouterLink>
    </div>

    <div class="relative mt-8 flex items-center justify-center gap-4 sm:gap-8">
      <button class="deck-button" aria-label="Anterior" :disabled="!loops && active === 0" @click="go(active - 1)"><i class="pi pi-chevron-left"></i></button>
      <div class="w-56 sm:w-96" aria-live="polite">
        <h3 class="text-3xl font-semibold">{{ current?.name ?? 'Tu proyecto' }}</h3>
        <p class="mt-1 text-white/75 sm:text-lg">{{ current?.tagline ?? 'Cuéntanos qué necesitas y lo construimos.' }}</p>
      </div>
      <button class="deck-button" aria-label="Siguiente" :disabled="!loops && active === total - 1" @click="go(active + 1)"><i class="pi pi-chevron-right"></i></button>
    </div>

    <div class="relative mt-6 flex items-center justify-center gap-3">
      <RouterLink v-if="current" :to="{ name: 'work-detail', params: { slug: current.slug } }" class="rounded-full bg-accent px-6 py-3.5 font-semibold text-night transition hover:bg-accent-soft">Ver presentación</RouterLink>
      <RouterLink v-else :to="{ name: 'home', hash: '#contacto' }" class="rounded-full bg-accent px-6 py-3.5 font-semibold text-night transition hover:bg-accent-soft">Cuéntanos tu proyecto</RouterLink>
      <button v-if="current" class="deck-button" :aria-label="playing ? 'Pausar la vista previa' : 'Reproducir la vista previa'" @click="playing = !playing"><i :class="playing ? 'pi pi-pause' : 'pi pi-play'"></i></button>
    </div>
  </div>
</template>

<style scoped>
.deck { display: grid; place-items: center; perspective: 1300px; padding-block: 1rem; }
.deck-card { position: relative; display: block; grid-area: 1 / 1; width: min(78vw, 35rem); transition: transform .65s cubic-bezier(.2, .8, .2, 1), opacity .65s, filter .65s; }
.deck-button { display: grid; place-items: center; width: 2.75rem; height: 2.75rem; flex-shrink: 0; border-radius: 999px; border: 1px solid rgba(255, 255, 255, .15); transition: background-color .2s, color .2s; }
.deck-button:enabled:hover { background: var(--color-accent); color: var(--color-night); }
.deck-button:disabled { opacity: .3; }
.slide-fade-enter-active, .slide-fade-leave-active { transition: opacity .6s; }
.slide-fade-enter-from, .slide-fade-leave-to { opacity: 0; }
@media (prefers-reduced-motion: reduce) { .deck-card, .slide-fade-enter-active, .slide-fade-leave-active { transition: none; } }
</style>
