<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { adminApi, type ProjectPayload } from '@/services/admin'
import type { Project, Technology } from '@/types/content'

const emit = defineEmits<{ openDossiers: [] }>()

const busy = ref(false)
const message = ref('')
const error = ref('')
const projects = ref<Project[]>([])
const technologies = ref<Technology[]>([])
const selectedId = ref<string | null>(null)
const technologyForm = reactive({ name: '' })

const emptyProject = (): ProjectPayload => ({
  slug: '', name: '', tagline: null, short_description: null,
  status: 'En desarrollo', project_url: null, repository_url: null, featured: false,
  publication_status: 'draft', technology_ids: [],
})
const form = reactive<ProjectPayload>(emptyProject())
const selected = computed(() => projects.value.find((item) => item.id === selectedId.value) ?? null)

const statusLabel: Record<string, string> = { draft: 'Borrador', published: 'Publicado', archived: 'Archivado' }

function slugify(value: string) {
  return value.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
}
function nullable(value: string | null) { return value?.trim() || null }
function clearNotices() { message.value = ''; error.value = '' }
function fail(reason: unknown, fallback: string) { error.value = reason instanceof Error ? reason.message : fallback }

async function load(preferredId?: string) {
  const [projectData, technologyData] = await Promise.all([adminApi.projects(), adminApi.technologies()])
  projects.value = projectData
  technologies.value = technologyData
  if (preferredId) select(preferredId)
}

function startNew() {
  selectedId.value = null
  Object.assign(form, emptyProject())
  clearNotices()
}

function select(id: string) {
  const project = projects.value.find((item) => item.id === id)
  if (!project) return
  selectedId.value = id
  Object.assign(form, {
    slug: project.slug, name: project.name, tagline: project.tagline, short_description: project.short_description,
    status: project.status, project_url: project.project_url, repository_url: project.repository_url,
    featured: project.featured, publication_status: project.publication_status,
    technology_ids: project.technologies.map((item) => item.id),
  })
  clearNotices()
}

async function save() {
  busy.value = true; clearNotices()
  try {
    const payload = {
      ...form,
      tagline: nullable(form.tagline), short_description: nullable(form.short_description), status: nullable(form.status),
      project_url: nullable(form.project_url), repository_url: nullable(form.repository_url),
    }
    const saved = selectedId.value ? await adminApi.updateProject(selectedId.value, payload) : await adminApi.createProject(payload)
    await load(saved.id)
    message.value = 'Producto guardado.'
  } catch (reason) { fail(reason, 'No fue posible guardar.') }
  finally { busy.value = false }
}

async function remove() {
  if (!selectedId.value || !confirm('¿Eliminar este producto? Su presentación (dossier) se conserva, sin producto ligado.')) return
  busy.value = true; clearNotices()
  try { await adminApi.deleteProject(selectedId.value); await load(); startNew(); message.value = 'Producto eliminado.' }
  catch (reason) { fail(reason, 'No fue posible eliminar.') }
  finally { busy.value = false }
}

async function addTechnology() {
  const name = technologyForm.name.trim()
  if (!name) return
  busy.value = true; clearNotices()
  try {
    const created = await adminApi.createTechnology(name, slugify(name))
    technologies.value.push(created)
    form.technology_ids.push(created.id)
    technologyForm.name = ''
  } catch (reason) { fail(reason, 'No fue posible crear la tecnología.') }
  finally { busy.value = false }
}

onMounted(() => load().catch((reason) => fail(reason, 'No fue posible cargar los productos.')))
</script>

