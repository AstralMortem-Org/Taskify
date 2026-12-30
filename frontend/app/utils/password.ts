import type { FormError } from '@nuxt/ui'

// Mirrors NewPassword in backend/src/users/presentation/schemas.py
const MIN_LENGTH = 6

// Use with validate-on ['input']: an error vanishing on blur moves the submit button away from under the click.
export function newPasswordErrors(field: string, password = '', confirm = ''): FormError[] {
  const errors: FormError[] = []
  if (password.length < MIN_LENGTH) errors.push({ name: field, message: t('auth.tooShort', { count: MIN_LENGTH }) })
  if (confirm !== password) errors.push({ name: 'confirm', message: t('auth.mismatch') })
  return errors
}
