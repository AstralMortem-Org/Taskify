const RETRY_MS = 3000

// Follows the open board and the user's notifications while the tab is visible. The server only
// says what has changed; the tab then loads it as usual. Call it once, from the layout.
export function useLive() {
  const { accessToken, refresh: refreshToken } = useAuth()
  const { board, refresh: refreshBoard } = useBoard()
  const { load: loadNotifications } = useNotifications()
  const { load: loadTimers } = useTimers()
  const { apiBase } = useRuntimeConfig().public

  const visible = ref(true)
  const boardId = computed(() => board.value?.id)
  let followed: string | undefined // the board that may have changed while not connected
  let connection: AbortController | undefined

  function loadOwn() {
    loadNotifications().catch(() => {})
    loadTimers().catch(() => {})
  }

  function onEvent(topic: string) {
    if (topic.startsWith('user:')) loadOwn()
    else refreshBoard()
  }

  async function listen(id: string | undefined, signal: AbortSignal) {
    while (!signal.aborted) {
      try {
        const response = await fetch(`${apiBase}/events${id ? `?board_id=${id}` : ''}`, {
          headers: { Authorization: `Bearer ${accessToken.value}` },
          signal
        })
        if (response.status === 401 && !await refreshToken()) return
        if (response.status === 404) return
        if (response.ok && response.body) {
          loadOwn()
          if (id && followed === id) refreshBoard()
          followed = id
          await read(response.body, onEvent)
        }
      } catch {
        // Aborted, or the connection was lost.
      }
      if (!signal.aborted) await new Promise(resolve => setTimeout(resolve, RETRY_MS))
    }
  }

  function onVisibility() {
    visible.value = document.visibilityState === 'visible'
  }

  onMounted(() => {
    document.addEventListener('visibilitychange', onVisibility)
    watch([boardId, visible], ([id, isVisible]) => {
      connection?.abort()
      // Hidden tabs let go, as browsers allow only a few connections to one server.
      if (!isVisible) return
      connection = new AbortController()
      listen(id, connection.signal)
    }, { immediate: true })
  })
  onUnmounted(() => {
    document.removeEventListener('visibilitychange', onVisibility)
    connection?.abort()
  })
}

async function read(body: ReadableStream<Uint8Array>, onEvent: (topic: string) => void) {
  const reader = body.getReader()
  const decoder = new TextDecoder()
  let rest = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) return
    const lines = (rest + decoder.decode(value, { stream: true })).split('\n')
    rest = lines.pop()!
    for (const line of lines) {
      if (line.startsWith('data: ')) onEvent(line.slice(6))
    }
  }
}