<template>
  <div class="grid lg:grid-cols-[300px_1fr]">
    <aside class="border-b border-white/8 bg-deep p-5 lg:min-h-[calc(100vh-8.5rem)] lg:border-r lg:border-b-0">
      <button class="w-full rounded-xl bg-accent px-4 py-3 font-semibold text-night" @click="startNew"><i class="pi pi-plus mr-2"></i>Nuevo producto</button>
      <div class="mt-6 space-y-2">
        <button v-for="project in projects" :key="project.id" class="w-full rounded-xl p-4 text-left transition" :class="selectedId === project.id ? 'bg-white/10' : 'hover:bg-white/5'" @click="select(project.id)">
          <span class="block font-medium">{{ project.name }}</span>
          <span class="mt-1 flex items-center gap-2 text-xs text-white/40">
            <span>{{ statusLabel[project.publication_status] }}</span>
            <span v-if="project.dossier" class="text-accent">· con presentación</span>
          </span>
        </button>
      </div>
    </aside>

    <section class="p-5 sm:p-8 lg:p-10">
      <div class="mx-auto max-w-5xl">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div><p class="eyebrow">{{ selectedId ? 'Editar producto' : 'Nuevo producto' }}</p><h1 class="mt-2 text-3xl font-semibold">{{ form.name || 'Sin título' }}</h1></div>
          <button v-if="selectedId" class="text-sm text-red-300" @click="remove">Eliminar producto</button>
        </div>
        <p v-if="message" class="admin-notice mt-6">{{ message }}</p>
        <p v-if="error" class="admin-error mt-6">{{ error }}</p>

        <div v-if="selected" class="glass-card mt-7 flex flex-wrap items-center gap-5 rounded-3xl p-5">
          <img v-if="selected.dossier" :src="selected.dossier.cover_url" alt="" class="h-20 w-36 rounded-xl object-cover" />
          <div class="min-w-0 flex-1">
            <p class="text-sm font-semibold">Presentación</p>
            <p v-if="selected.dossier" class="mt-1 text-sm text-white/55">Publicada · {{ selected.dossier.slide_count }} láminas</p>
            <p v-else class="mt-1 text-sm text-white/55">Sin presentación publicada: no aparece en el catálogo del sitio. Sube su paquete en la pestaña Dossiers; se liga solo si usa el mismo slug ({{ selected.slug }}).</p>
          </div>
          <a v-if="selected.dossier" :href="selected.dossier.entry_url" target="_blank" rel="noopener" class="text-sm text-accent">Ver <i class="pi pi-external-link ml-1 text-xs"></i></a>
          <button class="rounded-xl border border-white/15 px-4 py-2 text-sm" @click="emit('openDossiers')">Ir a Dossiers</button>
        </div>

        <form class="glass-card mt-7 grid gap-5 rounded-3xl p-6 sm:grid-cols-2 sm:p-8" @submit.prevent="save">
          <label class="admin-label">Nombre<input v-model="form.name" required maxlength="200" class="admin-input" @blur="!form.slug && (form.slug = slugify(form.name))" /></label>
          <label class="admin-label">Slug<input v-model="form.slug" required pattern="[a-z0-9]+(?:-[a-z0-9]+)*" class="admin-input" /></label>
          <label class="admin-label sm:col-span-2">Frase<input v-model="form.tagline" maxlength="300" class="admin-input" /></label>
          <label class="admin-label sm:col-span-2">Descripción corta<textarea v-model="form.short_description" rows="3" class="admin-input"></textarea></label>
          <label class="admin-label">Estado<input v-model="form.status" maxlength="100" class="admin-input" /></label>
          <label class="admin-label">Publicación<select v-model="form.publication_status" class="admin-input"><option value="draft">Borrador</option><option value="published">Publicado</option><option value="archived">Archivado</option></select></label>
          <label class="admin-label">URL del producto<input v-model="form.project_url" type="url" class="admin-input" /></label>
          <label class="admin-label">Repositorio<input v-model="form.repository_url" type="url" class="admin-input" /></label>
          <label class="flex items-center gap-3 text-sm"><input v-model="form.featured" type="checkbox" /> Producto destacado</label>
          <fieldset class="sm:col-span-2">
            <legend class="admin-label">Tecnologías</legend>
            <div class="mt-3 flex flex-wrap gap-3"><label v-for="technology in technologies" :key="technology.id" class="rounded-full border border-white/10 px-3 py-2 text-xs"><input v-model="form.technology_ids" type="checkbox" :value="technology.id" class="mr-2" />{{ technology.name }}</label></div>
            <div class="mt-4 flex gap-2"><input v-model="technologyForm.name" placeholder="Nueva tecnología" class="admin-input mt-0" @keydown.enter.prevent="addTechnology" /><button type="button" class="rounded-xl border border-white/15 px-4 text-sm" @click="addTechnology">Agregar</button></div>
          </fieldset>
          <button :disabled="busy" class="rounded-xl bg-accent px-5 py-3 font-semibold text-night disabled:opacity-50 sm:col-span-2">Guardar producto</button>
        </form>
      </div>
    </section>
  </div>
</template>
