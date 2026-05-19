from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from welfare.models import AssistanceRequest, Contribution, Member, MinistryGroup


class Command(BaseCommand):
    help = "Seed a small demo dataset for local development."

    def handle(self, *args, **options):
        youth, _ = MinistryGroup.objects.get_or_create(
            name="Youth Ministry",
            defaults={"leader_name": "Grace Mensah", "contact_phone": "+233 20 000 1001"},
        )
        women, _ = MinistryGroup.objects.get_or_create(
            name="Women's Fellowship",
            defaults={"leader_name": "Esther Boateng", "contact_phone": "+233 20 000 1002"},
        )

        members = [
            ("M001", "Daniel", "Okoro", youth),
            ("M002", "Miriam", "Cole", women),
            ("M003", "Samuel", "Adu", youth),
        ]
        created_members = []
        for code, first_name, last_name, group in members:
            member, _ = Member.objects.get_or_create(
                member_code=code,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "phone": "+233 20 000 2000",
                    "group": group,
                },
            )
            created_members.append(member)

        today = timezone.localdate()
        Contribution.objects.get_or_create(
            member=created_members[0],
            reference="DEMO-001",
            defaults={
                "amount": Decimal("120.00"),
                "contribution_date": today,
                "method": "mobile_money",
                "received_by": "Treasury Desk",
            },
        )
        Contribution.objects.get_or_create(
            member=created_members[1],
            reference="DEMO-002",
            defaults={
                "amount": Decimal("75.00"),
                "contribution_date": today,
                "method": "cash",
                "received_by": "Treasury Desk",
            },
        )
        AssistanceRequest.objects.get_or_create(
            member=created_members[2],
            category="medical",
            request_date=today,
            defaults={
                "requested_amount": Decimal("300.00"),
                "reason": "Medication support after a hospital visit.",
                "notes": "Pastoral care team to follow up this week.",
            },
        )

        self.stdout.write(self.style.SUCCESS("Demo welfare records are ready."))
