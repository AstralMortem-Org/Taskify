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

export interface Card {
  id: string
  title: string
  description: string
  due_date: string | null
  is_completed: boolean
  // Left out of public boards.
  assigned_to_id?: string | null
}

export interface BoardList {
  id: string
  title: string
  cards: Card[]
}

// What a board looks like to anybody with its public link.
export interface PublicBoard {
  title: string
  description: string | null
  background: string | null
  lists: BoardList[]
}

export interface BoardDetail extends Board, PublicBoard {
  owner: Person
  members: Person[]
}

export type BoardFields = Pick<Board, 'title' | 'description' | 'background'>
export type CardFields = Omit<Card, 'id'>

// Backend error body: { error: { code, extra } }; FastAPI request validation: { detail: [...] }
export interface ApiErrorBody {
  error?: { code: string, extra: Record<string, unknown> }
  detail?: string | { msg: string }[]
}
