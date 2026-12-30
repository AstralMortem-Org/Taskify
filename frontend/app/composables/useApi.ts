type Options = NonNullable<Parameters<typeof $fetch>[1]>

// $fetch against the backend with the bearer token; retries once after refreshing an expired token.
export function useApi() {
  const auth = useAuth()
  const { apiBase } = useRuntimeConfig().public

  const request = <T>(path: string, opts: Options) => $fetch<T>(path, {
    baseURL: apiBase,
    ...opts,
    headers: {
      ...opts.headers as Record<string, string>,
      ...(auth.accessToken.value && { Authorization: `Bearer ${auth.accessToken.value}` })
    }
  })

  return async <T = unknown>(path: string, opts: Options = {}): Promise<T> => {
    try {
      return await request<T>(path, opts)
    } catch (err) {
      if ((err as { statusCode?: number }).statusCode !== 401 || !(await auth.refresh())) throw err
      return request<T>(path, opts)
    }
  }
}
