from django.contrib import admin
from django.http.request import HttpRequest
from .models import (
  Member, 
  Household,
  Recommend,
  Organization,
  Calling,
  MoveIn,
  Companionship,
  Ministering
)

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


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone_number', 'email', 'address']
    inlines = [CallingInline, MoveInInline, CompanionsInline, MinisteringAssignmentInline, MinisteringAssignedInline]
    search_fields = ['name']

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

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ['name', 'filled_positions', 'total_positions', 'parent']
    inlines = [CallingInline]
    search_fields = ['name', 'parent']
    list_filter = ['parent']

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    
    def filled_positions(self, obj: Organization) -> str:
        return obj.callings.filter(member__isnull=False).count()

    def total_positions(self, obj: Organization) -> str:
        return obj.callings.count()
    

@admin.register(Calling)
class CallingAdmin(admin.ModelAdmin):
    list_display = ['position', 'organization', 'member']
    search_fields = ['position', 'organization', 'member']
    list_filter = ['organization']

    def has_change_permission(self, request, obj=None) -> bool:
        return False
    

@admin.register(MoveIn)
class MoveInAdmin(admin.ModelAdmin):
    list_display = ['name', 'moveDate', 'address', 'prior_unit']
    search_fields = ['name', 'moveDate']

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