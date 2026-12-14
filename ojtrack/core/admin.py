"""Django's own admin site (/admin/): a back door for the developers to look at the
tables. The OJTrack admin uses /admin-panel/ instead."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AIValidation, CoordReview, HoursLog, Program, Requirement, Submission, User


@admin.register(User)
class OJUserAdmin(UserAdmin):
    list_display = ('username', 'full_name', 'role', 'program', 'supervisor', 'is_active')
    list_filter = ('role', 'is_active', 'program')
    fieldsets = UserAdmin.fieldsets + (
        ('OJTrack', {'fields': ('role', 'full_name', 'program', 'supervisor', 'company', 'position', 'must_change_password')}),
    )


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'coordinator', 'required_hours', 'start_date', 'end_date')


admin.site.register([Requirement, HoursLog, Submission, AIValidation, CoordReview])
