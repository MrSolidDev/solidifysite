<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { PublicDossier } from '@/types/content'

/**
 * Muestra el HTML de un dossier dentro del sitio.
 * Muestra una lámina a la vez: de 1280 × 720 y escalada cuando hay espacio, o con la versión de
 * celular que ya trae el dossier (a su alto natural) en pantallas angostas.
 * El marco no ejecuta código; el sitio lo controla desde fuera porque comparte origen.
 */
const props = withDefaults(defineProps<{ dossier: PublicDossier; start?: number }>(), { start: 0 })

const SLIDE_WIDTH = 1280
const SLIDE_HEIGHT = 720
const MIN_SLIDES_WIDTH = 700
const VIEWER_CSS = 'html,body{overflow:hidden!important;background:transparent!important}.slide{margin:0!important;box-shadow:none!important}'

const root = ref<HTMLElement | null>(null)
const stage = ref<HTMLElement | null>(null)
const strip = ref<HTMLElement | null>(null)
const frame = ref<HTMLIFrameElement | null>(null)
const current = ref(Math.min(Math.max(props.start, 0), props.dossier.slides.length - 1))
const ready = ref(false)
const fullscreen = ref(false)
const stageSize = ref({ width: 0, height: 0 })
const readingHeight = ref(SLIDE_HEIGHT)
const canFullscreen = document.fullscreenEnabled

const total = computed(() => props.dossier.slides.length)
const slidesMode = computed(() => fullscreen.value || stageSize.value.width >= MIN_SLIDES_WIDTH)
const scale = computed(() => {
  const { width, height } = stageSize.value
  return fullscreen.value ? Math.min(width / SLIDE_WIDTH, height / SLIDE_HEIGHT) : width / SLIDE_WIDTH
})
const frameStyle = computed(() => slidesMode.value
  ? { width: `${SLIDE_WIDTH}px`, height: `${SLIDE_HEIGHT}px`, transform: `translate(-50%, -50%) scale(${scale.value})` }
  : { width: '100%', height: `${readingHeight.value}px` })

let stageObserver: ResizeObserver | null = null
let contentObserver: ResizeObserver | null = null

function go(index: number) { current.value = Math.min(Math.max(index, 0), total.value - 1) }

function slideElement(index: number) {
  return frame.value?.contentDocument?.querySelectorAll<HTMLElement>('.slide')[index]
}

/** Coloca el marco sobre la lámina actual; en celular cada lámina tiene su propio alto. */
async function showCurrent() {
  const slide = slideElement(current.value)
  if (!slide) return
  if (!slidesMode.value) readingHeight.value = slide.offsetHeight
  await nextTick()
  frame.value?.contentWindow?.scrollTo({ top: slide.offsetTop, behavior: 'instant' })
  const thumb = strip.value?.children[current.value] as HTMLElement | undefined
  if (thumb && strip.value) strip.value.scrollTo({ left: thumb.offsetLeft - (strip.value.clientWidth - thumb.clientWidth) / 2, behavior: 'smooth' })
}

async function onSlideChange() {
  await showCurrent()
  // En celular la lámina anterior pudo dejar la página muy abajo: se vuelve al inicio de la nueva.
  if (!slidesMode.value && root.value && root.value.getBoundingClientRect().top < 0) root.value.scrollIntoView({ block: 'start' })
}

function onFrameLoad() {
  const doc = frame.value?.contentDocument
  if (!doc?.body) return
  const style = doc.createElement('style')
  style.textContent = VIEWER_CSS
  doc.head.append(style)
  doc.querySelectorAll<HTMLAnchorElement>('a[href^="http"]').forEach((link) => { link.target = '_blank'; link.rel = 'noopener' })
  doc.addEventListener('keydown', onKeydown)
  contentObserver?.disconnect()
  contentObserver = new ResizeObserver(() => showCurrent())
  contentObserver.observe(doc.body)
  ready.value = true
  showCurrent()
}

function onKeydown(event: KeyboardEvent) {
  if (!slidesMode.value || event.altKey || event.ctrlKey || event.metaKey) return
  const step = { ArrowRight: 1, PageDown: 1, ArrowLeft: -1, PageUp: -1 }[event.key]
  if (!step) return
  event.preventDefault()
  go(current.value + step)
}

function toggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen()
  else root.value?.requestFullscreen()
}
function onFullscreenChange() { fullscreen.value = document.fullscreenElement === root.value }

watch(current, onSlideChange)
watch(slidesMode, showCurrent, { flush: 'post' })

onMounted(() => {
  stageObserver = new ResizeObserver(([entry]) => {
    if (entry) stageSize.value = { width: entry.contentRect.width, height: entry.contentRect.height }
  })
  if (stage.value) stageObserver.observe(stage.value)
  document.addEventListener('keydown', onKeydown)
  document.addEventListener('fullscreenchange', onFullscreenChange)
})
onBeforeUnmount(() => {
  stageObserver?.disconnect()
  contentObserver?.disconnect()
  document.removeEventListener('keydown', onKeydown)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
})
</script>

<template>
  <!-- El ancho máximo deja la lámina y sus controles a la vista sin desplazarse. -->
  <div ref="root" class="mx-auto flex scroll-mt-24 flex-col" :class="fullscreen ? 'bg-night' : 'max-w-[max(720px,calc((100svh-310px)*16/9))]'">
    <div
      ref="stage"
      class="relative overflow-hidden bg-deep"
      :class="[fullscreen ? 'min-h-0 flex-1' : 'rounded-2xl border border-white/10', (slidesMode || !ready) && !fullscreen ? 'aspect-video' : '']"
      :style="{ viewTransitionName: `dossier-${dossier.slug}` }"
    >
      <img v-if="!ready" :src="current ? dossier.slides[current]?.thumb_url : dossier.cover_url" alt="" class="absolute inset-0 size-full object-cover" />
      <iframe
        ref="frame"
        :src="dossier.entry_url"
        :title="`Presentación de ${dossier.name}`"
        sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox"
        class="block border-0 transition-opacity duration-300"
        :class="[slidesMode ? 'absolute top-1/2 left-1/2' : '', ready ? 'opacity-100' : 'opacity-0']"
        :style="frameStyle"
        @load="onFrameLoad"
      ></iframe>
    </div>

    <div class="flex items-center gap-3 py-3" :class="{ 'px-5': fullscreen, 'sticky bottom-3 z-10 mt-3 rounded-full border border-white/15 bg-night/95 px-3': !slidesMode }">
      <button class="grid size-10 shrink-0 place-items-center rounded-full border border-white/15 transition enabled:hover:bg-accent enabled:hover:text-night disabled:opacity-30" aria-label="Lámina anterior" :disabled="current === 0" @click="go(current - 1)"><i class="pi pi-chevron-left"></i></button>
      <button class="grid size-10 shrink-0 place-items-center rounded-full border border-white/15 transition enabled:hover:bg-accent enabled:hover:text-night disabled:opacity-30" aria-label="Lámina siguiente" :disabled="current === total - 1" @click="go(current + 1)"><i class="pi pi-chevron-right"></i></button>
      <p class="min-w-0 flex-1 truncate text-sm text-white/75" aria-live="polite"><span class="text-white/45">{{ current + 1 }} / {{ total }}</span> · {{ dossier.slides[current]?.title }}</p>
      <button v-if="canFullscreen && slidesMode" class="inline-flex items-center gap-2 rounded-full border border-white/15 px-4 py-2 text-sm transition hover:border-white/35" @click="toggleFullscreen"><i :class="fullscreen ? 'pi pi-window-minimize' : 'pi pi-window-maximize'"></i>{{ fullscreen ? 'Salir' : 'Pantalla completa' }}</button>
    </div>
    <div v-if="slidesMode && !fullscreen" ref="strip" class="relative flex gap-3 overflow-x-auto pb-3" role="group" aria-label="Láminas">
      <button
        v-for="(slide, index) in dossier.slides"
        :key="slide.index"
        class="w-36 shrink-0 overflow-hidden rounded-lg border-2 text-left transition"
        :class="index === current ? 'border-accent' : 'border-transparent opacity-60 hover:opacity-100'"
        :aria-label="`Lámina ${index + 1}: ${slide.title}`"
        :aria-current="index === current ? 'true' : undefined"
        @click="go(index)"
      ><img :src="slide.thumb_url" alt="" class="aspect-video w-full object-cover" loading="lazy" /></button>
    </div>
  </div>
</template>
