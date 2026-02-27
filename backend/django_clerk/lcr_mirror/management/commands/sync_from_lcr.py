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
    help = 'Syncs the local database with data in LCR'

    def handle(self, *args, **options):
        lcr_client = LCR(env.str('LCR_USERNAME'), env.str('LCR_PASSWORD'), env.str('LCR_UNIT_NUMBER'))
        from lcr_mirror.models import (
            AccessibleUnit,
            FinancialParticipant,
            FinancialTransaction,
            Member,
            Ministering,
            MoveIn,
            Organization,
            Recommend,
        )

        sync_steps = [
            ('Member', Member.sync_from_lcr),
            ('Recommend', Recommend.sync_from_lcr),
            ('Organization', Organization.sync_from_lcr),
            ('MoveIn', MoveIn.sync_from_lcr),
            ('Ministering', Ministering.sync_from_lcr),
            ('AccessibleUnit', AccessibleUnit.sync_from_lcr),
            ('FinancialTransaction', FinancialTransaction.sync_from_lcr),
            ('FinancialParticipant', FinancialParticipant.sync_from_lcr),
        ]

        successful_steps = 0
        failed_steps = 0

        for step_name, sync_function in sync_steps:
            try:
                sync_function(lcr_client)
                successful_steps += 1
                logger.info(self.style.SUCCESS(f'Successfully synced {step_name} data from LCR'))
            except Exception:
                failed_steps += 1
                logger.exception(self.style.ERROR(f'Failed to sync {step_name} data from LCR'))

        if failed_steps == 0:
            logger.info(self.style.SUCCESS(f'Sync complete: {successful_steps} succeeded, {failed_steps} failed'))
        else:
            logger.warning(self.style.WARNING(f'Sync complete with partial failures: {successful_steps} succeeded, {failed_steps} failed'))
