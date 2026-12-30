---
title: Jira parity for small teams
slug: jira-parity
status: shipped
related-business: []
related-architecture: [domain-first-modules, unit-of-work-transactions, fastapi-di-outside-http, token-revocation-cutoff]
---

# Jira parity for small teams

## Why
Taskify is a board with simple cards. Teams leave it for Jira when they need to discuss
work, find it, plan it and report on it. This plan adds those parts, backend and frontend.

Out of scope: a custom workflow engine, permission schemes, custom fields, a plugin marketplace.

## How the phases run
- One branch per phase (`feature/phase-N-…`), cut from `master`, merged back once its gate passes.
- Gate: ruff, mypy, import-linter, env check, pytest, `alembic upgrade head` on a database with
  data from the previous phase, `alembic check`, eslint, typecheck, `pnpm generate`, and a
  browser run of the phase's scenarios plus the existing flow.
- One migration per phase. Existing boards, cards and members must keep working after each one.
- Commits carry no AI attribution.

## Phases

### 1. Rich cards — `feature/phase-1-rich-cards`
Card keys (`ROAD-42`), type, priority, labels, checklists, comments with @mentions,
attachments, activity history, protection against overwriting somebody else's edit.

### 2. Workspaces — `feature/phase-2-workspaces`
SMTP mailer (console stays the default), email verification, workspaces, roles
(admin / member / viewer), board roles, email invitations.

### 3. Staying informed — `feature/phase-3-notifications`
Watchers, in-app and email notifications, due-date reminders, live board updates.

### 4. Finding work — `feature/phase-4-search`
Search across boards, board filters, saved views, "My work", archive for cards.

### 5. Planning — `feature/phase-5-planning`
Column categories, WIP limits, backlog, sprints, estimates, epics, subtasks, card links.

### 6. Reports and timeline — `feature/phase-6-reports`
Burndown, velocity, cycle time, timeline view.

### 7. Integrations — `feature/phase-7-integrations`
API tokens, outgoing webhooks, GitHub PR and commit linking, automations, Trello and Jira import.

## Invariants
- A card number is unique on its board and never reused, even after the card is deleted.
- Every change to a card writes its activity in the same transaction. Activity is never edited.
- A stranger gets 404 for anything on a board, attachments and comments included.
- Public boards never show people, comments, attachments or activity.
- Labels belong to one board; a card only carries labels of its own board.
- Only the author edits a comment; the author or the board owner deletes it.
- Saving a card from an outdated copy is refused with 409; nothing is overwritten.
- Moving existing boards into workspaces gives nobody new access.
- An invitation works once, expires, and only for the address it was sent to.
- Notifications go only to people who can still open the card, never to the person who acted.
- A sprint belongs to one board; a board has at most one active sprint.
- Card links and parents never form a cycle and never cross boards.
- API tokens and webhook secrets are shown once. Tokens are stored hashed.
- Outgoing webhooks never reach private network addresses.
- GitHub events are accepted only with a valid signature.

## Scenarios (first failing tests)

**Phase 1**
- Given a board with key ROAD and next number 42, when a card is created, then it is ROAD-42 and the next is 43.
- Given a deleted ROAD-42, when a card is created, then it is ROAD-43.
- Given two people opened a card, when both save, then the second gets 409 `CARD_CHANGED`.
- Given a label of another board, when it is put on a card, then 422.
- Given a comment by A, when member B edits it, then 403; when the owner deletes it, then it is gone.
- Given a comment mentioning a stranger, then the mention is ignored.
- Given a file above the size limit, when it is attached, then 413 and nothing is stored.
- Given a stranger with an attachment id, when they download it, then 404.
- Given a title and priority change in one save, then the activity shows both, old and new.

**Phase 2**
- Given existing boards, when the migration runs, then every owner has a workspace and access is unchanged.
- Given a viewer, when they edit a card, then 403.
- Given an invitation to a@x, when b@x accepts it, then 403; when it is used twice or late, then 410.
- Given the only admin, when they leave or are demoted, then 409.

**Phase 3**
- Given a watcher removed from the board, when the card changes, then they get nothing.
- Given two open browsers, when one moves a card, then the other shows it without a reload.
- Given a reminder already sent, when the job runs again, then none is sent.

**Phase 4**
- Given a search term on somebody else's board, then it is not in the results.
- Given an archived card, then it is off the board, still searchable, and can be restored.

**Phase 5**
- Given an active sprint, when another is started, then 409.
- Given a sprint with open cards, when it is completed, then they go to the chosen sprint or the backlog.
- Given A blocks B, when B is set to block A, then 422.

**Phase 6**
- Given cards moved through columns, then cycle time runs from first "in progress" to last "done".
- Given a card added in the middle of a sprint, then the burndown rises that day.

**Phase 7**
- Given a revoked token, then 401.
- Given a webhook to 127.0.0.1 or a name resolving to it, then it is refused.
- Given a merged PR named "ROAD-42 …" with a valid signature, then the card shows it and automations run.
- Given the same import file twice, then the second run makes a second board and touches nothing else.

## Architecture approach
- `boards` keeps the board, list, card aggregates and gains labels, checklists, comments,
  attachments and activity: they share its transaction and access rules.
- New modules: `workspaces` (2), `notifications` (3). Each has its own UoW and error map.
- Automations, webhooks, GitHub links and import (7) live in `boards`: they write in its transaction. API tokens live in `users`.
- Activity is recorded by handlers from the difference between the card before and after.
  Notifications, reports, webhooks and automations all read it, so it comes first.
- Reads for reports and search are repository methods returning DTO rows, not loaded aggregates.
- Mail, reminders and webhook calls run in Celery after the commit.
- Live updates: Redis pub/sub to a server-sent-events endpoint that says "board changed"; the client reloads.

## Open questions
None block the work. Defaults taken: a personal workspace per existing owner, boards private
until shared with the workspace, GitHub linked by a per-board webhook rather than a GitHub App.
