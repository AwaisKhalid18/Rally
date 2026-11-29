"""Template context processors."""
from __future__ import annotations


def viewer(request) -> dict:
    """Expose only the public viewer view model to templates (FE-1)."""
    return {"viewer": getattr(request, "viewer", None)}


def unread_notifications(request) -> dict:
    """The badge in the header (S10).

    A count, not a notification: nothing private and nothing about another player
    (FE-2). It is kept out of `ViewerView` on purpose - that view model is M1's identity
    summary, and the inbox belongs to M7.
    """
    seen = getattr(request, "viewer", None)
    if seen is None:
        return {"unread_notifications": 0}

    from rally.modules.notification.api import facade as notification

    return {"unread_notifications": notification.unread_count(seen.account_id)}


def unread_messages(request) -> dict:
    """The messages badge in the header (M9).

    A count, nothing about who or what (FE-2). Kept out of `ViewerView` for the same
    reason the notifications count is: that view model is M1's identity summary.
    """
    seen = getattr(request, "viewer", None)
    if seen is None:
        return {"unread_messages": 0}

    from rally.modules.messaging.api import facade as messaging

    return {"unread_messages": messaging.unread_count(seen.account_id)}


def account_summary(request) -> dict:
    """The signed-in player's own name and initials, for the header.

    Composed here because the name is M2's and the session is M1's; Platform is where
    the two meet (rule 14). It is the player's **own** display name — a public field
    (PRD §12.2) — and never their email, which stays inside M1 (rule 6).

    A player who has not saved a profile yet has no name, so the header falls back to
    "Your account" rather than showing a blank or, worse, an address.
    """
    seen = getattr(request, "viewer", None)
    if seen is None:
        return {"account_name": "", "account_initials": ""}

    from rally.modules.profiles.api import facade as profiles

    own = profiles.get_own_profile(seen.account_id)
    name = (getattr(own, "display_name", "") or "").strip()
    if not name:
        return {"account_name": "Your account", "account_initials": "?"}

    parts = [word for word in name.split() if word]
    initials = (parts[0][0] + parts[-1][0]) if len(parts) > 1 else parts[0][:2]
    return {"account_name": name, "account_initials": initials.upper()}
