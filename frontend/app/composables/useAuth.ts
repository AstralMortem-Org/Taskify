import type { OAuthUrl, Tokens, User } from '~/types/api'

const OAUTH_STATE_KEY = 'oauth_state'
const OAUTH_REDIRECT_KEY = 'oauth_redirect'

let refreshing: Promise<boolean> | null = null

// One pair of refs for the whole app: separate useCookie() refs only sync later,
// so a request right after a login or refresh would still send the old token.
let tokens: ReturnType<typeof createTokens> | undefined

function createTokens() {
  return {
    accessToken: useCookie<string | null>('access_token', { sameSite: 'strict' }),
    refreshToken: useCookie<string | null>('refresh_token', { sameSite: 'strict', maxAge: 60 * 60 * 24 * 14 })
  }
}

export function useAuth() {
  const { accessToken, refreshToken } = tokens ??= createTokens()
  const user = useState<User | null>('auth:user', () => null)
  const { apiBase } = useRuntimeConfig().public

  function setTokens(issued: Tokens) {
    accessToken.value = issued.access_token
    refreshToken.value = issued.refresh_token
  }

  function clear() {
    accessToken.value = null
    refreshToken.value = null
    user.value = null
  }

  // Concurrent 401s share one refresh call.
  function refresh() {
    if (!refreshToken.value) return Promise.resolve(false)
    refreshing ??= $fetch<Tokens>('/auth/refresh', {
      baseURL: apiBase,
      method: 'POST',
      body: { refresh_token: refreshToken.value }
    }).then((issued) => {
      setTokens(issued)
      return true
    }, () => {
      const expired = !!user.value
      clear()
      if (expired) navigateTo({ path: '/auth/login', query: { redirect: useRoute().fullPath } })
      return false
    }).finally(() => {
      refreshing = null
    })
    return refreshing
  }

  async function fetchUser() {
    if (!accessToken.value && !refreshToken.value) return
    user.value = await useApi()<User>('/auth/me').catch(() => null)
  }

  async function login(body: { login: string, password: string }) {
    setTokens(await useApi()<Tokens>('/auth/login', { method: 'POST', body }))
    await fetchUser()
  }

  async function register(body: { email: string, password: string, username: string, full_name: string }) {
    setTokens(await useApi()<Tokens>('/auth/register', { method: 'POST', body }))
    await fetchUser()
  }

  async function startOAuth(provider: string, redirect: string) {
    const { authorization_url, state } = await useApi()<OAuthUrl>(`/auth/oauth/${provider}/authorize`)
    sessionStorage.setItem(OAUTH_STATE_KEY, state)
    sessionStorage.setItem(OAUTH_REDIRECT_KEY, redirect)
    await navigateTo(authorization_url, { external: true })
  }

  // Resolves to where the user was going.
  async function completeOAuth(provider: string, code: string, state: string) {
    // The state must come from this browser, or a stranger's link could sign us in to their account.
    const expected = sessionStorage.getItem(OAUTH_STATE_KEY)
    sessionStorage.removeItem(OAUTH_STATE_KEY)
    if (!state || state !== expected) throw new Error('OAuth state mismatch')
    setTokens(await useApi()<Tokens>(`/auth/oauth/${provider}/callback`, { method: 'POST', body: { code, state } }))
    await fetchUser()
    return safeRedirect(sessionStorage.getItem(OAUTH_REDIRECT_KEY))
  }

  async function logout(redirect?: string) {
    if (refreshToken.value) {
      await useApi()('/auth/logout', { method: 'POST', body: { refresh_token: refreshToken.value } }).catch(() => {})
    }
    clear()
    clearNuxtState(['workspaces', 'boards', 'board', 'card', 'archive', 'aside', 'plan', 'filter', 'notifications', 'timers'])
    await navigateTo({ path: '/auth/login', query: { redirect } })
  }

  return {
    user,
    accessToken,
    loggedIn: computed(() => !!user.value),
    refresh,
    fetchUser,
    login,
    register,
    startOAuth,
    completeOAuth,
    logout
  }
}
