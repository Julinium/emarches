from django.core.management.base import BaseCommand
from base.services import save_digest_data


class Command(BaseCommand):
    help = "Generates a digest and saves results into [BASE_DIR]/base/cache/digest.json"

    def handle(self, *args, **kwargs):

        sfo = self.style.NOTICE("Started generating digest ...")
        self.stdout.write(sfo)
        sd = save_digest_data()
        sfo = self.style.HTTP_SUCCESS("Done generating digest.")
        self.stdout.write(sfo)
        sfo = self.style.SUCCESS(f"returned data\n:{sd}")
        self.stdout.write(sfo)