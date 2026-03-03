"""Notification dispatch module (email + in-app)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Callable, Optional
import uuid


class NotificationChannel(str, Enum):
    EMAIL = "email"
    IN_APP = "in_app"


class NotificationPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Notification:
    id: str
    user_id: int
    channel: NotificationChannel
    subject: str
    body: str
    priority: NotificationPriority = NotificationPriority.NORMAL
    read: bool = False
    sent_at: Optional[datetime] = None
    created_at: datetime = field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )

    def mark_read(self) -> None:
        self.read = True

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "channel": self.channel.value,
            "subject": self.subject,
            "body": self.body,
            "priority": self.priority.value,
            "read": self.read,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "created_at": self.created_at.isoformat(),
        }


# A "sender" is simply a callable that accepts a Notification and returns bool
SenderFn = Callable[[Notification], bool]


class NotificationService:
    """Create, dispatch, and query notifications."""

    def __init__(
        self,
        email_sender: Optional[SenderFn] = None,
        in_app_sender: Optional[SenderFn] = None,
    ) -> None:
        self._notifications: dict[str, Notification] = {}
        self._senders: dict[NotificationChannel, SenderFn] = {}
        if email_sender:
            self._senders[NotificationChannel.EMAIL] = email_sender
        if in_app_sender:
            self._senders[NotificationChannel.IN_APP] = in_app_sender

    # ------------------------------------------------------------------
    # Dispatch
    # ------------------------------------------------------------------

    def send(
        self,
        user_id: int,
        channel: NotificationChannel,
        subject: str,
        body: str,
        priority: NotificationPriority = NotificationPriority.NORMAL,
    ) -> Notification:
        if not subject.strip():
            raise ValueError("Notification subject cannot be empty.")
        if not body.strip():
            raise ValueError("Notification body cannot be empty.")

        notification = Notification(
            id=str(uuid.uuid4()),
            user_id=user_id,
            channel=channel,
            subject=subject,
            body=body,
            priority=priority,
        )

        sender = self._senders.get(channel)
        if sender is not None:
            success = sender(notification)
            if success:
                notification.sent_at = datetime.now(tz=timezone.utc)

        self._notifications[notification.id] = notification
        return notification

    def send_bulk(
        self,
        user_ids: list[int],
        channel: NotificationChannel,
        subject: str,
        body: str,
        priority: NotificationPriority = NotificationPriority.NORMAL,
    ) -> list[Notification]:
        return [
            self.send(uid, channel, subject, body, priority) for uid in user_ids
        ]

    # ------------------------------------------------------------------
    # Read / management
    # ------------------------------------------------------------------

    def get(self, notification_id: str) -> Notification:
        try:
            return self._notifications[notification_id]
        except KeyError:
            raise KeyError(f"Notification {notification_id!r} not found.")

    def mark_read(self, notification_id: str) -> Notification:
        notification = self.get(notification_id)
        notification.mark_read()
        return notification

    def mark_all_read(self, user_id: int) -> int:
        """Mark all unread notifications for *user_id* as read. Returns count."""
        count = 0
        for n in self._notifications.values():
            if n.user_id == user_id and not n.read:
                n.mark_read()
                count += 1
        return count

    def list_for_user(
        self,
        user_id: int,
        unread_only: bool = False,
        channel: Optional[NotificationChannel] = None,
    ) -> list[Notification]:
        results = [
            n for n in self._notifications.values() if n.user_id == user_id
        ]
        if unread_only:
            results = [n for n in results if not n.read]
        if channel is not None:
            results = [n for n in results if n.channel == channel]
        return sorted(results, key=lambda n: n.created_at, reverse=True)

    def delete(self, notification_id: str) -> None:
        if notification_id not in self._notifications:
            raise KeyError(f"Notification {notification_id!r} not found.")
        del self._notifications[notification_id]

    def unread_count(self, user_id: int) -> int:
        return sum(
            1
            for n in self._notifications.values()
            if n.user_id == user_id and not n.read
        )
