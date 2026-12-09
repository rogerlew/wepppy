"""Private receipts for changes to a user's internal feature access."""

from dataclasses import dataclass

from .schema import notifications, recipients


@dataclass(frozen=True)
class InternalAccessNotice:
    user_id: int
    source_key: str
    kind: str
    title: str
    message: str
    reason: str | None = None

    def publish(self, connection):
        """Save the message and its sole recipient in the access transaction."""
        body = self.message
        if self.reason:
            body += f"\n\nReason from your administrator: {self.reason}"
        notice_id = connection.scalar(notifications.insert().values(
            source_key=self.source_key, kind=self.kind, title=self.title, body=body,
        ).returning(notifications.c.id))
        connection.execute(recipients.insert().values(notification_id=notice_id, user_id=self.user_id))


def membership_notice(user_id, event_id, operation, label, reason):
    if operation == "add":
        title = "Internal group membership added"
        message = (f"An administrator added you to {label}. "
                   "If you haven’t already, open Internal feature access on your Profile "
                   "and accept the current statement.")
    else:
        title = "Internal group membership removed"
        message = f"An administrator removed you from {label}."
    return InternalAccessNotice(user_id, f"feature_access_event:{event_id}",
                                f"internal_membership_{operation}", title, message, reason)


def acceptance_notice(user_id, acceptance_id, version):
    return InternalAccessNotice(
        user_id, f"onboarding_acceptance:{acceptance_id}", "internal_statement_accepted",
        "Internal access statement accepted", f"You accepted statement version {version}.",
    )
