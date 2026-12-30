import type { Board, BoardFields, ListedBoard, NewBoardFields } from '~/types/api'

// The boards listed in the navigation and on the home page.
export function useBoards() {
  const api = useApi()
  const boards = useState<ListedBoard[] | null>('boards', () => null)
  const { load: loadWorkspaces } = useWorkspaces()

  async function load() {
    const [listed] = await Promise.all([api<ListedBoard[]>('/boards'), loadWorkspaces()])
    boards.value = listed
  }

  async function create(body: NewBoardFields) {
    const board = await api<Board>('/boards', { method: 'POST', body })
    await load() // the first board brings a workspace with it
    return board
  }

  function update(board: Board) {
    const listed = boards.value?.find(item => item.id === board.id)
    if (listed) Object.assign(listed, board)
    const { board: open } = useBoard()
    if (open.value?.id === board.id) Object.assign(open.value, board)
  }

  async function edit(id: string, body: BoardFields) {
    update(await api<Board>(`/boards/${id}`, { method: 'PUT', body }))
  }

  async function setBackgroundImage(id: string, file: File | null) {
    const body = new FormData()
    if (file) body.append('file', file)
    update(await api<Board>(`/boards/${id}/background-image`, file ? { method: 'PUT', body } : { method: 'DELETE' }))
  }

  async function moveToWorkspace(id: string, workspaceId: string) {
    update(await api<Board>(`/boards/${id}/workspace`, { method: 'PUT', body: { workspace_id: workspaceId } }))
    const { board: open, load: reload } = useBoard()
    if (open.value?.id === id) await reload(id) // other people can open it now
  }

  async function remove(id: string) {
    await api(`/boards/${id}`, { method: 'DELETE' })
    boards.value = boards.value?.filter(board => board.id !== id) ?? null
  }

  return { boards, load, create, edit, setBackgroundImage, moveToWorkspace, remove }
}
