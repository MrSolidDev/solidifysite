<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ApiError } from '@/services/api'
import { adminApi, dossierApi } from '@/services/admin'
import type { Dossier, DossierValidationError, DossierVersion, Project } from '@/types/content'

const dossiers = ref<Dossier[]>([])
const projects = ref<Project[]>([])
const selectedId = ref<string | null>(null)
const viewedVersionId = ref<string | null>(null)
const busy = ref(false)
const message = ref('')
const error = ref('')
const report = ref<DossierValidationError | null>(null)
const dragging = ref(false)
const upload = reactive<{ file: File | null; note: string; publish: boolean }>({ file: null, note: '', publish: false })
const settings = reactive<{ project_id: string | null; featured: boolean; sort_order: number }>({ project_id: null, featured: false, sort_order: 0 })

const selected = computed(() => dossiers.value.find((item) => item.id === selectedId.value) ?? null)
const viewed = computed<DossierVersion | null>(() => {
  const dossier = selected.value
  if (!dossier) return null
  return dossier.versions.find((v) => v.id === viewedVersionId.value)
    ?? dossier.versions.find((v) => v.is_published)
    ?? dossier.versions[0]
    ?? null
})

const kindLabel = { producto: 'Producto', caso: 'Caso' } as const
const dateFormat = new Intl.DateTimeFormat('es-MX', { dateStyle: 'medium', timeStyle: 'short' })
const formatDate = (value: string) => dateFormat.format(new Date(value))
const formatSize = (bytes: number) => `${(bytes / 1048576).toFixed(1)} MB`

function clearNotices() { message.value = ''; error.value = ''; report.value = null }
function fail(reason: unknown, fallback: string) { error.value = reason instanceof Error ? reason.message : fallback }

async function load(preferredId?: string | null) {
  const [dossierData, projectData] = await Promise.all([dossierApi.list(), adminApi.projects()])
  dossiers.value = dossierData
  projects.value = projectData
  const keep = preferredId ?? selectedId.value
  select(dossierData.some((d) => d.id === keep) ? keep : dossierData[0]?.id ?? null)
}

function select(id: string | null) {
  selectedId.value = id
  viewedVersionId.value = null
}

watch(selected, (dossier) => {
  if (!dossier) return
  Object.assign(settings, { project_id: dossier.project_id, featured: dossier.featured, sort_order: dossier.sort_order })
}, { immediate: true })

function chooseFile(file: File | null | undefined) {
  clearNotices()
  if (file && !file.name.toLowerCase().endsWith('.zip')) {
    error.value = 'Sube el .zip que genera npm run dossier:pack.'
    upload.file = null
    return
  }
  upload.file = file ?? null
}
function onDrop(event: DragEvent) { dragging.value = false; chooseFile(event.dataTransfer?.files?.[0]) }

async function submitUpload() {
  if (!upload.file) return
  busy.value = true; clearNotices()
  try {
    const result = await dossierApi.upload(upload.file, upload.note.trim(), upload.publish)
    const name = result.version.name
    message.value = result.created
      ? `${name}: dossier nuevo, versión 1${result.published ? ' publicada' : ' guardada como borrador'}.`
      : `${name}: versión ${result.version.number}${result.published ? ' publicada' : ' guardada como borrador; revísala y publícala cuando esté lista'}.`
    if (result.version.warnings.length) report.value = { message: 'Se guardó con avisos', errors: [], warnings: result.version.warnings }
    Object.assign(upload, { file: null, note: '', publish: false })
    await load(result.dossier.id)
    viewedVersionId.value = result.version.id
  } catch (reason) {
    if (reason instanceof ApiError && reason.status === 422 && reason.detail && typeof reason.detail === 'object') {
      report.value = reason.detail as DossierValidationError
      error.value = 'El paquete no se cargó. Corrige lo siguiente y vuelve a empaquetarlo.'
    } else fail(reason, 'No fue posible subir el paquete.')
  } finally { busy.value = false }
}

async function run(action: () => Promise<unknown>, done: string, fallback: string) {
  busy.value = true; clearNotices()
  try { await action(); await load(); message.value = done }
  catch (reason) { fail(reason, fallback) }
  finally { busy.value = false }
}

