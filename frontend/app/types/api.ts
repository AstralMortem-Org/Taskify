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
  provider: 'github' | 'google'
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
  // Whether AI assistants may connect with the API keys of the user.
  mcp_enabled: boolean
  oauth_accounts: OAuthAccount[]
}

export type WorkspaceRole = 'admin' | 'member' | 'viewer'

export interface Workspace {
  id: string
  name: string
  // Of the current user.
  role: WorkspaceRole
  workday_minutes: number
  // Whether members see the time of each other; admins always do.
  members_see_time: boolean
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
  // A path on the API's origin. Shown instead of the colour.
  background_url: string | null
  owner_id: string
  workspace_id: string
  // Open to the whole workspace.
  is_shared: boolean
  is_public: boolean
  public_hash: string | null
  hidden_card_fields: CardField[]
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

export type CardType = 'epic' | 'task' | 'story' | 'bug' | 'subtask'
export type ListCategory = 'todo' | 'in_progress' | 'done'
export type LinkKind = 'blocks' | 'duplicates' | 'relates'
// What a card on the board shows besides its title.
export type CardField = 'labels' | 'epic' | 'due_date' | 'progress' | 'comments' | 'attachments' | 'type' | 'key' | 'priority' | 'estimate' | 'assignee'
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
  estimate?: number | null
  start_date?: string | null
  parent_id?: string | null
  // Without a sprint a card is in the backlog or simply on the board.
  sprint_id?: string | null
  in_backlog?: boolean
  assigned_to_id?: string | null
  version?: number
  is_archived?: boolean
  counts?: CardCounts | null
}

export interface CardBrief {
  id: string
  number: number
  title: string
  type: CardType
  is_completed: boolean
}

export interface CardLink {
  id: string
  kind: LinkKind
  // Reads from the card it is shown on: this card blocks the other.
  is_source: boolean
  card: CardBrief
}

export interface Sprint {
  id: string
  name: string
  goal: string
  start_date: string | null
  end_date: string | null
  status: 'planned' | 'active' | 'completed'
}

export interface Totals {
  cards: number
  points: number
  done_cards: number
  done_points: number
}

export interface Burndown {
  // As planned.
  ends_at: string | null
  // The start of the sprint, then the end of every day so far.
  points: (Totals & { moment: string })[]
}

export interface SprintVelocity {
  sprint: Sprint
  at_start: Totals
  at_end: Totals
}

export interface CardCycle {
  card: CardBrief
  started_at: string
  completed_at: string
}

// Where a card is planned; neither means simply on the board.
export interface Place {
  sprint_id: string | null
  in_backlog: boolean
}

export interface CardFilter {
  text: string
  assignee_ids: string[]
  label_ids: string[]
  types: CardType[]
  priorities: CardPriority[]
  parent_ids: string[]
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
  // Of an epic: all cards in it.
  subtasks_total: number
  subtasks_done: number
  // Open cards.
  blocked_by: number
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

export interface Worklog {
  id: string
  author_id: string
  // When it was done: 2026-12-30.
  day: string
  minutes: number
  note: string
  created_at: string
}

// The current user's own.
export interface CardTimer {
  card_id: string
  card_number: number
  card_title: string
  board_id: string
  board_key: string
  // When it was loaded.
  seconds: number
  is_running: boolean
  // The card is.
  is_completed: boolean
}

export interface TimeReport {
  // Whether the current user may see the time of other people.
  shows_others: boolean
  people: Person[]
  days: { user_id: string, day: string, minutes: number }[]
  // Of the person asked about, only those the current user can open.
  cards: { board_id: string, board_key: string, card_number: number, card_title: string, minutes: number }[]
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
  kind: 'created' | 'edited' | 'moved' | 'deleted' | 'commented' | 'attached' | 'detached' | 'archived' | 'restored' | 'planned' | 'linked' | 'unlinked' | 'pull_request' | 'logged'
  data: { minutes?: number, title?: string, state?: PullRequestState, automated?: boolean, link?: LinkKind, is_source?: boolean, other?: string, list?: string, from?: string, to?: string, filename?: string, changes?: FieldChange[] }
  created_at: string
}

export type PullRequestState = 'open' | 'merged' | 'closed'

export interface DevLink {
  kind: 'pull_request' | 'commit'
  url: string
  title: string
  // Commits have none.
  state: PullRequestState | null
}

export interface AutomationFields {
  trigger: 'card_created' | 'card_moved' | 'card_completed' | 'pull_request_opened' | 'pull_request_merged'
  trigger_list_id: string | null
  action: 'move' | 'assign' | 'add_label' | 'set_priority' | 'complete'
  // Id of a list, person or label, or a priority.
  value: string | null
}

export type Automation = AutomationFields & { id: string }

export interface Webhook {
  id: string
  url: string
  last_sent_at: string | null
  last_error: string | null
  // Only in the answer that makes it.
  secret: string | null
}

export interface GitHubConnection {
  id: string
  // Only in the answer that makes it.
  secret: string | null
}

export interface Integrations {
  automations: Automation[]
  webhooks: Webhook[]
  github: GitHubConnection | null
}

export type ApiTokenAccess = 'read' | 'full'

export interface ApiToken {
  id: string
  name: string
  created_at: string
  access: ApiTokenAccess
  is_enabled: boolean
  // null: works until it is deleted.
  expires_at: string | null
  last_used_at: string | null
}

export type NewApiToken = ApiToken & { token: string }

export interface CardDetail extends Card {
  checklist: ChecklistItem[]
  comments: CardComment[]
  // Oldest first.
  worklogs: Worklog[]
  attachments: Attachment[]
  // Newest first.
  activity: Activity[]
  // The current user is.
  is_watching: boolean
  parent: CardBrief | null
  children: CardBrief[]
  links: CardLink[]
  // Newest first.
  development: DevLink[]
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
  // Left out of public boards.
  category?: ListCategory
  card_limit?: number | null
  cards: Card[]
}

// What a board looks like to anybody with its public link.
export interface PublicBoard {
  title: string
  key: string
  description: string | null
  background: string | null
  background_url: string | null
  hidden_card_fields: CardField[]
  lists: BoardList[]
  labels: Label[]
}

export interface BoardDetail extends ListedBoard, PublicBoard {
  people: BoardPerson[]
  views: SavedView[]
  // Completed ones left out.
  sprints: Sprint[]
  epics: CardBrief[]
}

export type BoardFields = Pick<Board, 'title' | 'description' | 'background'> & { key?: string | null }
export type NewBoardFields = BoardFields & { workspace_id: string | null, is_shared: boolean }
export type LabelFields = Omit<Label, 'id'>
export type CardFields = Omit<Card, 'id' | 'number' | 'counts' | 'is_archived' | 'list_id' | 'sprint_id' | 'in_backlog'>

// Backend error body: { error: { code, extra } }; FastAPI request validation: { detail: [...] }
export interface ApiErrorBody {
  error?: { code: string, extra: Record<string, unknown> }
  detail?: string | { msg: string }[]
}
