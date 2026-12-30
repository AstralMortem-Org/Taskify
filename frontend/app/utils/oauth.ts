import type { OAuthAccount } from '~/types/api'

export const oauthProviders: Record<OAuthAccount['provider'], { label: string, icon: string }> = {
  github: { label: 'GitHub', icon: 'i-simple-icons-github' },
  google: { label: 'Google', icon: 'i-simple-icons-google' }
}
