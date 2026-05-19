from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from welfare.views import (
    AssistanceRequestViewSet,
    AuditLogViewSet,
    ContributionViewSet,
    DashboardSummaryView,
    ExportAssistanceRequestsView,
    ExportContributionsView,
    ExportMembersView,
    MemberLedgerView,
    MemberViewSet,
    MinistryGroupViewSet,
    ReportsView,
)

router = DefaultRouter()
router.register("groups", MinistryGroupViewSet, basename="group")
router.register("members", MemberViewSet, basename="member")
router.register("contributions", ContributionViewSet)
router.register("assistance-requests", AssistanceRequestViewSet)
router.register("audit-logs", AuditLogViewSet)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/dashboard/", DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("api/reports/", ReportsView.as_view(), name="reports"),
    path("api/members/<int:member_id>/ledger/", MemberLedgerView.as_view(), name="member-ledger"),
    path("api/exports/members.csv", ExportMembersView.as_view(), name="export-members"),
    path("api/exports/contributions.csv", ExportContributionsView.as_view(), name="export-contributions"),
    path("api/exports/assistance-requests.csv", ExportAssistanceRequestsView.as_view(), name="export-assistance"),
]
