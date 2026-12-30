import type { FormError } from '@nuxt/ui'

// Mirrors NewPassword in backend/src/users/presentation/schemas.py
const MIN_LENGTH = 6

// Use with validate-on ['input']: an error vanishing on blur moves the submit button away from under the click.
export function newPasswordErrors(field: string, password = '', confirm = ''): FormError[] {
  const errors: FormError[] = []
  if (password.length < MIN_LENGTH) errors.push({ name: field, message: `Use at least ${MIN_LENGTH} characters` })
  if (confirm !== password) errors.push({ name: 'confirm', message: 'Passwords do not match' })
  return errors
}
