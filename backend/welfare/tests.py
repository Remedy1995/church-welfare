from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from .models import Contribution, Member


class DashboardSummaryTests(TestCase):
    def test_dashboard_summary_includes_core_totals(self):
        member = Member.objects.create(member_code="M100", first_name="Ada", last_name="Stone")
        Contribution.objects.create(member=member, amount=Decimal("50.00"))

        response = APIClient().get("/api/dashboard/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["active_members"], 1)
        self.assertEqual(Decimal(response.data["total_contributions"]), Decimal("50"))


class ReportsTests(TestCase):
    def test_reports_group_contributions_and_assistance(self):
        member = Member.objects.create(member_code="M101", first_name="Nia", last_name="Reed")
        Contribution.objects.create(member=member, amount=Decimal("25.00"), method="cash")

        response = APIClient().get("/api/reports/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["contributions_by_method"][0]["method"], "cash")
        self.assertEqual(Decimal(response.data["contributions_by_method"][0]["total"]), Decimal("25"))
