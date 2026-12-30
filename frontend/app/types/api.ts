// Mirrors backend/src/{users,boards}/presentation/schemas.py
export interface Tokens {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface OAuthUrl {
  authorization_url: string
  state: string
}

export interface OAuthAccount {
  id: string
  provider: 'github'
  account_id: string
  account_email: string
}

export interface Person {
  id: string
  email: string
  username: string
  full_name: string | null
  avatar_url: string | null
}

export interface User extends Person {
  role: 'admin' | 'user'
  is_active: boolean
  oauth_accounts: OAuthAccount[]
}

export interface Board {
  id: string
  title: string
  key: string
  description: string | null
  background: string | null
  owner_id: string
  is_public: boolean
  public_hash: string | null
}

export interface Boards {
  owned: Board[]
  joined: Board[]
}

export type CardType = 'task' | 'story' | 'bug'
export type CardPriority = 'low' | 'medium' | 'high' | 'urgent'

export interface Label {
  id: string
  name: string
  color: string
}

export interface Card {
  id: string
  number: number
  title: string
  description: string
  type: CardType
  priority: CardPriority
  label_ids: string[]
  due_date: string | null
  is_completed: boolean
  // The rest is left out of public boards.
  assigned_to_id?: string | null
  version?: number
  counts?: CardCounts | null
}

export interface CardCounts {
  comments: number
  attachments: number
  checklist_total: number
  checklist_done: number
}

export interface ChecklistItem {
  id: string
  title: string
  is_done: boolean
}

export interface CardComment {
  id: string
  author_id: string
  body: string
  created_at: string
  edited_at: string | null
}

export interface Attachment {
  id: string
  uploaded_by_id: string
  filename: string
  content_type: string
  size: number
  created_at: string
}

export interface FieldChange {
  field: string
  from?: unknown
  to?: unknown
}

export interface Activity {
  id: string
  actor_id: string
  kind: 'created' | 'edited' | 'moved' | 'deleted' | 'commented' | 'attached' | 'detached'
  data: { list?: string, from?: string, to?: string, filename?: string, changes?: FieldChange[] }
  created_at: string
}

export interface CardDetail extends Card {
  checklist: ChecklistItem[]
  comments: CardComment[]
  attachments: Attachment[]
  // Newest first.
  activity: Activity[]
  // Authors and actors, including people who have left the board.
  people: Person[]
}

export interface BoardList {
  id: string
  title: string
  cards: Card[]
}

// What a board looks like to anybody with its public link.
export interface PublicBoard {
  title: string
  key: string
  description: string | null
  background: string | null
  lists: BoardList[]
  labels: Label[]
}

export interface BoardDetail extends Board, PublicBoard {
  owner: Person
  members: Person[]
}

export type BoardFields = Pick<Board, 'title' | 'description' | 'background'> & { key?: string | null }
export type LabelFields = Omit<Label, 'id'>
export type CardFields = Omit<Card, 'id' | 'number' | 'counts'>

// Backend error body: { error: { code, extra } }; FastAPI request validation: { detail: [...] }
export interface ApiErrorBody {
  error?: { code: string, extra: Record<string, unknown> }
  detail?: string | { msg: string }[]
}
