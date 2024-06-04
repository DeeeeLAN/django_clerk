import logging
from django.core.management.base import BaseCommand
from lcr import API as LCR
import environ
from selenium import webdriver

# import debugpy

# debugpy.listen(('0.0.0.0', 5678))
# print("Waiting for debugger attach")
# debugpy.wait_for_client()

logger = logging.getLogger(__name__)

env = environ.Env()

class Command(BaseCommand):
	help = 'Syncs the local database with data in LCR'

	def handle(self, *args, **options):

		FIREFOX_OPTIONS = webdriver.FirefoxOptions()
		FIREFOX_OPTIONS.add_argument('--headless')
		driver = webdriver.Firefox(options=FIREFOX_OPTIONS)

		lcr_client = LCR(env.str('LCR_USERNAME'), env.str('LCR_PASSWORD'), env.str('LCR_UNIT_NUMBER'), driver=driver)
		
		try:
			# ----------------
			# Member
			from lcr_mirror.models import Member

			Member.sync_from_lcr(lcr_client)

			# ----------------
			# Recommend
			from lcr_mirror.models import Recommend

			Recommend.sync_from_lcr(lcr_client)

			# ----------------
			# Organization
			from lcr_mirror.models import Organization

			Organization.sync_from_lcr(lcr_client)

			# ----------------
			# Move ins
			from lcr_mirror.models import MoveIn

			MoveIn.sync_from_lcr(lcr_client)

			# ----------------
			# Ministering
			from lcr_mirror.models import Ministering

			Ministering.sync_from_lcr(lcr_client)

			# ----------------
			# Accessible Unit
			from lcr_mirror.models import AccessibleUnit

			AccessibleUnit.sync_from_lcr(lcr_client)

			# ----------------
			# Financial Transactions
			from lcr_mirror.models import FinancialTransaction

			FinancialTransaction.sync_from_lcr(lcr_client)

			# ----------------
			# Participant List
			from lcr_mirror.models import FinancialParticipant

			FinancialParticipant.sync_from_lcr(lcr_client)


			logger.info(self.style.SUCCESS('Successfully synced Member data from LCR'))

		except Exception as e:
			logger.exception(self.style.ERROR('Failed to sync Member data from LCR'), exc_info=e)
