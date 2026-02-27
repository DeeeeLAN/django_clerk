import datetime
import logging
from typing import TypeVar
from django.db import models
from lcr_mirror.encoders import PrettyJSONEncoder

logger = logging.getLogger(__name__)


T = TypeVar("T", bound="LCRBaseModel")
class LCRBaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False)

    class Meta:
        abstract = True

    @classmethod
    def update_or_create(cls: type[T], query, defaults) -> tuple[T, bool]:
        created = False
        try:
            instance = cls.objects.get(**query)

        except cls.DoesNotExist:
            instance = cls(**query)
            created = True

        for k, v in defaults.items():
            setattr(instance, k, v)

        instance.save()

        return instance, created



class Member(LCRBaseModel):
    id = models.CharField(max_length=36, primary_key=True)
    name = models.CharField(max_length=255)
    household = models.ForeignKey('Household', on_delete=models.CASCADE, related_name='members', null=True, blank=True)
    moved_out = models.BooleanField(default=False)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)
    profile = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        pass

    def __str__(self) -> str:
        return self.name

    @classmethod
    def api_list_members(cls, lcr_client) -> list[dict]:
        return lcr_client.member_list()

    @classmethod
    def api_get_profile(cls, lcr_client, member_id) -> dict:
        return lcr_client.member_profile(member_id)

    @classmethod
    def from_lcr_data(cls, data):
        try:
            _member, created = cls.update_or_create(
                query={'pk': data['uuid']},
                defaults={
                    'name': data['nameFormats']['listPreferredLocal'],
                    'household_id': data['householdMember']['household']['uuid'],
                    'data': data,
                }
            )
            return _member, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Members from LCR")
        created = 0
        updated = 0
        error = 0
        household_created = 0
        household_updated = 0
        household_error = 0
        members = cls.api_list_members(lcr_client)
        for member in members:
            _household, _created, _error = Household.from_lcr_data(member['householdMember']['household'])
            if _error:
                household_error += 1
            elif _created:
                household_created += 1
            else:
                household_updated += 1
            logger.info("Household sync progress --- synced: %s, created: %s, errors: %s", household_updated, household_created, household_error)

            _member, _created, _error = cls.from_lcr_data(member)
            if _error:
                error += 1
            elif _created:
                created += 1
                if _member and _member.data is not None:
                    _member.profile = cls.api_get_profile(lcr_client, _member.data['legacyCmisId'])
                    _member.save()
            else:
                updated += 1
                if _member and _member.data is not None and _member.profile is None:
                    _member.profile = cls.api_get_profile(lcr_client, _member.data['legacyCmisId'])
                    _member.save()
            logger.info("Member sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)

        for member in cls.objects.exclude(id__in=[m['uuid'] for m in members]):
            member.moved_out = True
            member.save()
        return created, updated

    @classmethod
    def sync_profiles_from_lcr(cls, lcr_client):
        logger.info("Sync Member Profiles from LCR")
        updated = 0
        error = 0
        for member in cls.objects.all():
            try:
                profile = cls.api_get_profile(lcr_client, member.id)
                member.profile = profile
                member.save()
                updated += 1
            except Exception as e:
                error += 1
            logger.info("Member Profile sync progress --- synced: %s, errors: %s", updated, error)
        return updated



class Household(LCRBaseModel):
    id = models.CharField(max_length=36, primary_key=True)
    name = models.CharField(max_length=255)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        pass

    def __str__(self) -> str:
        return self.name

    @classmethod
    def from_lcr_data(cls, data):
        try:
            _household, created = cls.update_or_create(
                query={'pk': data['uuid']},
                defaults={
                    'name': data['directoryPreferredLocal'],
                    'data': data,
                }
            )
            return _household, created, None
        except Exception as e:
            return None, False, e



class Recommend(LCRBaseModel):
    id = models.BigIntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    status = models.CharField(max_length=255)
    expirationDate = models.CharField(max_length=255, null=True, blank=True)
    member = models.OneToOneField('Member', on_delete=models.CASCADE, related_name='recommend', null=True, blank=True)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        pass

    def __str__(self) -> str:
        return self.name

    @classmethod
    def api_list_recommends(cls, lcr_client) -> list[dict]:
        return lcr_client.recommend_status()

    @classmethod
    def from_lcr_data(cls, data):
        try:
            _recommend, created = cls.update_or_create(
                query={'pk': data['id']},
                defaults={
                    'name': data['name'],
                    'status': data['recommendStatus'],
                    'expirationDate': data['expirationDate'],
                    'member_id': Member.objects.get(data__legacyCmisId=data['id']).pk,
                    'data': data,
                }
            )
            return _recommend, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Recommend status from LCR")
        created = 0
        updated = 0
        error = 0
        for recommend in cls.api_list_recommends(lcr_client):
            _recommend, _created, _error = cls.from_lcr_data(recommend)
            if _error:
                error += 1
            elif _created:
                created += 1
            else:
                updated += 1
            logger.info("Recommend sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)
        return created, updated



class Organization(LCRBaseModel):
    id = models.BigIntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)
    parent = models.ForeignKey('Organization', on_delete=models.CASCADE, related_name='children', null=True, blank=True)

    class Meta:
        pass

    def __str__(self) -> str:
        return self.name

    @classmethod
    def api_list_organizations(cls, lcr_client) -> list[dict]:
        return lcr_client.callings()

    @classmethod
    def from_lcr_data(cls, data):
        try:
            _organization, created = cls.update_or_create(
                query={'pk': data['subOrgId']},
                defaults={
                    'name': data['name'],
                    'data': data,
                    'parent_id': data['parentSubOrgId']
                }
            )
            return _organization, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Organizations from LCR")
        created = 0
        updated = 0
        error = 0

        callings_created = 0
        callings_updated = 0
        callings_error = 0

        def process_organization(organization):
            nonlocal created, updated, error, callings_created, callings_updated, callings_error

            callings = organization.get('callings', [])
            del organization['callings']

            children = organization.get('children', [])
            del organization['children']

            _organization, _created, _error = cls.from_lcr_data(organization)
            if _error:
                error += 1
            elif _created:
                created += 1
            else:
                updated += 1
            logger.info("Organization sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)

            for child in children:
                process_organization(child)

            for calling in callings:
                _calling, _created, _error = Calling.from_lcr_data(calling)
                if _error:
                    callings_error += 1
                elif _created:
                    callings_created += 1
                else:
                    callings_updated += 1
                logger.info("Calling sync progress --- synced: %s, created: %s, errors: %s", callings_updated, callings_created, callings_error)


        for organization in cls.api_list_organizations(lcr_client):
            process_organization(organization)

        return created, updated



class Calling(LCRBaseModel):
    id = models.BigIntegerField(primary_key=True)
    position = models.CharField(max_length=255)
    organization = models.ForeignKey('Organization', on_delete=models.CASCADE, related_name='callings', null=True, blank=True)
    member = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='callings', null=True, blank=True)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        pass

    def __str__(self) -> str:
        return f"{self.position} - {self.member and self.member.name or 'Vacant'}"

    @classmethod
    def from_lcr_data(cls, data):
        try:
            defaults={
                'position': data['position'],
                'organization_id': data['subOrgId'],
                'data': data,
            }
            if data.get('memberId'):
                defaults['member_id'] = Member.objects.get(data__legacyCmisId=data['memberId']).pk
            _calling, created = cls.update_or_create(
                query={'pk': data['positionId'] or data['positionTypeId']},
                defaults=defaults
            )
            return _calling, created, None
        except Exception as e:
            return None, False, e



class MoveIn(LCRBaseModel):
    id = models.BigIntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    moveDate = models.CharField(max_length=255)
    member = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='moved_in', null=True, blank=True)
    household = models.ForeignKey('Household', on_delete=models.CASCADE, related_name='moved_in', null=True, blank=True)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        verbose_name = 'Move-in'

    def __str__(self) -> str:
        return self.name

    @classmethod
    def api_list_movein(cls, lcr_client) -> list[dict]:
        return lcr_client.members_moved_in(36)

    @classmethod
    def from_lcr_data(cls, data):
        try:
            _move, created = cls.update_or_create(
                query={'pk': data['id']},
                defaults={
                    'name': data['name'],
                    'moveDate': data['moveDate'],
                    'member_id': Member.objects.get(data__legacyCmisId=data['id']).pk,
                    'household_id': data['householdUuid'],
                    'data': data,
                }
            )
            return _move, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Move-ins from LCR")
        created = 0
        updated = 0
        error = 0
        for move in cls.api_list_movein(lcr_client):
            _move, _created, _error = cls.from_lcr_data(move)
            if _error:
                error += 1
            elif _created:
                created += 1
            else:
                updated += 1
            logger.info("Move-in sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)
        return created, updated



class Companionship(LCRBaseModel):
    member = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='companions', null=True, blank=True)
    companion = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='companion', null=True, blank=True)

    class Meta:
        pass

    def __str__(self) -> str:
        return f"{self.member and self.member.name} and {self.companion and self.companion.name}"

    @classmethod
    def from_lcr_data(cls, member, companion):
        try:
            _companionship, created = cls.update_or_create(
                query={
                    'member_id': member['personUuid'],
                    'companion_id': companion['personUuid'],
                },
                defaults={}
            )
            return _companionship, created, None
        except Exception as e:
            return None, False, e



