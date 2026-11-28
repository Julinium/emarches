import json
import os

from pathlib import Path
from django.conf import settings as C
from django.utils import timezone
from datetime import timedelta


CACHE_DIR = os.path.join(C.BASE_DIR, "base/cache/")
CACHE_FILE_STR= os.path.join(CACHE_DIR, "digest.json")
CACHE_FILE = Path(CACHE_FILE_STR)
WINNING_PERIOD = 60


def generate_digest_data():

    from django.db.models import Sum, Count
    from base.models import Tender, Client, Concurrent

    now = timezone.now()
    then = now - timedelta(days=WINNING_PERIOD)

    running_tenders = Tender.objects.filter(
        deadline__gte=now,
        cancelled=False
    )

    total_tenders = running_tenders.count()
    amount_on_stake = running_tenders.aggregate(total=Sum('estimate'))['total']

    top_buyers = (
        Client.objects
        .annotate(
            total_amount=Sum('tenders__estimate'),
            tender_count=Count('tenders')
        )
        .filter(
            total_amount__isnull=False,
            tender_count__isnull=False
            )
        .order_by('-total_amount', '-tender_count')[:5]
    )

    top_winners = (
        Concurrent.objects
        .filter(
            deposits__winner=True,
            deposits__opening__tender__deadline__gte=then,
        ).annotate(
            total_amount=Sum('deposits__amount_w'),
            tender_count=Count('deposits')
        )
        .filter(
            total_amount__isnull=False,
            tender_count__isnull=False
            )
        .order_by('-total_amount', '-tender_count')[:5]
    )

    data = {
        "total_tenders": total_tenders,
        "amount_on_stake": amount_on_stake,
        "top_buyers": top_buyers,
        "top_winners": top_winners,
        "generated_at": now.isoformat(),
    }

    return data


def save_digest_data():
    data = generate_digest_data()
    print("\n\n\n================\n", data, '================\n\n\n')

    # if not os.path.exists(CACHE_DIR):
    #     os.makedirs(CACHE_DIR)

    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = CACHE_FILE.with_suffix(".tmp")
    # temporary_file = os.path.join(CACHE_DIR, os.path.basename(CACHE_FILE).replace('.json', '.tmp'))

    if not os.path.exists(CACHE_DIR):
        return {}

    with temporary_file.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, default=str)

    # Atomic replacement
    os.replace(temporary_file, CACHE_FILE)

    return data