function publish(version: DossierVersion) {
  const dossier = selected.value
  if (!dossier) return
  const restoring = dossier.published_version_number !== null && version.number < dossier.published_version_number
  return run(() => dossierApi.publish(dossier.id, version.id), restoring ? `Versión ${version.number} restaurada.` : `Versión ${version.number} publicada.`, 'No fue posible publicar.')
}
function unpublish() {
  const dossier = selected.value
  if (!dossier || !confirm(`¿Retirar ${dossier.name} del sitio? Sus versiones se conservan.`)) return
  return run(() => dossierApi.unpublish(dossier.id), 'Dossier retirado del sitio.', 'No fue posible despublicar.')
}
function removeVersion(version: DossierVersion) {
  const dossier = selected.value
  if (!dossier || !confirm(`¿Borrar la versión ${version.number}? No se puede deshacer.`)) return
  return run(() => dossierApi.deleteVersion(dossier.id, version.id), `Versión ${version.number} borrada.`, 'No fue posible borrar la versión.')
}
function removeDossier() {
  const dossier = selected.value
  if (!dossier || !confirm(`¿Borrar ${dossier.name} con todas sus versiones? No se puede deshacer.`)) return
  return run(async () => { await dossierApi.delete(dossier.id); selectedId.value = null }, 'Dossier borrado.', 'No fue posible borrar el dossier.')
}
function saveSettings() {
  const dossier = selected.value
  if (!dossier) return
  return run(() => dossierApi.update(dossier.id, { ...settings, sort_order: Number(settings.sort_order) || 0 }), 'Ajustes guardados.', 'No fue posible guardar los ajustes.')
}

onMounted(() => load().catch((reason) => fail(reason, 'No fue posible cargar los dossiers.')))
</script>

