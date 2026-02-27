import logging
from django.core.management.base import BaseCommand
from lcr_mirror.lcr_compat import LCR
import environ

# import debugpy

# debugpy.listen(('0.0.0.0', 5678))
# print("Waiting for debugger attach")
# debugpy.wait_for_client()

logger = logging.getLogger(__name__)

env = environ.Env()


class Command(BaseCommand):
    help = 'Syncs the local database with data in LCR. Split this out to a separate command because it takes a lot longer to run.'

    def handle(self, *args, **options):
        lcr_client = LCR(env.str('LCR_USERNAME'), env.str('LCR_PASSWORD'), env.str('LCR_UNIT_NUMBER'))

        try:
            # ----------------
            # Member
            from lcr_mirror.models import Member

            Member.sync_profiles_from_lcr(lcr_client)

            logger.info(self.style.SUCCESS('Successfully synced Member data from LCR'))

        except Exception as e:
            logger.exception(self.style.ERROR('Failed to sync Member data from LCR'), exc_info=e)
