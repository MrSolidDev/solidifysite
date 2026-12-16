import { toValue, watchEffect, type MaybeRefOrGetter } from 'vue'

const DEFAULT_TITLE = 'Solidify | Soluciones digitales para empresas'

export function setPageTitle(title?: string | null) {
  document.title = title ? `${title} | Solidify` : DEFAULT_TITLE
}

/** Mantiene el título de la pestaña sincronizado con un valor reactivo (p. ej. el nombre de un producto cargado de la API). */
export function usePageTitle(title: MaybeRefOrGetter<string | null | undefined>) {
  watchEffect(() => {
    const value = toValue(title)
    if (value) setPageTitle(value)
  })
}
