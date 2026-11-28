"""Set a player's password from the command line.

    python manage.py set_password someone@example.com
    python manage.py set_password someone@example.com --password "a new one"

Rally has **no password reset** — it is out of scope for the MVP (PRD, AGENTS.md §7),
so an account whose password is forgotten is otherwise unreachable. This is the
operator's way in, run by someone who already has the database, not a feature of the
product: it adds no route, no screen and no public interface.

The new password goes through M1, so it is hashed by the same code a registration uses
and the credential policy still applies. It is never stored or echoed in plain text.
"""
from __future__ import annotations

import getpass

from django.core.management.base import BaseCommand, CommandError

from rally.modules.identity.api import facade as identity


class Command(BaseCommand):
    help = "Set an existing player's password (there is no password reset in the app)."

    def add_arguments(self, parser) -> None:
        parser.add_argument("email")
        parser.add_argument(
            "--password",
            default="",
            help="Leave it out to be prompted without the password appearing on screen.",
        )

    def handle(self, *args, **options) -> None:
        email = options["email"].strip().lower()
        password = options["password"]

        if not password:
            password = getpass.getpass("New password: ")
            if password != getpass.getpass("Repeat it: "):
                raise CommandError("the two passwords did not match")

        result = identity.set_password(email, password)
        if not result.ok:
            raise CommandError(result.error)

        # The password itself is never printed, and never logged (rule 6).
        self.stdout.write(
            self.style.SUCCESS(f"Password set for {email}. They can sign in with it now.")
        )
