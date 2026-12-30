import type { DropdownMenuItem } from '@nuxt/ui'

// Light, dark or as the device has it, as menu items.
export function useThemes() {
  const mode = useColorMode()
  const themes = [['system', 'i-lucide-monitor'], ['light', 'i-lucide-sun'], ['dark', 'i-lucide-moon']] as const

  return computed<DropdownMenuItem[]>(() => themes.map(([theme, icon]) => ({
    label: t(`common.${theme}`),
    icon,
    type: 'checkbox',
    checked: mode.preference === theme,
    onSelect: () => {
      mode.preference = theme
    }
  })))
}
