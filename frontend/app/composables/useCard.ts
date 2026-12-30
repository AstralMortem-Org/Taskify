import type { Attachment, Card, CardComment, CardDetail, CardLink, ChecklistItem, LinkKind, Worklog } from '~/types/api'

// What the open card dialog shows beyond the card itself. The counts on the board follow along.
export function useCard() {
  const api = useApi()
  const detail = useState<CardDetail | null>('card', () => null)

  async function load(card: Card) {
    if (detail.value?.id !== card.id) detail.value = null
    const loaded = await api<CardDetail>(`/cards/${card.id}`)
    detail.value = loaded
    const { checklist, comments, worklogs, attachments, activity, people, is_watching, parent, children, links, ...fresh } = loaded
    Object.assign(card, fresh)
  }

  async function watchCard(card: Card, on: boolean) {
    await api(`/cards/${card.id}/watch`, { method: on ? 'PUT' : 'DELETE' })
    detail.value!.is_watching = on
  }

  function recount(card: Card) {
    const { checklist, comments, attachments } = detail.value!
    card.counts = {
      ...card.counts!,
      comments: comments.length,
      attachments: attachments.length,
      checklist_total: checklist.length,
      checklist_done: checklist.filter(item => item.is_done).length
    }
  }

  async function addItem(card: Card, title: string) {
    detail.value!.checklist.push(await api<ChecklistItem>(`/cards/${card.id}/checklist`, { method: 'POST', body: { title } }))
    recount(card)
  }

  async function editItem(card: Card, item: ChecklistItem, changes: Partial<ChecklistItem>) {
    const { title, is_done } = { ...item, ...changes }
    Object.assign(item, await api<ChecklistItem>(`/checklist-items/${item.id}`, { method: 'PUT', body: { title, is_done } }))
    recount(card)
  }

  async function removeItem(card: Card, item: ChecklistItem) {
    await api(`/checklist-items/${item.id}`, { method: 'DELETE' })
    detail.value!.checklist = detail.value!.checklist.filter(other => other.id !== item.id)
    recount(card)
  }

  // Reloaded for the history entry each of these leaves behind.
  async function addComment(card: Card, body: string) {
    await api(`/cards/${card.id}/comments`, { method: 'POST', body: { body } })
    await load(card)
  }

  async function editComment(comment: CardComment, body: string) {
    Object.assign(comment, await api<CardComment>(`/comments/${comment.id}`, { method: 'PUT', body: { body } }))
  }

  async function removeComment(card: Card, comment: CardComment) {
    await api(`/comments/${comment.id}`, { method: 'DELETE' })
    detail.value!.comments = detail.value!.comments.filter(other => other.id !== comment.id)
    recount(card)
  }

  async function removeWorklog(card: Card, worklog: Worklog) {
    await api(`/worklogs/${worklog.id}`, { method: 'DELETE' })
    await load(card)
  }

  async function addAttachment(card: Card, file: File) {
    const body = new FormData()
    body.append('file', file)
    await api(`/cards/${card.id}/attachments`, { method: 'POST', body })
    await load(card)
  }

  async function removeAttachment(card: Card, attachment: Attachment) {
    await api(`/attachments/${attachment.id}`, { method: 'DELETE' })
    await load(card)
  }

  async function download(attachment: Attachment) {
    // The server marks it as a download, so this does not leave the page.
    location.href = (await api<{ url: string }>(`/attachments/${attachment.id}/url`)).url
  }

  async function addLink(card: Card, kind: LinkKind, isSource: boolean, otherId: string) {
    const [source, target] = isSource ? [card.id, otherId] : [otherId, card.id]
    await api(`/cards/${source}/links`, { method: 'POST', body: { kind, target_id: target } })
    await load(card)
  }

  async function removeLink(card: Card, link: CardLink) {
    await api(`/links/${link.id}`, { method: 'DELETE' })
    await load(card)
  }

  return { addLink, removeLink, detail, load, watchCard, addItem, editItem, removeItem, addComment, editComment, removeComment, removeWorklog, addAttachment, removeAttachment, download }
}
