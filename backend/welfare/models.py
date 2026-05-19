from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class MinistryGroup(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    leader_name = models.CharField(max_length=120, blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Member(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        VISITOR = "visitor", "Visitor"

    member_code = models.CharField(max_length=30, unique=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=40, blank=True)
    household_size = models.PositiveIntegerField(default=1)
    group = models.ForeignKey(
        MinistryGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
    )
    joined_at = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    is_confidential = models.BooleanField(default=False)
    pastoral_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class Contribution(TimeStampedModel):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        MOBILE_MONEY = "mobile_money", "Mobile money"
        BANK_TRANSFER = "bank_transfer", "Bank transfer"
        CARD = "card", "Card"
        CHECK = "check", "Check"

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="contributions")
    receipt_number = models.CharField(max_length=40, unique=True, blank=True)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    contribution_date = models.DateField(default=timezone.localdate)
    method = models.CharField(max_length=30, choices=Method.choices, default=Method.CASH)
    reference = models.CharField(max_length=80, blank=True)
    received_by = models.CharField(max_length=120, blank=True)
    verified_by = models.CharField(max_length=120, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-contribution_date", "-created_at"]
        indexes = [
            models.Index(fields=["contribution_date"]),
            models.Index(fields=["method"]),
        ]

    def __str__(self):
        return f"{self.member.full_name} - {self.amount}"

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            date_part = self.contribution_date.strftime("%Y%m%d")
            count = Contribution.objects.filter(contribution_date=self.contribution_date).count() + 1
            self.receipt_number = f"WF-{date_part}-{count:04d}"
        super().save(*args, **kwargs)


class AssistanceRequest(TimeStampedModel):
    class Category(models.TextChoices):
        FOOD = "food", "Food"
        MEDICAL = "medical", "Medical"
        RENT = "rent", "Rent"
        EDUCATION = "education", "Education"
        FUNERAL = "funeral", "Funeral"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        DECLINED = "declined", "Declined"
        DISBURSED = "disbursed", "Disbursed"

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="assistance_requests")
    category = models.CharField(max_length=30, choices=Category.choices)
    requested_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    approved_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        default=Decimal("0.00"),
    )
    request_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.CharField(max_length=120, blank=True)
    approved_by = models.CharField(max_length=120, blank=True)
    disbursed_at = models.DateField(null=True, blank=True)
    disbursed_by = models.CharField(max_length=120, blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    follow_up_notes = models.TextField(blank=True)
    confidential_notes = models.TextField(blank=True)
    reason = models.TextField()
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-request_date", "-created_at"]
        indexes = [
            models.Index(fields=["request_date"]),
            models.Index(fields=["status"]),
            models.Index(fields=["category"]),
        ]

    def __str__(self):
        return f"{self.member.full_name} - {self.category} - {self.status}"


class AuditLog(TimeStampedModel):
    actor = models.CharField(max_length=120, blank=True)
    action = models.CharField(max_length=80)
    model_name = models.CharField(max_length=80)
    object_id = models.CharField(max_length=80)
    summary = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["model_name", "object_id"]),
            models.Index(fields=["action"]),
        ]

    def __str__(self):
        return f"{self.action} {self.model_name}#{self.object_id}"
