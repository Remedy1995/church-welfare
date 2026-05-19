from django.contrib import admin

from .models import AssistanceRequest, AuditLog, Contribution, Member, MinistryGroup


@admin.register(MinistryGroup)
class MinistryGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "leader_name", "contact_phone", "created_at")
    search_fields = ("name", "leader_name")


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("member_code", "full_name", "phone", "group", "status", "is_confidential", "joined_at")
    list_filter = ("status", "group", "is_confidential", "joined_at")
    search_fields = ("member_code", "first_name", "last_name", "phone", "email")


@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "member", "amount", "contribution_date", "method", "received_by", "verified_by")
    list_filter = ("method", "contribution_date", "verified_at")
    search_fields = ("receipt_number", "member__first_name", "member__last_name", "reference", "received_by")


@admin.register(AssistanceRequest)
class AssistanceRequestAdmin(admin.ModelAdmin):
    list_display = ("member", "category", "requested_amount", "approved_amount", "status", "request_date", "follow_up_date")
    list_filter = ("status", "category", "request_date", "follow_up_date")
    search_fields = ("member__first_name", "member__last_name", "reviewed_by", "reason")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "model_name", "object_id", "actor", "created_at")
    list_filter = ("action", "model_name", "created_at")
    search_fields = ("actor", "model_name", "object_id", "summary")
    readonly_fields = ("created_at", "updated_at")
