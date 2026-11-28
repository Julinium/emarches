from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date

from allauth.account.models import EmailAddress


class Command(BaseCommand):
    help = (
        "Delete users with unverified email addresses "
        "who signed up within a specified date range."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--from",
            dest="date_from",
            required=True,
            help="Start date (YYYY-MM-DD), inclusive.",
        )
        parser.add_argument(
            "--to",
            dest="date_to",
            required=True,
            help="End date (YYYY-MM-DD), inclusive.",
        )
        parser.add_argument(
            "--execute",
            action="store_true",
            help="Actually delete users. Without this flag, performs a dry run.",
        )

    def handle(self, *args, **options):
        date_from = parse_date(options["date_from"])
        date_to = parse_date(options["date_to"])
        execute = options["execute"]

        if not date_from or not date_to:
            raise CommandError("Dates must use YYYY-MM-DD format.")

        if date_from > date_to:
            raise CommandError(
                "The start date must be before or equal to the end date."
            )

        User = get_user_model()

        # Use the project's configured timezone.
        start = timezone.make_aware(
            datetime.combine(date_from, time.min),
            timezone.get_current_timezone(),
        )
        end = timezone.make_aware(
            datetime.combine(
                date_to + timedelta(days=1),
                time.min,
            ),
            timezone.get_current_timezone(),
        )

        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING(
            "Unverified user cleanup"
        ))
        self.stdout.write(f"Date range: {start} -> {end}")
        self.stdout.write(
            f"Mode: {'EXECUTION' if execute else 'DRY RUN'}"
        )
        self.stdout.write("")

        if not execute:
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN: No users will be deleted."
                )
            )

        # Find users who have at least one unverified email address
        # and no verified email address.
        #
        # This avoids deleting users who have multiple email addresses
        # when at least one of them is verified.
        candidates = (
            User.objects.filter(
                date_joined__gte=start,
                date_joined__lt=end,
                emailaddress__verified=False,
            )
            .exclude(
                emailaddress__verified=True,
            )
            .distinct()
            .order_by("date_joined", "pk")
        )

        total = candidates.count()

        self.stdout.write(f"Users matching criteria: {total}")
        self.stdout.write("")

        if total == 0:
            self.stdout.write(
                self.style.SUCCESS("No matching users found.")
            )
            return

        deleted = 0
        skipped = 0
        failed = 0

        for user_id in candidates.values_list("pk", flat=True).iterator():
            try:
                with transaction.atomic():
                    user = (
                        User.objects
                        .select_for_update()
                        .get(pk=user_id)
                    )

                    # Recheck eligibility immediately before deletion.
                    if not (
                        start <= user.date_joined < end
                    ):
                        skipped += 1
                        self.stdout.write(
                            self.style.WARNING(
                                f"[SKIPPED] User {user.pk}: "
                                "Signup date no longer matches."
                            )
                        )
                        continue

                    email_addresses = EmailAddress.objects.filter(
                        user=user
                    )

                    if (
                        not email_addresses.exists()
                        or email_addresses.filter(verified=True).exists()
                        or not email_addresses.filter(
                            verified=False
                        ).exists()
                    ):
                        skipped += 1
                        self.stdout.write(
                            self.style.WARNING(
                                f"[SKIPPED] User {user.pk}: "
                                "Email verification criteria no longer match."
                            )
                        )
                        continue

                    email = user.email or (
                        email_addresses.first().email
                    )

                    signup_date = user.date_joined

                    _user_line = f"ID={user_id} | Username={user.username} | Email={email} | Signed up={signup_date}"

                    if execute:
                        user.delete()
                        deleted += 1

                        self.stdout.write(
                            self.style.SUCCESS(
                                f"[DELETED] {_user_line}"
                            )
                        )
                    else:
                        self.stdout.write(
                            f"[WOULD DELETE] {_user_line}"
                        )
                        skipped += 1

            except User.DoesNotExist:
                skipped += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"[SKIPPED] User {user_id}: Already deleted."
                    )
                )

            except Exception as exc:
                failed += 1
                self.stdout.write(
                    self.style.ERROR(
                        f"[FAILED] User {user_id}: {exc!r}"
                    )
                )

        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING(
            "Cleanup summary"
        ))
        self.stdout.write(f"Matching users: {total}")
        self.stdout.write(f"Deleted: {deleted}")
        self.stdout.write(f"Skipped: {skipped}")
        self.stdout.write(f"Failed: {failed}")

        if not execute:
            self.stdout.write("")
            self.stdout.write(
                self.style.WARNING(
                    "Dry run completed. Run with --execute to delete users."
                )
            )
        else:
            self.stdout.write("")
            self.stdout.write(
                self.style.SUCCESS("Cleanup completed.")
            )