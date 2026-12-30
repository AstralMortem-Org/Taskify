import type { Board, BoardFields, Boards } from '~/types/api'

// The boards listed in the navigation and on the home page.
export function useBoards() {
  const api = useApi()
  const boards = useState<Boards | null>('boards', () => null)

  async function load() {
    boards.value = await api<Boards>('/boards')
  }

  async function create(body: BoardFields) {
    const board = await api<Board>('/boards', { method: 'POST', body })
    boards.value?.owned.unshift(board)
    return board
  }

  async function edit(id: string, body: BoardFields) {
    const board = await api<Board>(`/boards/${id}`, { method: 'PUT', body })
    for (const listed of [...boards.value?.owned ?? [], ...boards.value?.joined ?? []]) {
      if (listed.id === id) Object.assign(listed, board)
    }
    const { board: open } = useBoard()
    if (open.value?.id === id) Object.assign(open.value, board)
  }

  async function remove(id: string) {
    await api(`/boards/${id}`, { method: 'DELETE' })
    if (boards.value) boards.value.owned = boards.value.owned.filter(board => board.id !== id)
  }

  return { boards, load, create, edit, remove }
}
