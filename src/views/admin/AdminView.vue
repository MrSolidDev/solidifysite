<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BrandMark from '@/components/brand/BrandMark.vue'
import { authApi, type AdminUser } from '@/services/admin'
import DossiersPanel from './DossiersPanel.vue'
import ProjectsPanel from './ProjectsPanel.vue'

type Tab = 'productos' | 'dossiers'

const route = useRoute()
const router = useRouter()
const user = ref<AdminUser | null>(null)
const checkingSession = ref(true)
const busy = ref(false)
const error = ref('')
const loginForm = reactive({ email: '', password: '' })
const tab = ref<Tab>(route.query.tab === 'dossiers' ? 'dossiers' : 'productos')
const tabs: Array<{ id: Tab; label: string; icon: string }> = [
  { id: 'productos', label: 'Productos', icon: 'pi pi-box' },
  { id: 'dossiers', label: 'Dossiers', icon: 'pi pi-images' },
]

function openTab(id: Tab) {
  tab.value = id
  router.replace({ query: id === 'productos' ? {} : { tab: id } })
}

async function login() {
  busy.value = true; error.value = ''
  try { user.value = await authApi.login(loginForm.email, loginForm.password); loginForm.password = '' }
  catch (reason) { error.value = reason instanceof Error ? reason.message : 'No fue posible iniciar sesión.' }
  finally { busy.value = false }
}

async function logout() {
  try { await authApi.logout() } finally { user.value = null }
}

onMounted(async () => {
  try { user.value = await authApi.me() } catch { user.value = null } finally { checkingSession.value = false }
})
</script>

<template>
  <main class="min-h-screen bg-night text-white">
    <div v-if="checkingSession" class="grid min-h-screen place-items-center"><i class="pi pi-spin pi-spinner text-3xl text-accent"></i></div>
    <section v-else-if="!user" class="grid min-h-screen place-items-center px-5">
      <form class="glass-card w-full max-w-md rounded-3xl p-8" @submit.prevent="login">
        <RouterLink :to="{ name: 'home' }" class="text-sm text-white/50"><i class="pi pi-arrow-left mr-2"></i>Volver al sitio</RouterLink>
        <p class="eyebrow mt-10">Solidify CMS</p><h1 class="mt-3 text-3xl font-semibold">Administración</h1>
        <label class="mt-8 block text-sm">Correo<input v-model="loginForm.email" type="email" autocomplete="username" required class="admin-input mt-2" /></label>
        <label class="mt-5 block text-sm">Contraseña<input v-model="loginForm.password" type="password" autocomplete="current-password" minlength="8" required class="admin-input mt-2" /></label>
        <p v-if="error" class="mt-4 text-sm text-red-300">{{ error }}</p>
        <button :disabled="busy" class="mt-7 w-full rounded-xl bg-accent px-5 py-3 font-semibold text-night disabled:opacity-50">{{ busy ? 'Ingresando…' : 'Ingresar' }}</button>
      </form>
    </section>

    <template v-else>
      <header class="border-b border-white/8 bg-deep">
        <div class="mx-auto flex h-20 max-w-[1500px] items-center justify-between gap-4 px-5">
          <div class="flex items-center gap-3"><BrandMark class="size-9" /><b class="wordmark">solidify</b><span class="text-xs text-white/40">CMS</span></div>
          <div class="flex items-center gap-4"><RouterLink :to="{ name: 'home' }" target="_blank" class="text-sm text-white/55">Ver sitio <i class="pi pi-external-link ml-1"></i></RouterLink><button class="text-sm text-accent" @click="logout">Salir</button></div>
        </div>
        <nav class="mx-auto flex max-w-[1500px] gap-1 px-5" aria-label="Secciones del CMS">
          <button v-for="item in tabs" :key="item.id" class="flex h-14 items-center gap-2 border-b-2 px-4 text-sm transition" :class="tab === item.id ? 'border-accent text-white' : 'border-transparent text-white/50 hover:text-white/80'" :aria-current="tab === item.id ? 'page' : undefined" @click="openTab(item.id)">
            <i :class="item.icon"></i>{{ item.label }}
          </button>
        </nav>
      </header>
      <div class="mx-auto max-w-[1500px]">
        <ProjectsPanel v-if="tab === 'productos'" @open-dossiers="openTab('dossiers')" />
        <DossiersPanel v-else />
      </div>
    </template>
  </main>
</template>

<style>
/* Estilos compartidos por los paneles del CMS. */
.admin-label { display: block; font-size: .8rem; color: rgba(255, 255, 255, .62); }
.admin-input { display: block; width: 100%; margin-top: .5rem; border: 1px solid rgba(255, 255, 255, .12); border-radius: .75rem; background: rgba(255, 255, 255, .045); padding: .75rem .9rem; color: white; outline: none; }
.admin-input:focus { border-color: color-mix(in srgb, var(--color-accent) 65%, transparent); }
select.admin-input option { background: #13152a; }
.admin-notice { border-radius: .75rem; background: color-mix(in srgb, var(--color-accent) 10%, transparent); padding: 1rem; font-size: .875rem; color: var(--color-accent-soft); }
.admin-error { border-radius: .75rem; background: rgba(252, 165, 165, .1); padding: 1rem; font-size: .875rem; color: #fecaca; }
</style>
