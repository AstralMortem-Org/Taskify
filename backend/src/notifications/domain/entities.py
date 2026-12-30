import uuid
from dataclasses import dataclass
from datetime import datetime

from notifications.domain.enums import NotificationKind
from notifications.domain.ids import NotificationID
from shared.domain import clock
from shared.domain.entities import IDEntity
from users.domain.ids import UserID


@dataclass(slots=True, eq=False)
class Notification(IDEntity[NotificationID]):
    user_id: UserID
    kind: NotificationKind
    actor_id: UserID | None  # None: nobody in particular, as with a due date
    # What it is about; not a reference, so it may be gone by now.
    subject_id: uuid.UUID
    # Goes on after the name of the actor: "moved ROAD-1 Ship it to Done".
    text: str
    link: str  # a path of the frontend
    created_at: datetime
    read_at: datetime | None = None

    @classmethod
    def create(
        cls,
        *,
        user_id: UserID,
        kind: NotificationKind,
        actor_id: UserID | None,
        subject_id: uuid.UUID,
        text: str,
        link: str,
    ) -> Notification:
        return cls(
            id=NotificationID(),
            user_id=user_id,
            kind=kind,
            actor_id=actor_id,
            subject_id=subject_id,
            text=text,
            link=link,
            created_at=clock.now(),
        )
