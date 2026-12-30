# Taskify

Kanban boards in team workspaces with roles, public links, GitHub and Google sign-in: FastAPI backend + Nuxt / Nuxt UI frontend, deployed as Docker images to the shared
dev server (`devserver` repo): host nginx serves `/` from the `web`
container and `/api/` from the `api` container, both behind Cloudflare.

```
backend/     FastAPI service (see backend/README.md)
frontend/    Nuxt 4 SPA with Nuxt UI, wired to the backend API
.build/      docker-compose.yml deployed to /srv/apps/<app>/ on the server
.github/     CI and deploy workflows
```

## Local development

```bash
# Backend: API on :8000 + worker + Postgres + Redis
cd backend
make env                 # cp env.example .env
make docker-up
make migrate-up

# Frontend: http://localhost:3000, /api is proxied to localhost:8000
cd frontend
pnpm install
pnpm dev
```

The frontend calls the API on the same origin (`/api/v1`), so there is no CORS
setup in production. `pnpm dev` forwards `/api` to the backend via
`nitro.devProxy` in `nuxt.config.ts`.

## Frontend

A client-rendered SPA (`ssr: false`), built with `pnpm generate` and served by nginx.

| Path | What |
|---|---|
| `app/composables/useAuth.ts` | Current user, tokens (cookies), login / register / logout / refresh |
| `app/composables/useApi.ts` | `$fetch` to the backend with the bearer token; refreshes once on 401 and retries |
| `app/utils/api.ts` | `apiErrorMessage()` turns backend error bodies into a toast message |
| `app/middleware/auth.ts`, `guest.ts` | `definePageMeta({ middleware: 'auth' })` for private pages, `'guest'` for login/register |
| `app/layouts/default.vue`, `auth.vue` | App shell (sidebar, top bar) and the auth form beside a short introduction; `simple.vue` is for public boards |
| `app/composables/useWorkspaces.ts` | The workspaces, and `useBoardGroups()`: boards by workspace |
| `app/composables/useBoards.ts` | The boards in the navigation and on the home page |
| `app/composables/useBoard.ts` | The open board: members, columns, cards and their order |
| `app/composables/useCard.ts` | What the open card dialog adds: checklist, comments, logged time, files, history |
| `app/composables/useTimers.ts` | The user's own card timers; the server keeps them |
| `app/composables/useLive.ts` | Listens to the server and reloads the open board or the notifications when they change |
| `app/composables/useNotifications.ts` | The bell in the top bar |
| `app/composables/useErrorToast.ts` | Runs an action and shows a toast if it fails |
| `app/utils/i18n.ts`, `i18n/locales/` | `t()` and the texts, in English and Ukrainian. Another language: its file, a line in `nuxt.config.ts` and one in `uiLocales`. Emails are in English |
| `app/components/` | `board/` (view, column, task, members, labels), `task/` (parts of the card dialog), `nav/`, `profile/`, `workspace/` and shared pieces |
| `app/types/api.ts` | Response types, kept by hand next to the backend schemas they mirror |
| `app/pages/` | `/`, `/my-work`, `/automation` (AI assistants, and the way to the rules of each board), `/boards/:id`, `/workspaces/:id`, `/workspaces/:id/time`, `/invite`, `/public/:hash`, `/welcome`, `/auth/{login,signup,profile,forgot-password,forgot-password/verify,verify-email,github,google}` |

Emails (password reset, email confirmation, invitations) are only logged until `EMAIL__SMTP_HOST` is set;
the Celery worker then delivers them. Their links start with `APP__FRONTEND_URL`.

GitHub sign-in needs `OAUTH__GITHUB_CLIENT_ID` and `OAUTH__GITHUB_CLIENT_SECRET`; the callback URL
of the GitHub OAuth app and `OAUTH__GITHUB_REDIRECT_URL` are both `<origin>/auth/github`.
Google sign-in needs the same three with `GOOGLE`, from an OAuth client of the type "Web application" in the Google Cloud
console; its authorized redirect URI is `<origin>/auth/google`.
Avatars and board background images need object storage (`STORAGE__*`).

