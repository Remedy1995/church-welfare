from rest_framework import serializers

from .models import AssistanceRequest, AuditLog, Contribution, Member, MinistryGroup


class MinistryGroupSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = MinistryGroup
        fields = [
            "id",
            "name",
            "leader_name",
            "contact_phone",
            "member_count",
            "created_at",
            "updated_at",
        ]


class MemberSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    group_name = serializers.CharField(source="group.name", read_only=True)
    total_contributed = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_assistance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Member
        fields = [
            "id",
            "member_code",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "email",
            "address",
            "emergency_contact_name",
            "emergency_contact_phone",
            "household_size",
            "group",
            "group_name",
            "joined_at",
            "status",
            "is_confidential",
            "pastoral_notes",
            "total_contributed",
            "total_assistance",
            "created_at",
            "updated_at",
        ]


class ContributionSerializer(serializers.ModelSerializer):
    member_name = serializers.CharField(source="member.full_name", read_only=True)
    member_code = serializers.CharField(source="member.member_code", read_only=True)

    class Meta:
        model = Contribution
        fields = [
            "id",
            "member",
            "member_name",
            "member_code",
            "receipt_number",
            "amount",
            "contribution_date",
            "method",
            "reference",
            "received_by",
            "verified_by",
            "verified_at",
            "notes",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        reference = attrs.get("reference", "")
        method = attrs.get("method")
        if method in {"mobile_money", "bank_transfer", "card", "check"} and not reference:
            raise serializers.ValidationError({"reference": "A reference is required for non-cash contributions."})
        return attrs


class AssistanceRequestSerializer(serializers.ModelSerializer):
    member_name = serializers.CharField(source="member.full_name", read_only=True)
    member_code = serializers.CharField(source="member.member_code", read_only=True)

    class Meta:
        model = AssistanceRequest
        fields = [
            "id",
            "member",
            "member_name",
            "member_code",
            "category",
            "requested_amount",
            "approved_amount",
            "request_date",
            "status",
            "reviewed_by",
            "approved_by",
            "disbursed_at",
            "disbursed_by",
            "follow_up_date",
            "follow_up_notes",
            "confidential_notes",
            "reason",
            "notes",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        status = attrs.get("status", getattr(self.instance, "status", None))
        approved_amount = attrs.get("approved_amount", getattr(self.instance, "approved_amount", 0))
        disbursed_at = attrs.get("disbursed_at", getattr(self.instance, "disbursed_at", None))

        if status in {"approved", "disbursed"} and approved_amount <= 0:
            raise serializers.ValidationError(
                {"approved_amount": "Approved or disbursed requests must have an approved amount."}
            )
        if status == "disbursed" and not disbursed_at:
            raise serializers.ValidationError({"disbursed_at": "Disbursed requests must include a disbursement date."})
        return attrs


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ["id", "actor", "action", "model_name", "object_id", "summary", "created_at"]
