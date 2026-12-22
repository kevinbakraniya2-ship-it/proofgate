from django.contrib import admin
from .models import VerificationRun


@admin.register(VerificationRun)
class VerificationRunAdmin(admin.ModelAdmin):
    list_display = ("id", "contract_name", "enforce_preconditions", "status", "verified", "created_at")
    list_filter = ("status", "verified", "enforce_preconditions", "contract_name")
    readonly_fields = ("created_at",)