Card descriptions are Markdown. What the cards of a board show is set for everybody under Card look in the board header.

Scripts use the API with a key from the profile page (`Authorization: Bearer tsk_…`). AI assistants connect over MCP to
`<origin>/api/v1/mcp` with such a key, once its owner has allowed it under "AI and automation"; the tools are
in `backend/src/boards/presentation/mcp_tools.py`. Boards connect to GitHub and
to webhooks on the Automation tab of the board; GitHub has to be able to reach `<origin>/api/v1/github/…`, and the
Celery worker sends the webhooks. Their secrets are derived from `JWT__SECRET_KEY`: after changing it, set them up again.
Imports are up to 20 MB, so the proxy in front of the API must let requests of that size through.

## Workflows

Every job runs on the organization's self-hosted runner on the dev server
(labels `self-hosted, devserver`); images are built there with the local layer cache,
no registry involved.

| Workflow | Trigger | What it does |
|---|---|---|
| Backend CI | PR to `master`, `dev` (backend), manual | ruff, mypy, import boundaries, migrations up/down, tests, prod image build |
| Frontend CI | PR to `master`, `dev` (frontend), manual | lint, typecheck, `pnpm generate`, image build |
| Deploy | manual (one button), target `all` / `backend` / `frontend` | build `api`/`web` images, `alembic upgrade head`, restart `api` + `worker` / `web` |
| DB migrate | manual | `alembic upgrade` or `downgrade` to a revision on the server |

Images: `<app>/{api,web}`, tagged with the commit SHA and `latest`. Deploys and
migrations share one concurrency group, so they never run compose at the same time.

## Deployment on AutoDeploy

[`autodeploy.yaml`](autodeploy.yaml) describes the project: `api`, `worker` and `web`, with the shared Postgres and Redis.

1. **New project > GitHub**, pick this repository. Generate `JWT__SECRET_KEY`, and enter the address that people will open
   as `APP__FRONTEND_URL`.
2. Give `web` that domain. It passes `/api/` on to `api`, so `api` needs none: delete the one generated for it, which
   also shows `/metrics` to everybody.
3. Email, GitHub and Google sign-in and file storage are off until their `EMAIL__*`, `OAUTH__*` and `STORAGE__*` variables
   (`backend/env.example`) are set for `api` and `worker`.

Logs, metrics, traces and profiles go to its observability stack, which has to be on (`OBSERVABILITY=true`). Errors go to the
panel's own **Errors** page, which took the place of GlitchTip there. To send them to a GlitchTip server instead, set
`OBSERVABILITY__SENTRY_DSN` to the project's DSN for `api` and `worker`.

`api` migrates the database when it starts. A rollback of `api` to a version from before a migration therefore fails, and the
current version stays live. Do not roll `worker` back that far: it would replace the current one, and then only restart.

## Deployment on the dev server

1. On the server, create the app (ports, Postgres DB, Redis indexes, nginx vhost,
   Grafana dashboard, `/envs/<app>.env` with every backend setting already filled):

   ```bash
   sudo /srv/infra/scripts/new-app.sh <app>          # https://<app>.<domain>
   ```

2. Errors: open `https://monitoring.<domain>/glitchtip`, create a project `<app>`,
   paste its DSN into `/envs/<app>.env` as `OBSERVABILITY__SENTRY_DSN`.
   Logs, metrics, traces and profiles need nothing: the containers join the
   `observability` network and carry the `observability.*` labels (`.build/docker-compose.yml`).

3. In GitHub, set the repo variable `APP_NAME` = `<app>` and create an environment
   named `production` (add protection rules if you want approvals). No secrets needed.

4. Actions → **Deploy** → Run workflow. Frontend-only or backend-only apps pick that target.

Roll back on the server (SHA images are kept for a week):
`cd /srv/apps/<app> && IMAGE_TAG=<sha> docker compose up -d api worker` (or `web`).
