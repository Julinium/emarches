from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from allauth.account.models import EmailAddress


def purify(age=7, dryrun=True):

    date_fm = timezone.now() - timedelta(days=age)
    execute = not dryrun

    User = get_user_model()

    print("")
    print("Unverified user cleanup")
    print(f"Joined since: {date_fm}")
    print(f"Mode: {'EXECUTION' if execute else 'DRY RUN'}")
    print("")

    if not execute:
        print("DRY RUN: No users will be deleted.")

    candidates = (
        User.objects.filter(
            date_joined__gte=date_fm,
            emailaddress__verified=False,
        )
        .exclude(
            emailaddress__verified=True,
        )
        .distinct()
        .order_by("date_joined", "pk")
    )

    total = candidates.count()

    print(f"Users matching criteria: {total}")
    print("")

    if total == 0:
        print("No matching users found.")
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
                    date_fm <= user.date_joined
                ):
                    skipped += 1
                    print(f"[SKIPPED] User {user.pk}: Signup date no longer matches.")
                    continue

                email_addresses = EmailAddress.objects.filter(user=user)

                if (
                    not email_addresses.exists()
                    or email_addresses.filter(verified=True).exists()
                    or not email_addresses.filter(
                        verified=False
                    ).exists()
                ):
                    skipped += 1
                    print(f"[SKIPPED] User {user.pk}: Email verification criteria no longer match.")
                    continue

                email = user.email or (email_addresses.first().email)

                signup_date = user.date_joined

                _user_line = f"ID={user_id} | Username={user.username} | Email={email} | Signed up={signup_date}"

                if execute:
                    user.delete()
                    deleted += 1

                    print(f"[DELETED] {_user_line}")
                else:
                    print(f"[WOULD DELETE] {_user_line}")
                    skipped += 1

        except User.DoesNotExist:
            skipped += 1
            print(f"[SKIPPED] User {user_id}: Already deleted.")

        except Exception as exc:
            failed += 1
            print(f"[FAILED] User {user_id}: {exc!r}")

    print("")
    print((
        "Cleanup summary"
    ))
    print(f"Matching users: {total}")
    print(f"Deleted: {deleted}")
    print(f"Skipped: {skipped}")
    print(f"Failed: {failed}")

    if not execute:
        print("")
        print("Dry run completed. Run with --execute to delete users.")
    else:
        print("")
        print("Cleanup completed.")


def ddp():
    from bdc.models import PurchaseOrder
    bs = PurchaseOrder.objects.filter(chrono__isnull=True)
    bc = bs.count()
    print(F"Found {bc} items with null chrono.")
    print("Deleting items ...")
    bs.delete()
    
    # i = 0
    # for b in bs:
    #     i += 1
    #     b.delete()
    #     if i % 20 == 1:
    #         print(f"\tDeleted item {i}.")
    print("Finished deleting items")

