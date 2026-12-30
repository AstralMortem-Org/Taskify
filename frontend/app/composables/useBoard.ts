import type { Board, BoardDetail, BoardList, BoardRole, Card, CardField, CardFields, CardFilter, CardType, Place, SavedView, Sprint, Label, LabelFields, Person } from '~/types/api'

// Moves show on screen before the server knows of them, so a board loaded meanwhile would undo
// them for a moment. While any is under way, refresh() waits for it to finish.
let moving = 0
let moves = 0
let outdated = false
let planLoads = 0

// The board open on the board page.
export function useBoard() {
  const api = useApi()
  const board = useState<BoardDetail | null>('board', () => null)
  // Archived cards, once somebody has asked for them.
  const archive = useState<Card[]>('archive', () => [])
  // Cards to plan, loaded for the backlog.
  const plan = useState<Card[]>('plan', () => [])
  // The card open in the dialog, when it is not on the board: archived, or planned for later.
  const aside = useState<Card | null>('aside', () => null)
  const filter = useState<CardFilter>('filter', emptyFilter)
  const people = computed(() => board.value?.people ?? [])
  const canManage = computed(() => board.value?.right === 'manage')
  const canEdit = computed(() => canManage.value || board.value?.right === 'edit')

  async function load(id: string) {
    if (board.value?.id !== id) {
      board.value = null
      archive.value = []
      plan.value = []
      aside.value = null
      filter.value = emptyFilter()
    }
    board.value = await api<BoardDetail>(`/boards/${id}`)
  }

  // Runs a change already shown on screen; if the server refuses it, shows the truth again.
  async function sync(change: Promise<unknown>) {
    startMove()
    try {
      await change
    } catch (err) {
      if (board.value) await load(board.value.id).catch(() => {})
      throw err
    } finally {
      endMove()
    }
  }

  function startMove() {
    moving++
    moves++
  }

  function endMove() {
    moving--
    if (outdated) refresh()
  }

  // Shows what other people have changed.
  async function refresh() {
    outdated = moving > 0
    const id = board.value?.id
    if (outdated || !id) return
    const before = moves
    try {
      const fresh = await api<BoardDetail>(`/boards/${id}`)
      if (board.value?.id !== id) return
      if (aside.value) loadAside(aside.value.number).catch(() => {
        aside.value = null
      })
      if (moves === before) board.value = fresh
      else if (moving) outdated = true
      else await refresh()
    } catch (err) {
      if ((err as { statusCode?: number }).statusCode === 404 && board.value?.id === id) board.value = null
    }
  }

  // These change who can open the board, which only the server can tell.
  async function setVisibility(changes: Partial<Pick<Board, 'is_public' | 'is_shared'>>) {
    const { id, is_public, is_shared } = board.value!
    await api(`/boards/${id}/visibility`, { method: 'PUT', body: { is_public, is_shared, ...changes } })
    await load(id)
  }

  async function setCardLook(hidden_fields: CardField[]) {
    const { hidden_card_fields } = await api<Board>(`/boards/${board.value!.id}/card-look`, { method: 'PUT', body: { hidden_fields } })
    board.value!.hidden_card_fields = hidden_card_fields
  }

  async function setMember(person: Person, role: BoardRole) {
    const { id } = board.value!
    await api(`/boards/${id}/members/${person.id}`, { method: 'PUT', body: { role } })
    await load(id)
  }

  async function removeMember(person: Person) {
    const { id } = board.value!
    await api(`/boards/${id}/members/${person.id}`, { method: 'DELETE' })
    await load(id)
  }

  async function addList(title: string) {
    board.value!.lists.push(await api<BoardList>(`/boards/${board.value!.id}/lists`, { method: 'POST', body: { title } }))
  }

  async function editList(list: BoardList, changes: Partial<Pick<BoardList, 'title' | 'category' | 'card_limit'>>) {
    const { title, category, card_limit } = { ...list, ...changes }
    await api(`/lists/${list.id}`, { method: 'PUT', body: { title, category, card_limit } })
    Object.assign(list, { title, category, card_limit })
  }

  async function removeList(list: BoardList) {
    await api(`/lists/${list.id}`, { method: 'DELETE' })
    board.value!.lists = board.value!.lists.filter(item => item.id !== list.id)
  }

  // Tells the server where a list already moved on screen now is.
  function saveListPosition(list: BoardList) {
    const position = board.value!.lists.findIndex(item => item.id === list.id)
    return sync(api(`/lists/${list.id}/move`, { method: 'POST', body: { position } }))
  }

  function moveList(list: BoardList, position: number) {
    const others = board.value!.lists.filter(item => item.id !== list.id)
    board.value!.lists = others.toSpliced(position, 0, list)
    return saveListPosition(list)
  }

  async function addCard(list: BoardList, title: string) {
    list.cards.push(await api<Card>(`/lists/${list.id}/cards`, { method: 'POST', body: { title } }))
  }

  async function editCard(card: Card, body: CardFields) {
    const { counts } = card // an edit does not send them back
    Object.assign(card, await api<Card>(`/cards/${card.id}`, { method: 'PUT', body }), { counts })
  }

  async function addLabel(body: LabelFields) {
    const label = await api<Label>(`/boards/${board.value!.id}/labels`, { method: 'POST', body })
    board.value!.labels.push(label)
    return label
  }

  async function editLabel(label: Label, body: LabelFields) {
    Object.assign(label, await api<Label>(`/labels/${label.id}`, { method: 'PUT', body }))
  }

  async function removeLabel(label: Label) {
    await api(`/labels/${label.id}`, { method: 'DELETE' })
    board.value!.labels = board.value!.labels.filter(item => item.id !== label.id)
    for (const card of board.value!.lists.flatMap(list => list.cards)) {
      card.label_ids = card.label_ids.filter(id => id !== label.id)
    }
  }

  function forget(card: Card) {
    for (const list of board.value!.lists) list.cards = list.cards.filter(item => item.id !== card.id)
    plan.value = plan.value.filter(item => item.id !== card.id)
    if (aside.value?.id === card.id) aside.value = null
  }

  async function removeCard(card: Card) {
    await api(`/cards/${card.id}`, { method: 'DELETE' })
    forget(card)
  }

  async function loadAside(number: number) {
    aside.value = await api<Card>(`/boards/${board.value!.id}/cards/${number}`)
  }

  async function loadPlan() {
    const mine = ++planLoads
    const cards = await api<Card[]>(`/boards/${board.value!.id}/plan`)
    if (mine === planLoads) plan.value = cards
  }

  // Straight into a sprint or the backlog, or inside another card.
  async function addPlanned(title: string, body: Partial<Place> & { type?: CardType, parent_id?: string }, listId = board.value!.lists[0]!.id) {
    await api<Card>(`/lists/${listId}/cards`, { method: 'POST', body: { title, ...body } })
    await load(board.value!.id)
  }

  async function planCard(card: Card, place: Place, position?: number) {
    await sync(api(`/cards/${card.id}/plan`, { method: 'PUT', body: { ...place, position } }))
    if (aside.value?.id === card.id) Object.assign(aside.value, place)
    await load(board.value!.id)
  }

  async function addSprint(name: string) {
    await api(`/boards/${board.value!.id}/sprints`, { method: 'POST', body: { name } })
    await load(board.value!.id)
  }

  async function editSprint(sprint: Sprint, body: Omit<Sprint, 'id' | 'status'>, start = false) {
    await api(`/sprints/${sprint.id}`, { method: 'PUT', body })
    if (start) await api(`/sprints/${sprint.id}/start`, { method: 'POST' })
    await load(board.value!.id)
  }

  async function completeSprint(sprint: Sprint, moveOpenTo: string | null) {
    await api(`/sprints/${sprint.id}/complete`, { method: 'POST', body: { move_open_to: moveOpenTo } })
    await load(board.value!.id)
  }

  async function removeSprint(sprint: Sprint) {
    await api(`/sprints/${sprint.id}`, { method: 'DELETE' })
    await load(board.value!.id)
  }

  async function loadArchive() {
    archive.value = await api<Card[]>(`/boards/${board.value!.id}/archive`)
  }

  async function archiveCard(card: Card) {
    await api(`/cards/${card.id}/archive`, { method: 'POST' })
    forget(card)
  }

  async function restoreCard(card: Card) {
    await api(`/cards/${card.id}/restore`, { method: 'POST' })
    await load(board.value!.id) // first, or an open dialog would lose the card for a moment
    archive.value = archive.value.filter(item => item.id !== card.id)
  }

  async function removeArchived(card: Card) {
    await api(`/cards/${card.id}`, { method: 'DELETE' })
    archive.value = archive.value.filter(item => item.id !== card.id)
  }

  async function saveView(name: string) {
    const view = await api<SavedView>(`/boards/${board.value!.id}/views`, { method: 'POST', body: { name, filter: filter.value } })
    board.value!.views.push(view)
  }

  async function removeView(view: SavedView) {
    await api(`/views/${view.id}`, { method: 'DELETE' })
    board.value!.views = board.value!.views.filter(item => item.id !== view.id)
  }

  function saveCardPosition(list: BoardList, card: Card) {
    const position = list.cards.findIndex(item => item.id === card.id)
    return sync(sendMove(card, list, position))
  }

  // A column may complete the card, which makes it a new version.
  async function sendMove(card: Card, list: BoardList, position: number) {
    const { counts } = card
    Object.assign(card, await api<Card>(`/cards/${card.id}/move`, { method: 'POST', body: { list_id: list.id, position } }), { counts })
  }

  function moveCard(card: Card, from: BoardList, to: BoardList) {
    if (!from.cards.some(item => item.id === card.id)) return sendMove(card, to, to.cards.length) // not on the board
    from.cards = from.cards.filter(item => item.id !== card.id)
    to.cards.push(card)
    return saveCardPosition(to, card)
  }

  return {
    board, archive, aside, plan, filter, people, canEdit, canManage, load, refresh, startMove, endMove, setVisibility, setCardLook, setMember, removeMember,
    addList, editList, removeList, saveListPosition, moveList,
    addLabel, editLabel, removeLabel,
    addCard, editCard, removeCard, loadAside, loadPlan, addPlanned, planCard, addSprint, editSprint, completeSprint, removeSprint, loadArchive, archiveCard, restoreCard, removeArchived, saveView, removeView, saveCardPosition, moveCard
  }
}
