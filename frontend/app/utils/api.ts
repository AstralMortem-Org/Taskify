import type { ApiErrorBody, Person } from '~/types/api'

export function apiErrorMessage(err: unknown, fallback = t('error.other')) {
  const { $i18n } = useNuxtApp()
  const data = (err as { data?: ApiErrorBody })?.data
  if (Array.isArray(data?.detail)) return t('apiError.invalid_input')
  const code = data?.error?.code === 'user_already_exists'
    ? 'username' in data.error.extra ? 'username_taken' : 'email_taken'
    : data?.error?.code
  return code && $i18n.te(`apiError.${code}`, $i18n.defaultLocale) ? t(`apiError.${code}`) : fallback
}

// Only same-app paths, so ?redirect= can't send users off-site.
export function safeRedirect(path: unknown, fallback = '/') {
  return typeof path === 'string' && path.startsWith('/') && !path.startsWith('//') ? path : fallback
}

export function personName(person: Person) {
  return person.full_name || person.username
}

// Full address of something on the API, for use outside of this app.
export function apiAddress(path: string) {
  return new URL(useRuntimeConfig().public.apiBase + path, location.origin).href
}

export function avatarSrc(person: Person) {
  return person.avatar_url ? apiSrc(person.avatar_url) : undefined
}

// The backend gives paths on its own origin, which is ours unless apiBase says otherwise.
export function apiSrc(path: string) {
  return new URL(path, new URL(useRuntimeConfig().public.apiBase, location.origin)).href
}
