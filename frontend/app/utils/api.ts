import type { ApiErrorBody, Person } from '~/types/api'

export function apiErrorMessage(err: unknown, fallback = 'Something went wrong') {
  const data = (err as { data?: ApiErrorBody })?.data
  if (data?.error?.code === 'user_already_exists') {
    return `This ${'username' in data.error.extra ? 'username' : 'email'} is already taken`
  }
  if (data?.error?.code === 'attachment_too_large') return 'Files can be up to 10 MB'
  const detail = data?.detail
  const message = data?.error?.code ?? (Array.isArray(detail) ? detail[0]?.msg : detail)
  if (!message) return fallback
  // invalid_credentials -> Invalid credentials
  const text = message.replaceAll('_', ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

// Only same-app paths, so ?redirect= can't send users off-site.
export function safeRedirect(path: unknown, fallback = '/') {
  return typeof path === 'string' && path.startsWith('/') && !path.startsWith('//') ? path : fallback
}

export function personName(person: Person) {
  return person.full_name || person.username
}

export function avatarSrc(person: Person) {
  // avatar_url is a path on the API's origin, which is ours unless apiBase says otherwise.
  if (!person.avatar_url) return undefined
  return new URL(person.avatar_url, new URL(useRuntimeConfig().public.apiBase, location.origin)).href
}
