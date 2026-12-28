import os
import sys
# import traceback

import django

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'emarches.settings')
django.setup()


def ded(commit=False):
    from django.db.models import Count, Min
    from django.db import transaction
    from bdc.models import PurchaseOrder

    all_bdc = PurchaseOrder.objects.all()

    print(f"Total items found: {len(all_bdc)}")


    duplicate_items = PurchaseOrder.objects.values(
            "chrono"
        ).annotate(
            total=Count("chrono")
        ).filter(
            total__gt=1
        )


    group_count = duplicate_items.count()
    total_to_delete = sum(g["total"] - 1 for g in duplicate_items)

    print(f"Found {group_count} duplicate groups ({total_to_delete} rows to delete).")

    if not commit:
        print("Dry run only. Pass commit=True to delete.")
        return

    deleted_total = 0

    for group in duplicate_items:
        value = group["chrono"]
        gc = group.get('total')
        # keeper = group.first()
        # keep_id = group["keep_id"]

        print(f"Handling group of { value } ({gc} items).")

        # stale_ids = list(
        #     PurchaseOrder.objects.filter(chrono=value)
        #     .exclude(chrono=keep_id)
        #     .values_list("chrono", flat=True)
        # )

        with transaction.atomic():
            deletable = PurchaseOrder.objects.filter(chrono=value).first()
            deleted = len(deletable)
            #deleted, _ = deletable.delete()
            print(f"\tDelete { deleted } items.")
            deleted_total += deleted

        # while stale_ids:
        #     print(f"\t{ len(stale_ids) } stale items to go.")
        #     with transaction.atomic():
        #         deleted, _ = PurchaseOrder.objects.filter(chrono__in=stale_ids).delete()
        #         deleted_total += deleted

        #     stale_ids = list(
        #         PurchaseOrder.objects.filter(chrono=value)
        #         .exclude(chrono=keep_id)
        #         .values_list("chrono", flat=True)
        #     )

    print(f"Deleted {deleted_total} duplicate rows.")



def main():
    
    # from nas.duu import ddp
    # ddp()

    # from nas.duu import purify
    # purify(10, False)

    refex = True    # Refresh existing
    impli = True   # Import links
    nodce = False   # Skip DCE
    getre = True    # Get results
    ddllk = 30      # Deadline for Tenders links
    bdclk = 240      # Deadline for BDCs links
    ddlrs = 60      # Deadline for Tenders results
    bdcrs = 90      # Deadline for BDCs results

    from worker import linkify, dceify, bdcify, tenderify, resultify
    # dceify()
    # tenderify(linkify(impli, refex, ddllk), refex, nodce, getre)
    bdcify(bdclk)
    # resultify(ddlrs)

    from bonner import save_results
    save_results(bdcrs)


    # ded(True)
    pass


if __name__ == '__main__':
    main()
  
