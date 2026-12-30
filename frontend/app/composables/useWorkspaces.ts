import type { ListedBoard, Workspace } from '~/types/api'

export function useWorkspaces() {
  const api = useApi()
  const workspaces = useState<Workspace[] | null>('workspaces', () => null)

  async function load() {
    workspaces.value = await api<Workspace[]>('/workspaces')
  }

  async function create(name: string) {
    const workspace = await api<Workspace>('/workspaces', { method: 'POST', body: { name } })
    workspaces.value?.push(workspace)
    return workspace
  }

  async function update(path: string, id: string, body: object) {
    const updated = await api<Workspace>(path, { method: 'PUT', body })
    const listed = workspaces.value?.find(workspace => workspace.id === id)
    if (listed) Object.assign(listed, updated)
  }

  function rename(id: string, name: string) {
    return update(`/workspaces/${id}`, id, { name })
  }

  function setTimeRules(id: string, rules: Pick<Workspace, 'workday_minutes' | 'members_see_time'>) {
    return update(`/workspaces/${id}/time-rules`, id, rules)
  }

  async function remove(id: string) {
    await api(`/workspaces/${id}`, { method: 'DELETE' })
    workspaces.value = workspaces.value?.filter(workspace => workspace.id !== id) ?? null
  }

  return { workspaces, load, create, rename, setTimeRules, remove }
}

export interface BoardGroup {
  // null: boards of workspaces the user is not in.
  workspace: Workspace | null
  name: string
  boards: ListedBoard[]
  canCreate: boolean
}

// Boards by workspace, as the navigation and the home page show them; null while loading.
export function useBoardGroups() {
  const { workspaces } = useWorkspaces()
  const { boards } = useBoards()

  return computed<BoardGroup[] | null>(() => {
    const all = boards.value
    if (!workspaces.value || !all) return null
    const groups: BoardGroup[] = workspaces.value.map(workspace => ({
      workspace,
      name: workspace.name,
      boards: all.filter(board => board.workspace_id === workspace.id),
      canCreate: workspace.role !== 'viewer'
    }))
    // The first board brings a workspace with it.
    if (!groups.some(group => group.canCreate)) groups.unshift({ workspace: null, name: t('nav.myWorkspace'), boards: [], canCreate: true })
    const known = new Set(workspaces.value.map(workspace => workspace.id))
    const shared = all.filter(board => !known.has(board.workspace_id))
    if (shared.length) groups.push({ workspace: null, name: t('nav.sharedWithMe'), boards: shared, canCreate: false })
    return groups
  })
}
