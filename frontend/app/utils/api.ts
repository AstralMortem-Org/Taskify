import type { ApiErrorBody, Person } from '~/types/api'

// For errors whose code alone does not tell the user what to do.
const messages: Record<string, string> = {
  another_sprint_active: 'Complete the active sprint first',
  attachment_too_large: 'Files can be up to 10 MB',
  board_is_read_only: 'You can only view this board',
  board_owner_required: 'Only people who manage this board can do that',
  card_archived: 'This card is archived. Restore it first.',
  cannot_create_boards_here: 'You cannot add boards to this workspace',
  email_not_verified: 'An account with this email exists, but the email is not confirmed. Log in with your password and confirm it in your profile first.',
  invitation_closed: 'This invitation has expired or was already used',
  invitation_for_another_email: 'This invitation was sent to another email address',
  import_too_large: 'The file is too large: up to 20 MB and 5000 cards can be imported',
  import_unreadable: 'This does not look like a Trello JSON or Jira CSV export',
  invalid_automation: 'Something this rule uses is no longer on the board',
  invalid_parent: 'Epics hold tasks, and tasks hold subtasks. A card with cards inside cannot change its level.',
  last_workspace_admin: 'A workspace needs at least one admin',
  link_exists: 'These cards are already linked like that',
  link_makes_cycle: 'That link would make the cards wait for each other in a circle',
  too_many_integrations: 'This board has as many of these as it can. Delete one first.',
  webhook_address_refused: 'This address cannot be reached from the internet',
  workspace_admin_required: 'Only admins of the workspace can do that',
  workspace_not_empty: 'Delete or move the boards of this workspace first',
  wrong_sprint_status: 'This sprint has already been started or completed'
}

export function apiErrorMessage(err: unknown, fallback = 'Something went wrong') {
  const data = (err as { data?: ApiErrorBody })?.data
  if (data?.error?.code === 'user_already_exists') {
    return `This ${'username' in data.error.extra ? 'username' : 'email'} is already taken`
  }
  const known = data?.error && messages[data.error.code]
  if (known) return known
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

// Full address of something on the API, for use outside of this app.
export function apiAddress(path: string) {
  return new URL(useRuntimeConfig().public.apiBase + path, location.origin).href
}

export function avatarSrc(person: Person) {
  // avatar_url is a path on the API's origin, which is ours unless apiBase says otherwise.
  if (!person.avatar_url) return undefined
  return new URL(person.avatar_url, new URL(useRuntimeConfig().public.apiBase, location.origin)).href
}