class Ministering(LCRBaseModel):
    member = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='ministering_assignments', null=True, blank=True)
    assignment = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='assigned_ministers', null=True, blank=True)
    organization = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        verbose_name = 'Ministering Assignment'

    def __str__(self) -> str:
        return f"{self.member and self.member.name} ministers to {self.assignment and self.assignment.name}"

    @classmethod
    def api_list_ministering(cls, lcr_client) -> dict:
        return lcr_client.ministering()

    @classmethod
    def from_lcr_data(cls, member, assignment):
        try:
            _ministering, created = cls.update_or_create(
                query={
                    'member_id': member['personUuid'],
                    'assignment_id': assignment['personUuid'],
                    'organization': assignment['assignType'],
                },
                defaults={}
            )
            return _ministering, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Ministering assignments from LCR")
        created = 0
        updated = 0
        error = 0
        companion_created = 0
        companion_updated = 0
        companion_error = 0
        data = cls.api_list_ministering(lcr_client)
        for org in ['elders', 'reliefSociety']:
            for district in data.get(org, []):
                for companionship in district.get('companionships', []):
                    for minister in companionship.get('ministers', []):
                        for companion in companionship.get('ministers', []):
                            if minister['personUuid'] == companion['personUuid']:
                                continue
                            _companion, _created, _error = Companionship.from_lcr_data(minister, companion)
                            if _error:
                                companion_error += 1
                            elif _created:
                                companion_created += 1
                            else:
                                companion_updated += 1
                            logger.info("Companionship sync progress --- synced: %s, created: %s, errors: %s", companion_updated, companion_created, companion_error)
                        for assignment in companionship.get('assignments', []):
                            _assignment, _created, _error = cls.from_lcr_data(minister, assignment)
                            if _error:
                                error += 1
                            elif _created:
                                created += 1
                            else:
                                updated += 1
                            logger.info("Ministering sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)
        return created, updated



class AccessibleUnit(LCRBaseModel):
    orgId = models.BigIntegerField(primary_key=True)
    orgName = models.CharField(max_length=255)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        verbose_name = 'Accessible Unit'

    def __str__(self) -> str:
        return self.orgName

    @classmethod
    def api_list_accessible_units(cls, lcr_client) -> list[dict]:
        return lcr_client.accessible_units()

    @classmethod
    def from_lcr_data(cls, data):
        try:
            _unit, created = cls.update_or_create(
                query={'pk': data['orgId']},
                defaults={
                    'orgName': data['orgName'],
                    'data': data,
                }
            )
            return _unit, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Accessible Units from LCR")
        created = 0
        updated = 0
        error = 0
        for unit in cls.api_list_accessible_units(lcr_client):
            _unit, _created, _error = cls.from_lcr_data(unit)
            if _error:
                error += 1
            elif _created:
                created += 1
            else:
                updated += 1
            logger.info("Accessible Unit sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)
        return created, updated



class FinancialTransaction(LCRBaseModel):
    id = models.BigIntegerField(primary_key=True)
    postedDate = models.DateTimeField()
    donor = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='donations', null=True, blank=True)
    type = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        verbose_name = 'Financial Transaction'

    def __str__(self) -> str:
        return f"{self.postedDate} | {self.type} - {self.amount}"

    @classmethod
    def api_list_financial_transactions(cls, lcr_client) -> list[dict]:
        data = []
        from_date = (cls.objects.latest('postedDate').postedDate).strftime('%Y-%m-%d') if cls.objects.exists() else (datetime.datetime.now() - datetime.timedelta(days=365)).strftime('%Y-%m-%d')
        to_date = datetime.datetime.now().strftime('%Y-%m-%d')
        for unit in AccessibleUnit.objects.all():
            if unit and unit.data:
                try:
                    data.extend(
                        lcr_client.financial_statement(
                            unit.data['internalAccounts'][0]['internalAccountId'],
                            from_date,
                            to_date,
                        )['data']['internalTransactionDetailLinesByPostedDate']
                    )
                except Exception:
                    logger.exception(
                        "Failed to fetch financial transactions for unit %s (%s)",
                        unit.orgId,
                        unit.orgName,
                    )
        return data

    @classmethod
    def from_lcr_data(cls, data):
        try:
            del data['internalAccount']
            defaults={
                'postedDate': data['postedDate'],
                'type': data['subcategory']['name'],
                'amount': data['amount'],
                'data': data,
            }
            try:
                defaults['donor_id'] = Member.objects.get(profile__individual__mrn=data['donationSlipLine']['slip']['donor']['membershipId']).pk
            except (Member.DoesNotExist, KeyError, ValueError):
                pass

            _transaction, created = cls.update_or_create(
                query={'pk': data['id']},
                defaults=defaults
            )
            return _transaction, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Financial Transactions from LCR")
        created = 0
        updated = 0
        error = 0
        for transaction in cls.api_list_financial_transactions(lcr_client):
            _transaction, _created, _error = cls.from_lcr_data(transaction)
            if _error:
                error += 1
            elif _created:
                created += 1
            else:
                updated += 1
            logger.info("Financial Transaction sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)
        return created, updated



class FinancialParticipant(LCRBaseModel):
    id = models.BigIntegerField(primary_key=True)
    member = models.ForeignKey('Member', on_delete=models.CASCADE, related_name='financial_info', null=True, blank=True)
    data = models.JSONField(null=True, blank=True, encoder=PrettyJSONEncoder)

    class Meta:
        verbose_name = 'Financial Participant'

    def __str__(self) -> str:
        return self.member and self.member.name or str(self.id)

    @classmethod
    def api_list_financial_participants(cls, lcr_client) -> list[dict]:
        data = []
        for unit in AccessibleUnit.objects.all():
            if unit and unit.data:
                try:
                    res = lcr_client.financial_participant_list(unit.orgId)
                    data.extend(res['data']['participants']['results'])
                except Exception:
                    logger.exception(
                        "Failed to fetch financial participants for unit %s (%s)",
                        unit.orgId,
                        unit.orgName,
                    )
        return data

    @classmethod
    def from_lcr_data(cls, data):
        try:
            defaults={
                'data': data,
            }
            try:
                defaults['member_id'] = Member.objects.get(profile__individual__mrn=data['membershipId']).pk
            except (Member.DoesNotExist, KeyError, ValueError):
                pass
            _participant, created = cls.update_or_create(
                query={'pk': data['id']},
                defaults=defaults
            )
            return _participant, created, None
        except Exception as e:
            return None, False, e

    @classmethod
    def sync_from_lcr(cls, lcr_client):
        logger.info("Sync Financial Participants from LCR")
        created = 0
        updated = 0
        error = 0
        for participant in cls.api_list_financial_participants(lcr_client):
            _participant, _created, _error = cls.from_lcr_data(participant)
            if _error:
                error += 1
            elif _created:
                created += 1
            else:
                updated += 1
            logger.info("Financial Participant sync progress --- synced: %s, created: %s, errors: %s", updated, created, error)
        return created, updated
