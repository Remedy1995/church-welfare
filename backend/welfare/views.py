from decimal import Decimal
import csv

from django.http import HttpResponse
from django.db.models import Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AssistanceRequest, AuditLog, Contribution, Member, MinistryGroup
from .serializers import (
    AssistanceRequestSerializer,
    AuditLogSerializer,
    ContributionSerializer,
    MemberSerializer,
    MinistryGroupSerializer,
)

MONEY_FIELD = DecimalField(max_digits=12, decimal_places=2)


def csv_response(filename, headers, rows):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    writer.writerows(rows)
    return response


def iso_month(value):
    if hasattr(value, "date"):
        return value.date().isoformat()
    return value.isoformat()


class MinistryGroupViewSet(viewsets.ModelViewSet):
    serializer_class = MinistryGroupSerializer
    filterset_fields = ["name"]
    search_fields = ["name", "leader_name"]
    ordering_fields = ["name", "created_at"]

    def get_queryset(self):
        return MinistryGroup.objects.annotate(member_count=Count("members"))

    def perform_create(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "created", instance, instance.name)

    def perform_update(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "updated", instance, instance.name)


class MemberViewSet(viewsets.ModelViewSet):
    serializer_class = MemberSerializer
    filterset_fields = ["status", "group"]
    search_fields = ["member_code", "first_name", "last_name", "phone", "email"]
    ordering_fields = ["last_name", "first_name", "joined_at", "created_at"]

    def get_queryset(self):
        return Member.objects.select_related("group").annotate(
            total_contributed=Coalesce(
                Sum("contributions__amount"),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
            total_assistance=Coalesce(
                Sum(
                    "assistance_requests__approved_amount",
                    filter=Q(assistance_requests__status__in=["approved", "disbursed"]),
                ),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
        )

    def perform_create(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "created", instance, instance.full_name)

    def perform_update(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "updated", instance, instance.full_name)


class ContributionViewSet(viewsets.ModelViewSet):
    serializer_class = ContributionSerializer
    queryset = Contribution.objects.select_related("member")
    filterset_fields = ["member", "method", "contribution_date"]
    search_fields = ["member__first_name", "member__last_name", "member__member_code", "reference"]
    ordering_fields = ["amount", "contribution_date", "created_at"]

    def perform_create(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "created", instance, f"{instance.member.full_name} contributed {instance.amount}")

    def perform_update(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "updated", instance, instance.receipt_number)


class AssistanceRequestViewSet(viewsets.ModelViewSet):
    serializer_class = AssistanceRequestSerializer
    queryset = AssistanceRequest.objects.select_related("member")
    filterset_fields = ["member", "category", "status", "request_date"]
    search_fields = ["member__first_name", "member__last_name", "member__member_code", "reason", "notes"]
    ordering_fields = ["requested_amount", "approved_amount", "request_date", "created_at"]

    def perform_create(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "created", instance, f"{instance.member.full_name} requested {instance.requested_amount}")

    def perform_update(self, serializer):
        instance = serializer.save()
        create_audit(self.request, "updated", instance, f"{instance.member.full_name} request is {instance.status}")


def create_audit(request, action, instance, summary):
    user = getattr(request, "user", None)
    actor = user.get_username() if user and user.is_authenticated else request.headers.get("X-Actor", "")
    AuditLog.objects.create(
        actor=actor,
        action=action,
        model_name=instance.__class__.__name__,
        object_id=str(instance.pk),
        summary=summary,
    )


class DashboardSummaryView(APIView):
    def get(self, request):
        today = timezone.localdate()
        month_start = today.replace(day=1)

        total_contributions = Contribution.objects.aggregate(
            total=Coalesce(Sum("amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD))
        )["total"]
        month_contributions = Contribution.objects.filter(
            contribution_date__gte=month_start
        ).aggregate(total=Coalesce(Sum("amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD)))["total"]
        assistance_disbursed = AssistanceRequest.objects.filter(status="disbursed").aggregate(
            total=Coalesce(Sum("approved_amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD))
        )["total"]

        return Response(
            {
                "active_members": Member.objects.filter(status="active").count(),
                "total_members": Member.objects.count(),
                "total_contributions": total_contributions,
                "month_contributions": month_contributions,
                "pending_requests": AssistanceRequest.objects.filter(status="pending").count(),
                "confidential_members": Member.objects.filter(is_confidential=True).count(),
                "unverified_contributions": Contribution.objects.filter(verified_at__isnull=True).count(),
                "follow_ups_due": AssistanceRequest.objects.filter(
                    follow_up_date__lte=today,
                    status__in=["approved", "disbursed"],
                ).count(),
                "assistance_disbursed": assistance_disbursed,
                "recent_contributions": ContributionSerializer(
                    Contribution.objects.select_related("member")[:5],
                    many=True,
                ).data,
                "urgent_requests": AssistanceRequestSerializer(
                    AssistanceRequest.objects.select_related("member")
                    .filter(status="pending")
                    .order_by("-requested_amount", "request_date")[:5],
                    many=True,
                ).data,
            }
        )


class ReportsView(APIView):
    def get(self, request):
        year = request.query_params.get("year")
        contributions = Contribution.objects.all()
        requests = AssistanceRequest.objects.all()

        if year:
            contributions = contributions.filter(contribution_date__year=year)
            requests = requests.filter(request_date__year=year)

        monthly = (
            contributions.annotate(month=TruncMonth("contribution_date"))
            .values("month")
            .annotate(total=Coalesce(Sum("amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD)))
            .order_by("month")
        )
        by_method = (
            contributions.values("method")
            .annotate(total=Coalesce(Sum("amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD)), count=Count("id"))
            .order_by("method")
        )
        assistance_by_status = (
            requests.values("status")
            .annotate(
                requested=Coalesce(Sum("requested_amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD)),
                approved=Coalesce(Sum("approved_amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD)),
                count=Count("id"),
            )
            .order_by("status")
        )
        assistance_by_category = (
            requests.values("category")
            .annotate(
                requested=Coalesce(Sum("requested_amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD)),
                approved=Coalesce(Sum("approved_amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD)),
                count=Count("id"),
            )
            .order_by("category")
        )

        return Response(
            {
                "year": year,
                "monthly_contributions": [
                    {"month": iso_month(item["month"]), "total": item["total"]} for item in monthly
                ],
                "contributions_by_method": list(by_method),
                "assistance_by_status": list(assistance_by_status),
                "assistance_by_category": list(assistance_by_category),
            }
        )


class MemberLedgerView(APIView):
    def get(self, request, member_id):
        member = get_object_or_404(Member.objects.select_related("group"), pk=member_id)
        contributions = Contribution.objects.filter(member=member)
        assistance = AssistanceRequest.objects.filter(member=member)

        total_contributed = contributions.aggregate(
            total=Coalesce(Sum("amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD))
        )["total"]
        total_assistance = assistance.filter(status__in=["approved", "disbursed"]).aggregate(
            total=Coalesce(Sum("approved_amount"), Value(Decimal("0.00"), output_field=MONEY_FIELD))
        )["total"]

        return Response(
            {
                "member": MemberSerializer(member).data,
                "total_contributed": total_contributed,
                "total_assistance": total_assistance,
                "net_welfare_position": total_contributed - total_assistance,
                "contributions": ContributionSerializer(contributions[:25], many=True).data,
                "assistance_requests": AssistanceRequestSerializer(assistance[:25], many=True).data,
            }
        )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.all()
    filterset_fields = ["action", "model_name", "object_id", "actor"]
    search_fields = ["actor", "model_name", "object_id", "summary"]
    ordering_fields = ["created_at", "action", "model_name"]


class ExportMembersView(APIView):
    def get(self, request):
        rows = (
            Member.objects.select_related("group")
            .order_by("last_name", "first_name")
            .values_list(
                "member_code",
                "first_name",
                "last_name",
                "phone",
                "email",
                "group__name",
                "status",
                "household_size",
                "emergency_contact_name",
                "emergency_contact_phone",
                "is_confidential",
                "joined_at",
            )
        )
        return csv_response(
            "members.csv",
            [
                "Member Code",
                "First Name",
                "Last Name",
                "Phone",
                "Email",
                "Group",
                "Status",
                "Household Size",
                "Emergency Contact",
                "Emergency Phone",
                "Confidential",
                "Joined At",
            ],
            rows,
        )


class ExportContributionsView(APIView):
    def get(self, request):
        contributions = Contribution.objects.select_related("member").order_by("-contribution_date", "-created_at")
        start = request.query_params.get("start")
        end = request.query_params.get("end")
        if start:
            contributions = contributions.filter(contribution_date__gte=start)
        if end:
            contributions = contributions.filter(contribution_date__lte=end)

        rows = contributions.values_list(
            "contribution_date",
            "receipt_number",
            "member__member_code",
            "member__first_name",
            "member__last_name",
            "amount",
            "method",
            "reference",
            "received_by",
            "verified_by",
            "verified_at",
            "notes",
        )
        return csv_response(
            "contributions.csv",
            [
                "Date",
                "Receipt Number",
                "Member Code",
                "First Name",
                "Last Name",
                "Amount",
                "Method",
                "Reference",
                "Received By",
                "Verified By",
                "Verified At",
                "Notes",
            ],
            rows,
        )


class ExportAssistanceRequestsView(APIView):
    def get(self, request):
        requests = AssistanceRequest.objects.select_related("member").order_by("-request_date", "-created_at")
        status = request.query_params.get("status")
        category = request.query_params.get("category")
        if status:
            requests = requests.filter(status=status)
        if category:
            requests = requests.filter(category=category)

        rows = requests.values_list(
            "request_date",
            "member__member_code",
            "member__first_name",
            "member__last_name",
            "category",
            "status",
            "requested_amount",
            "approved_amount",
            "reviewed_by",
            "approved_by",
            "disbursed_at",
            "disbursed_by",
            "follow_up_date",
            "reason",
            "notes",
            "follow_up_notes",
        )
        return csv_response(
            "assistance-requests.csv",
            [
                "Request Date",
                "Member Code",
                "First Name",
                "Last Name",
                "Category",
                "Status",
                "Requested Amount",
                "Approved Amount",
                "Reviewed By",
                "Approved By",
                "Disbursed At",
                "Disbursed By",
                "Follow Up Date",
                "Reason",
                "Notes",
                "Follow Up Notes",
            ],
            rows,
        )
