import { en, uk } from '@nuxt/ui/locale'

// The words of Nuxt UI itself.
export const uiLocales = { en, uk }

type Named = Record<string, string | number>

// $t for scripts and utils as well as templates. `count` picks the plural form.
export function t(key: string, named: Named = {}, count?: number) {
  const { $i18n } = useNuxtApp()
  return count === undefined ? $i18n.t(key, named) : $i18n.t(key, { count, ...named }, count)
}

// The chosen language, as the browser's region writes it: 31/12/2026 in Britain, 12/31/2026 in the USA.
export function dateLocale() {
  const { locale } = useNuxtApp().$i18n
  return navigator.languages.find(language => language.split('-')[0] === locale.value) ?? locale.value
}

export function countOf(count: number, noun: 'card' | 'point') {
  return t(`count.${noun}`, {}, count)
}
