// Mirrors backend/src/{users,workspaces,boards,notifications}/presentation/schemas.py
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
  email_verified: boolean
}

export interface User extends Person {
  role: 'admin' | 'user'
  is_active: boolean
  email_notifications: boolean
  oauth_accounts: OAuthAccount[]
}

export type WorkspaceRole = 'admin' | 'member' | 'viewer'

export interface Workspace {
  id: string
  name: string
  // Of the current user.
  role: WorkspaceRole
}

export interface WorkspaceMember extends Person {
  role: WorkspaceRole
}

export interface Invitation {
  id: string
  email: string
  role: WorkspaceRole
  expires_at: string
}

export interface WorkspaceDetail extends Workspace {
  members: WorkspaceMember[]
  // Only admins get these.
  invitations: Invitation[]
}

export interface Board {
  id: string
  title: string
  key: string
  description: string | null
  background: string | null
  owner_id: string
  workspace_id: string
  // Open to the whole workspace.
  is_shared: boolean
  is_public: boolean
  public_hash: string | null
}

export type BoardRole = 'editor' | 'viewer'
export type Right = 'view' | 'edit' | 'manage'

export interface ListedBoard extends Board {
  // Of the current user.
  right: Right
}

export interface BoardPerson extends Person {
  right: Right
  // null: here through the workspace.
  role: BoardRole | null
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
  list_id?: string
  assigned_to_id?: string | null
  version?: number
  is_archived?: boolean
  counts?: CardCounts | null
}

export interface CardFilter {
  text: string
  assignee_ids: string[]
  label_ids: string[]
  types: CardType[]
  priorities: CardPriority[]
  due: 'overdue' | 'week' | 'none' | null
}

export interface SavedView {
  id: string
  name: string
  filter: CardFilter
}

// A card outside of its board.
export interface FoundCard extends Card {
  board_id: string
  board_title: string
  board_key: string
  list_title: string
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
  kind: 'created' | 'edited' | 'moved' | 'deleted' | 'commented' | 'attached' | 'detached' | 'archived' | 'restored'
  data: { list?: string, from?: string, to?: string, filename?: string, changes?: FieldChange[] }
  created_at: string
}

export interface CardDetail extends Card {
  checklist: ChecklistItem[]
  comments: CardComment[]
  attachments: Attachment[]
  // Newest first.
  activity: Activity[]
  // The current user is.
  is_watching: boolean
  // Authors and actors, including people who have left the board.
  people: Person[]
}

export interface Notification {
  id: string
  kind: 'mentioned' | 'assigned' | 'commented' | 'edited' | 'moved' | 'attached' | 'deleted' | 'archived' | 'restored' | 'due'
  // Whose name the text goes on after, if anybody's.
  actor: Person | null
  text: string
  link: string
  created_at: string
  is_read: boolean
}

export interface Notifications {
  items: Notification[]
  unread: number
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

export interface BoardDetail extends ListedBoard, PublicBoard {
  people: BoardPerson[]
  views: SavedView[]
}

export type BoardFields = Pick<Board, 'title' | 'description' | 'background'> & { key?: string | null }
export type NewBoardFields = BoardFields & { workspace_id: string | null, is_shared: boolean }
export type LabelFields = Omit<Label, 'id'>
export type CardFields = Omit<Card, 'id' | 'number' | 'counts' | 'is_archived' | 'list_id'>

// Backend error body: { error: { code, extra } }; FastAPI request validation: { detail: [...] }
export interface ApiErrorBody {
  error?: { code: string, extra: Record<string, unknown> }
  detail?: string | { msg: string }[]
}