<template>
  <div class="grid lg:grid-cols-[300px_1fr]">
    <aside class="border-b border-white/8 bg-deep p-5 lg:min-h-[calc(100vh-8.5rem)] lg:border-r lg:border-b-0">
      <button class="w-full rounded-xl bg-accent px-4 py-3 font-semibold text-night" @click="select(null); clearNotices()"><i class="pi pi-upload mr-2"></i>Subir paquete</button>
      <div class="mt-6 space-y-2">
        <button v-for="dossier in dossiers" :key="dossier.id" class="flex w-full items-center gap-3 rounded-xl p-3 text-left transition" :class="selectedId === dossier.id ? 'bg-white/10' : 'hover:bg-white/5'" @click="select(dossier.id); clearNotices()">
          <img v-if="dossier.cover_url" :src="dossier.cover_url" alt="" class="h-10 w-16 shrink-0 rounded-md object-cover" />
          <span class="min-w-0">
            <span class="block truncate font-medium">{{ dossier.name }}</span>
            <span class="mt-0.5 block text-xs" :class="dossier.published_version_number ? 'text-accent' : 'text-white/40'">
              {{ kindLabel[dossier.kind] }} · {{ dossier.published_version_number ? `Publicado v${dossier.published_version_number}` : 'Sin publicar' }}
            </span>
          </span>
        </button>
        <p v-if="!dossiers.length" class="px-1 text-sm text-white/40">Todavía no hay dossiers.</p>
      </div>
    </aside>

    <section class="p-5 sm:p-8 lg:p-10">
      <div class="mx-auto max-w-5xl">
        <p v-if="message" class="admin-notice mb-6">{{ message }}</p>
        <div v-if="error || report" class="mb-6 rounded-xl border border-red-300/20 bg-red-300/5 p-5 text-sm" role="alert">
          <p v-if="error" class="font-semibold text-red-200">{{ error }}</p>
          <ul v-if="report?.errors.length" class="mt-3 list-disc space-y-1.5 pl-5 text-red-100/85"><li v-for="item in report.errors" :key="item">{{ item }}</li></ul>
          <template v-if="report?.warnings.length">
            <p class="mt-4 font-semibold text-amber-200">Avisos</p>
            <ul class="mt-2 list-disc space-y-1.5 pl-5 text-amber-100/80"><li v-for="item in report.warnings" :key="item">{{ item }}</li></ul>
          </template>
        </div>

        <!-- Subir paquete -->
        <section v-if="!selected" class="glass-card rounded-3xl p-6 sm:p-8">
          <p class="eyebrow">Dossiers</p>
          <h1 class="mt-2 text-3xl font-semibold">Subir una presentación</h1>
          <p class="muted mt-3 max-w-2xl text-sm leading-6">
            Genera el paquete con <code class="rounded bg-white/8 px-1.5 py-0.5 text-white/80">npm run dossier:pack -- dossiers/&lt;slug&gt;</code> y sube
            <code class="rounded bg-white/8 px-1.5 py-0.5 text-white/80">dist-dossiers/&lt;slug&gt;.zip</code>. Si el slug ya existe se agrega como versión nueva;
            si coincide con un producto, se liga a él.
          </p>
          <form class="mt-7 grid gap-5" @submit.prevent="submitUpload">
            <label
              class="grid cursor-pointer place-items-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition"
              :class="dragging ? 'border-accent bg-accent/5' : upload.file ? 'border-accent/50' : 'border-white/15 hover:border-white/30'"
              @dragover.prevent="dragging = true" @dragleave="dragging = false" @drop.prevent="onDrop"
            >
              <i class="pi pi-file-arrow-up text-3xl" :class="upload.file ? 'text-accent' : 'text-white/40'"></i>
              <span v-if="upload.file" class="mt-3 font-medium">{{ upload.file.name }} <span class="text-white/45">· {{ formatSize(upload.file.size) }}</span></span>
              <span v-else class="mt-3 text-white/60">Arrastra el .zip aquí o haz clic para elegirlo</span>
              <input type="file" accept=".zip,application/zip" class="sr-only" @change="chooseFile(($event.target as HTMLInputElement).files?.[0])" />
            </label>
            <label class="admin-label">Qué cambió (opcional)<input v-model="upload.note" maxlength="500" placeholder="Ej. nuevas capturas del módulo de caja" class="admin-input" /></label>
            <div class="flex flex-wrap items-center justify-between gap-4">
              <label class="flex items-center gap-3 text-sm"><input v-model="upload.publish" type="checkbox" /> Publicar al terminar de subir</label>
              <button :disabled="!upload.file || busy" class="rounded-xl bg-accent px-6 py-3 font-semibold text-night disabled:opacity-40">
                <i v-if="busy" class="pi pi-spin pi-spinner mr-2"></i>{{ busy ? 'Revisando paquete…' : 'Subir y revisar' }}
              </button>
            </div>
          </form>
        </section>

        <!-- Detalle -->
        <template v-else>
          <div class="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p class="eyebrow">{{ kindLabel[selected.kind] }} · {{ selected.slug }}</p>
              <h1 class="mt-2 text-3xl font-semibold">{{ selected.name }}</h1>
              <p class="muted mt-2">{{ selected.tagline }}</p>
            </div>
            <div class="flex items-center gap-4 text-sm">
              <span v-if="selected.published_version_number" class="rounded-full bg-accent/10 px-3 py-1.5 text-accent">Publicado v{{ selected.published_version_number }}</span>
              <span v-else class="rounded-full bg-white/8 px-3 py-1.5 text-white/55">Sin publicar</span>
              <button v-if="selected.published_version_number" class="text-white/60 hover:text-white" @click="unpublish">Despublicar</button>
              <button class="text-red-300" @click="removeDossier">Borrar</button>
            </div>
          </div>

          <section v-if="viewed" class="glass-card mt-7 rounded-3xl p-6 sm:p-8">
            <div class="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 class="text-xl font-semibold">Versión {{ viewed.number }} <span v-if="viewed.is_published" class="ml-2 align-middle text-xs font-normal text-accent">publicada</span></h2>
                <p class="mt-1 text-sm text-white/50">{{ viewed.slide_count }} láminas · {{ formatSize(viewed.size_bytes) }} · {{ formatDate(viewed.created_at) }}</p>
              </div>
              <div class="flex flex-wrap gap-2 text-sm">
                <a :href="viewed.entry_url" target="_blank" rel="noopener" class="rounded-xl border border-white/15 px-4 py-2">Vista previa <i class="pi pi-external-link ml-1 text-xs"></i></a>
                <a :href="viewed.pdf_url" target="_blank" rel="noopener" class="rounded-xl border border-white/15 px-4 py-2">PDF</a>
                <button v-if="!viewed.is_published" :disabled="busy" class="rounded-xl bg-accent px-4 py-2 font-semibold text-night disabled:opacity-40" @click="publish(viewed)">{{ selected.published_version_number && viewed.number < selected.published_version_number ? 'Restaurar esta versión' : 'Publicar esta versión' }}</button>
              </div>
            </div>
            <div class="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              <a v-for="slide in viewed.slides" :key="slide.index" :href="viewed.entry_url" target="_blank" rel="noopener" class="group">
                <img :src="slide.thumb_url" :alt="slide.title" class="aspect-video w-full rounded-lg border border-white/10 object-cover transition group-hover:border-accent/50" loading="lazy" />
                <span class="mt-1.5 block truncate text-xs text-white/50">{{ slide.index }}. {{ slide.title }}</span>
              </a>
            </div>
            <div v-if="viewed.warnings.length" class="mt-6 rounded-xl bg-amber-200/5 p-4 text-sm text-amber-100/80">
              <p class="font-semibold text-amber-200">Avisos al empaquetar</p>
              <ul class="mt-2 list-disc space-y-1 pl-5"><li v-for="item in viewed.warnings" :key="item">{{ item }}</li></ul>
            </div>
          </section>

          <section class="glass-card mt-7 overflow-x-auto rounded-3xl p-6 sm:p-8">
            <h2 class="text-xl font-semibold">Historial</h2>
            <table class="mt-5 w-full min-w-[640px] text-left text-sm">
              <thead class="text-xs uppercase tracking-wider text-white/40"><tr><th class="pb-3">Versión</th><th class="pb-3">Fecha</th><th class="pb-3">Qué cambió</th><th class="pb-3">Láminas</th><th class="pb-3 text-right">Acciones</th></tr></thead>
              <tbody class="divide-y divide-white/8">
                <tr v-for="version in selected.versions" :key="version.id" :class="viewed?.id === version.id ? 'bg-white/[.03]' : ''">
                  <td class="py-3 pr-3"><b>v{{ version.number }}</b><span v-if="version.is_published" class="ml-2 rounded-full bg-accent/10 px-2 py-0.5 text-xs text-accent">publicada</span></td>
                  <td class="py-3 pr-3 text-white/55">{{ formatDate(version.created_at) }}<span v-if="version.uploaded_by" class="block text-xs text-white/35">{{ version.uploaded_by }}</span></td>
                  <td class="py-3 pr-3 text-white/70">{{ version.note || '—' }}<span v-if="version.warnings.length" class="ml-2 text-xs text-amber-200">{{ version.warnings.length }} aviso{{ version.warnings.length === 1 ? '' : 's' }}</span></td>
                  <td class="py-3 pr-3 text-white/55">{{ version.slide_count }}</td>
                  <td class="py-3 text-right whitespace-nowrap">
                    <button class="text-white/70 hover:text-white" @click="viewedVersionId = version.id">Ver</button>
                    <button v-if="!version.is_published" :disabled="busy" class="ml-4 text-accent disabled:opacity-40" @click="publish(version)">{{ selected.published_version_number && version.number < selected.published_version_number ? 'Restaurar' : 'Publicar' }}</button>
                    <button v-if="!version.is_published" :disabled="busy" class="ml-4 text-red-300 disabled:opacity-40" @click="removeVersion(version)"><i class="pi pi-trash"></i><span class="sr-only">Borrar versión {{ version.number }}</span></button>
                  </td>
                </tr>
              </tbody>
            </table>
          </section>

          <form class="glass-card mt-7 grid gap-5 rounded-3xl p-6 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end sm:p-8" @submit.prevent="saveSettings">
            <label class="admin-label">Producto ligado
              <select v-model="settings.project_id" class="admin-input"><option :value="null">Ninguno</option><option v-for="project in projects" :key="project.id" :value="project.id">{{ project.name }}</option></select>
            </label>
            <label class="admin-label w-28">Orden<input v-model.number="settings.sort_order" type="number" min="0" class="admin-input" /></label>
            <label class="flex items-center gap-3 pb-3 text-sm"><input v-model="settings.featured" type="checkbox" /> Destacado</label>
            <button :disabled="busy" class="rounded-xl border border-white/15 px-5 py-3 text-sm disabled:opacity-40">Guardar ajustes</button>
          </form>
        </template>
      </div>
    </section>
  </div>
</template>
