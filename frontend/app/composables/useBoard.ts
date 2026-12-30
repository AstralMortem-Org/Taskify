import type { Board, BoardDetail, BoardList, Card, CardFields, Label, LabelFields, Person } from '~/types/api'

// The board open on the board page.
export function useBoard() {
  const api = useApi()
  const { user } = useAuth()
  const board = useState<BoardDetail | null>('board', () => null)
  const people = computed(() => board.value ? [board.value.owner, ...board.value.members] : [])
  const isOwner = computed(() => !!board.value && board.value.owner_id === user.value?.id)

  async function load(id: string) {
    if (board.value?.id !== id) board.value = null
    board.value = await api<BoardDetail>(`/boards/${id}`)
  }

  // Runs a change already shown on screen; if the server refuses it, shows the truth again.
  async function sync(change: Promise<unknown>) {
    try {
      await change
    } catch (err) {
      if (board.value) await load(board.value.id).catch(() => {})
      throw err
    }
  }

  async function setVisibility(isPublic: boolean) {
    const id = board.value!.id
    Object.assign(board.value!, await api<Board>(`/boards/${id}/visibility`, { method: 'PUT', body: { is_public: isPublic } }))
  }

  async function addMember(person: Person) {
    await api(`/boards/${board.value!.id}/members/${person.id}`, { method: 'PUT' })
    board.value!.members.push(person)
  }

  async function removeMember(person: Person) {
    await api(`/boards/${board.value!.id}/members/${person.id}`, { method: 'DELETE' })
    board.value!.members = board.value!.members.filter(member => member.id !== person.id)
  }

  async function addList(title: string) {
    board.value!.lists.push(await api<BoardList>(`/boards/${board.value!.id}/lists`, { method: 'POST', body: { title } }))
  }

  async function renameList(list: BoardList, title: string) {
    await api(`/lists/${list.id}`, { method: 'PUT', body: { title } })
    list.title = title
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

  async function removeCard(list: BoardList, card: Card) {
    await api(`/cards/${card.id}`, { method: 'DELETE' })
    list.cards = list.cards.filter(item => item.id !== card.id)
  }

  function saveCardPosition(list: BoardList, card: Card) {
    const position = list.cards.findIndex(item => item.id === card.id)
    return sync(api(`/cards/${card.id}/move`, { method: 'POST', body: { list_id: list.id, position } }))
  }

  function moveCard(card: Card, from: BoardList, to: BoardList) {
    from.cards = from.cards.filter(item => item.id !== card.id)
    to.cards.push(card)
    return saveCardPosition(to, card)
  }

  return {
    board, people, isOwner, load, setVisibility, addMember, removeMember,
    addList, renameList, removeList, saveListPosition, moveList,
    addLabel, editLabel, removeLabel,
    addCard, editCard, removeCard, saveCardPosition, moveCard
  }
}
