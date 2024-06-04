from django.contrib import admin
from django.http.request import HttpRequest

import json
from pygments import highlight
from pygments.lexers import JsonLexer
from pygments.formatters import HtmlFormatter

from django.utils.safestring import mark_safe

from .encoders import PrettyJSONEncoder
from .models import (
  Member, 
  Household,
  Recommend,
  Organization,
  Calling,
  MoveIn,
  Companionship,
  Ministering,
  AccessibleUnit,
  FinancialTransaction,
  FinancialParticipant
)

def json_style(instance):
    # Convert the data to sorted, indented JSON
    response = json.dumps(instance.data, sort_keys=True, indent=2)

    # Get the Pygments formatter
    formatter = HtmlFormatter(style='default')

    # Highlight the data
    response = highlight(response, JsonLexer(), formatter)

    # Get the stylesheet
    style = "<style>" + formatter.get_style_defs() + "</style><br>"

    # Safe the output
    return mark_safe(style)


# Register your models here.
class MemberInline(admin.StackedInline):
    model = Member
    extra = 1
    fields = ['name']
    show_change_link = True

class HouseholdInline(admin.StackedInline):
    model = Household
    extra = 1
    fields = ['name']
    show_change_link = True

class RecommendInline(admin.StackedInline):
    model = Recommend
    extra = 1
    fields = ['name']
    show_change_link = True

class OrganizationInline(admin.StackedInline):
    model = Organization
    extra = 1
    fields = ['name']
    show_change_link = True

class CallingInline(admin.StackedInline):
    model = Calling
    extra = 1
    fields = ['position', 'member']
    show_change_link = True

class MoveInInline(admin.StackedInline):
    model = MoveIn
    extra = 1
    fields = ['name']
    show_change_link = True

class CompanionsInline(admin.StackedInline):
    model = Companionship
    extra = 1
    fields = ['member']
    show_change_link = True
    fk_name = 'member'

class MinisteringAssignmentInline(admin.StackedInline):
    model = Ministering
    extra = 1
    fields = ['member']
    show_change_link = True
    fk_name = 'member'

class MinisteringAssignedInline(admin.StackedInline):
    model = Ministering
    extra = 1
    fields = ['assignment']
    show_change_link = True
    fk_name = 'assignment'

class AccessibleUnitInline(admin.StackedInline):
    model = AccessibleUnit
    extra = 1
    fields = ['orgName']
    show_change_link = True

class FinancialTransactionInline(admin.TabularInline):
    model = FinancialTransaction
    extra = 1
    ordering = ['-postedDate']
    fields = ['type', 'amount', 'postedDate']
    show_change_link = True
    classes = ['collapse']

class FinancialParticipantInline(admin.StackedInline):
    model = FinancialParticipant
    extra = 1
    fields = ['id']
    show_change_link = True
    classes = ['collapse']


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone_number', 'email', 'address']
    inlines = [CallingInline, CompanionsInline, MinisteringAssignmentInline, MinisteringAssignedInline, MoveInInline, FinancialTransactionInline, FinancialParticipantInline]
    search_fields = ['name']

    fieldsets = [
        (
            None, {
                'fields': ['id', 'name', 'household', 'moved_out']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        ),
        (
            'Profile', {
                'fields': ['profile'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    
    def phone_number(self, obj: Household) -> str:
        if obj and obj.data:
            return obj.data.get('phoneNumber', '')
        return ''

    def email(self, obj: Household) -> str:
        if obj and obj.data:
            return obj.data.get('email', '')
        return ''
    
    def address(self, obj: Household) -> str:
        if obj and obj.data:
            return obj.data.get('address', {}).get('addressLines', '')
        return ''

@admin.register(Household)
class HouseholdAdmin(admin.ModelAdmin):
    list_display = ['name', 'address']
    inlines = [MemberInline, MoveInInline]
    search_fields = ['name']

    fieldsets = [
        (
            None, {
                'fields': ['id', 'name']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    def address(self, obj: Household) -> str:
        if obj and obj.data:
            return obj.data.get('address', {}).get('addressLines', '')
        return ''
    

@admin.register(Recommend)
class RecommendAdmin(admin.ModelAdmin):
    list_display = ['name', 'status', 'expirationDate']
    search_fields = ['name', 'status', 'expirationDate']
    list_filter = ['status']

    fieldsets = [
        (
            None, {
                'fields': ['id', 'name', 'status', 'expirationDate', 'member']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ['name', 'filled_positions', 'total_positions', 'parent']
    inlines = [CallingInline]
    search_fields = ['name', 'parent']
    list_filter = ['parent']

    fieldsets = [
        (
            None, {
                'fields': ['id', 'name', 'parent']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    
    def filled_positions(self, obj: Organization) -> str:
        return obj.callings.filter(member__isnull=False).count() # type: ignore

    def total_positions(self, obj: Organization) -> str:
        return obj.callings.count() # type: ignore
    

@admin.register(Calling)
class CallingAdmin(admin.ModelAdmin):
    list_display = ['position', 'organization', 'member']
    search_fields = ['position', 'organization', 'member']
    list_filter = ['organization']

    fieldsets = [
        (
            None, {
                'fields': ['id', 'position', 'organization', 'member']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(MoveIn)
class MoveInAdmin(admin.ModelAdmin):
    list_display = ['name', 'moveDate', 'address', 'prior_unit']
    search_fields = ['name', 'moveDate']

    fieldsets = [
        (
            None, {
                'fields': ['id', 'name', 'moveDate', 'member', 'household']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    
    def address(self, obj: Household) -> str:
        if obj and obj.data:
            return obj.data.get('address', '').replace('<br />', ' ')
        return ''
    
    def prior_unit(self, obj: Household) -> str:
        if obj and obj.data:
            return obj.data.get('priorUnitName', '')
        return ''

    

@admin.register(Companionship)
class CompanionshipAdmin(admin.ModelAdmin):
    list_display = ['member', 'companion']
    search_fields = ['member', 'companion']

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(Ministering)
class MinisteringAdmin(admin.ModelAdmin):
    list_display = ['member', 'assignment', 'organization']
    search_fields = ['member', 'assignment', 'organization']
    list_filter = ['organization']

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(AccessibleUnit)
class AccessibleUnitAdmin(admin.ModelAdmin):
    list_display = ['orgName', 'orgId',]
    search_fields = ['orgName', 'orgId']

    fieldsets = [
        (
            None, {
                'fields': ['orgId', 'orgName']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(FinancialTransaction)
class FinancialTransactionAdmin(admin.ModelAdmin):
    list_display = ['donor', 'type', 'amount', 'postedDate']
    search_fields = ['donor', 'type', 'amount', 'postedDate']
    list_filter = ['type']

    fieldsets = [
        (
            None, {
                'fields': ['id', 'postedDate', 'donor', 'type', 'amount']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(FinancialParticipant)
class FinancialParticipantAdmin(admin.ModelAdmin):
    list_display = ['name', 'member']
    search_fields = ['member']
    list_filter = []

    fieldsets = [
        (
            None, {
                'fields': ['id', 'member']
            }
        ),
        (
            'Data', {
                'fields': ['data'],
                'classes': ['collapse']
            }
        )
    ]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    
    def name(self, obj: FinancialParticipant) -> str:
        if obj and obj.member:
            return obj.member.name
        
        if obj and obj.data:
            return obj.data.get('names', {}).get('localUnitDisplayName', str(obj))
        
        if obj:
            return str(obj)
        
        return 'Unknown'
