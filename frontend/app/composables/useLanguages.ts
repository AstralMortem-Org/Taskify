import type { DropdownMenuItem } from '@nuxt/ui'

// The languages as menu items.
export function useLanguages() {
  const { locale, locales, setLocale } = useI18n()

  return computed<DropdownMenuItem[]>(() => locales.value.map(({ code, name }) => ({
    label: name,
    type: 'checkbox',
    checked: code === locale.value,
    onSelect: () => {
      setLocale(code)
    }
  })))
}
