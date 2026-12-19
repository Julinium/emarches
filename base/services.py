import json
import os

from pathlib import Path
from django.conf import settings as C
from django.utils import timezone
from datetime import timedelta
from django.utils.translation import gettext_lazy as _

CACHE_DIR = os.path.join(C.BASE_DIR, "base/cache/")
CACHE_FILE_STR= os.path.join(CACHE_DIR, "digest.json")
CACHE_FILE = Path(CACHE_FILE_STR)
TOP_COUNT = 5
WINNING_PERIOD = 90


def generate_digest_data():

    from django.db.models import Sum, Count, Case, IntegerField, Q, Value, When
    from base.models import Category, Tender, Client, Concurrent
    # from django.db.models import 
    from django.db.models.functions import Coalesce

    print("Generating tenders digest ...")

    now = timezone.now()
    then = now - timedelta(days=WINNING_PERIOD)

    running_tenders = Tender.objects.filter(
        deadline__gte=now,
        cancelled=False
    )

    # GLOBL FIGURES
    print("\tGetting global figures ...")
    total_tenders = running_tenders.count()
    amount_on_stake = running_tenders.aggregate(total=Sum('estimate'))['total']

    # TOP CATEGORIES
    print(f"\tGetting top {TOP_COUNT} categories ...")
    top_categories_qs = (
        Category.objects
        .annotate(
            total_amount=Sum('tenders__estimate'),
            tender_count=Count('tenders')
        )
        .filter(
            total_amount__isnull=False,
            tender_count__isnull=False
            )
        .order_by('-total_amount', '-tender_count')[:TOP_COUNT]
    )

    top_categories = []
    for item, b in enumerate(top_categories_qs, start=1):
        top_categories.append(
            {
                "id": b.id,
                "label": b.label,
                # "name": b.name,
                "tenders_count": b.tender_count,
                "total_amount": int(b.total_amount),
            }
        )

    # TOP BUYERS / PUBLIC CLIENTS
    print(f"\tGetting top {TOP_COUNT} buyers ...")
    top_buyers_qs = (
        Client.objects
        .annotate(
            total_amount=Sum('tenders__estimate'),
            tender_count=Count('tenders')
        )
        .filter(
            total_amount__isnull=False,
            tender_count__isnull=False
            )
        .order_by('-total_amount', '-tender_count')[:TOP_COUNT]
    )

    top_buyers = []
    for item, b in enumerate(top_buyers_qs, start=1):
        top_buyers.append(
            {
                "number": item,
                "short": b.short,
                "name": b.name,
                "tenders_count": b.tender_count,
                "total_amount": int(b.total_amount),
            }
        )

    # TOP WINNERS
    print(f"\tGetting top {TOP_COUNT} winners ...")
    top_winners_qs = (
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
        .order_by('-total_amount', '-tender_count')[:TOP_COUNT]
    )

    top_winners = []
    for item, w in enumerate(top_winners_qs, start=1):
        top_winners.append(
            {
                "id": w.id,
                "name": w.name,
                "tenders_count": w.tender_count,
                "won_amount": int(w.total_amount),
            }
        )

    # ALL CITIES AND TOP CITIES
    print("\tGenerating cities breakdown ...")
    path = Path(os.path.join(C.BASE_DIR, "scraper/data/regions-cities.json"))
    with path.open(encoding="utf-8") as f:
        regions = json.load(f)

    city_names = [
        city["name"]
        for region in regions
        for city in region.get("cities", [])
    ]

    annotations = {
        f"city_{idx}": Coalesce(
            Sum(
                Case(
                    When(Q(location__icontains=name), then="estimate"),
                    default=Value(0),
                    output_field=IntegerField(),
                )
            ),
            Value(0),
            output_field=IntegerField(),
        )
        for idx, name in enumerate(city_names)
    }

    totals = running_tenders.aggregate(**annotations)

    all_cities = [
        {
            "city": name,
            "amount": int(totals[f"city_{idx}"]),
        }
        for idx, name in enumerate(city_names)
    ]

    print(f"\tGetting top {TOP_COUNT} cities ...")
    cities = [
        {"number": idx, **item}
        for idx, item in enumerate(
            sorted(all_cities, key=lambda row: row["amount"], reverse=True),
            start=1,
        )
    ]
    
    top_cities = cities[:TOP_COUNT]

    data = {
        "total_tenders": total_tenders,
        "amount_on_stake": int(amount_on_stake),
        "top_categories": top_categories,
        "top_buyers": top_buyers,
        "top_winners": top_winners,
        "top_cities": top_cities,
        "generated_at": now.isoformat(),
        "winning_days": WINNING_PERIOD,
        "top_count": TOP_COUNT,
    }

    print("Generated tenders digest.")

    return data


def save_digest_data():

    print("Generating temporary json file ...")
    data = generate_digest_data()

    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = CACHE_FILE.with_suffix(".tmp")

    if not os.path.exists(CACHE_DIR):
        return {}

    with temporary_file.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, default=str)

    # Atomic replacement
    print("Updating json file ...")
    os.replace(temporary_file, CACHE_FILE)
    print("Updated json file successfully.")

    return data


def allow_action(feature, user=None):
    if user is None:
        return False, "login", _("User not logged in")
    
    # if +
    return False

# def add_numbers(number_a, number_b):
#     return number_a + number_b

# x = add_numbers(7, 15)
