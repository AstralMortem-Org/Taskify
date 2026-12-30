---
name: presigned-upload-confirm
type: architecture
status: draft
description: Direct-to-object-storage upload — create a pending record + presigned POST form, client uploads to the bucket, server confirms the object exists (HEAD) before marking it uploaded, and a scheduled sweep purges expired pending records and orphan objects.
related: ["architecture/unit-of-work-transactions", "architecture/connection-pool-budget"]
---

# Presigned Upload with Server Confirmation

## What it is
The API never streams file bytes. An upload is three steps:
1. **Create:** insert a `pending` record with a server-chosen storage key and return a presigned POST form (URL + fields, optional content-type condition, short expiry).
2. **Upload:** the client posts the file straight to the bucket.
3. **Confirm:** the server checks the object exists (HEAD), then marks the record `uploaded` with its size/checksum.

A scheduled sweep deletes `pending` records older than the form's expiry, and their objects if any were uploaded but never confirmed. Downstream records may only reference an `uploaded` one. The trade-off: three round trips and a sweeper, in exchange for API workers that never handle large bodies.

## When to use
- Large or numerous files, S3-compatible storage, and an API that should stay small and stateless.

## When NOT to use
- Small files needing synchronous validation/transformation of the bytes — upload through the API.
- Content that must be scanned before it is visible — add a scan step between confirm and use.

## Structure
```python
# create (one commit)
asset = Asset.create(owner_id=..., content_type=...)       # status=pending, storage_key fixed here
await uow.assets.add(asset)
form = await storage.create_upload_form(MediaKey(asset.storage_key), content_type=...)
await uow.commit(); return form

# confirm
if not await storage.exists(key): raise NotUploaded
asset.mark_uploaded(size=head.size, checksum=head.checksum); await uow.commit()

# sweep (scheduled)
for a in await uow.assets.list_pending_created_before(now - expiry):
    await storage.delete(key(a))                             # idempotent
    await uow.assets.delete(a)
await uow.commit()
```
Prefer size/checksum from the HEAD response over client-reported values; set a `content-length-range` condition on the form to cap size at the bucket.

## Trade-offs
- **Pro:** No bytes through the API; storage scales independently.
- **Con:** Extra round trip; abandoned uploads need the sweeper; client-reported metadata must be verified.

## Where this lives in the project
- **Partly available, flow not implemented.** The storage port `src/shared/application/ports/storage.py` (`IStorage.create_upload_form`, `create_download_url`, `download`) and S3 impl `src/shared/infrastructure/storage.py` (`generate_presigned_post` with content-type condition, `STORAGE__UPLOAD_EXPIRY`) exist; `MediaKey`/`UploadFileForm` in `src/shared/domain/storage.py`; fake in `tests/fakes/storage.py`.
- Missing for the full pattern: `exists`/`delete` on the port, an asset entity with pending/uploaded states, confirm and sweep handlers, and a beat task (no Celery tasks exist yet — see `src/worker.py`).

## Cross-references
- [[architecture/unit-of-work-transactions]] — one commit per create/confirm/sweep.
- [[architecture/connection-pool-budget]] — the long-lived S3 client the storage adapter uses.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; generic pattern, not yet implemented here.
