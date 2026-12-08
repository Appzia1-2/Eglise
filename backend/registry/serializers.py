from datetime import date

from rest_framework import serializers
from .models import Baptism, Bill, Church, DeathRegister, Designation, DheshaKuri, Diocese,FinancialYear, Events,ReceiptMaster, ContraMaster,  ReceiptLine, LedgerEntry,  Grade,BankAccount, Priest,  RegisterSetting, Relationship, TombFee, TombType, UpgradeRequest,  Ward, Family, Member, Offering, VisitorMaster, Subscription, AccountGroupMaster, AccountLedgerMaster, PaymentMaster,  QurbanaReceipts, CommitteeMaster, LegacyBaptism, LegacyMarriage, LegacyDeath
from .services import can_add_member, generate_folio_number, generate_register_number
from rest_framework import serializers
from .models import Package
from .models import ChurchSubscription, Package
from django.utils import timezone
from django.db import models
from .models import get_cash_ledger, get_bank_ledger
from rest_framework import serializers
from registry.models import Diocese
from django.db.models import Sum
from rest_framework import serializers
from registry.models import Diocese
from decimal import Decimal

class DioceseSerializer(serializers.ModelSerializer):
    country_name = serializers.SerializerMethodField()
    full_address = serializers.SerializerMethodField()
    church_count = serializers.SerializerMethodField()
    code = serializers.SerializerMethodField()

    # ✅ NEW — convert django_countries Country → plain string
    country = serializers.SerializerMethodField()

    class Meta:
        model = Diocese
        fields = [
            'id',
            'code',
            'name',
            'metropolitan_name',
            'email',
            'phone_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'country',
            'country_name',
            'postal_code',
            'website',
            'full_address',
            'is_active',
            'church_count',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'code',
            'church_count',
            'created_at',
            'updated_at',
        ]

    def get_code(self, obj):
        return f"DIO-{obj.id:03d}"

    def get_country(self, obj):
        """Return ISO code (e.g. 'IN') or None."""
        if not obj.country:
            return None
        return obj.country.code

    def get_country_name(self, obj):
        return obj.country.name if obj.country else None

    def get_full_address(self, obj):
        return obj.get_full_address()

    def get_church_count(self, obj):
        return obj.churches.count()


class DioceseListSerializer(serializers.ModelSerializer):
    """
    Simplified Diocese serializer for list views.
    """
    country_name = serializers.SerializerMethodField()
    church_count = serializers.SerializerMethodField()
    code = serializers.SerializerMethodField()

    # ✅ NEW — convert django_countries Country → plain string
    country = serializers.SerializerMethodField()

    class Meta:
        model = Diocese
        fields = [
            'id',
            'code',
            'name',
            'metropolitan_name',
            'city',
            'state',
            'country',
            'country_name',
            'church_count',
            'is_active',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'code',
            'church_count',
            'created_at',
            'updated_at',
        ]

    def get_code(self, obj):
        return f"DIO-{obj.id:03d}"

    def get_country(self, obj):
        """Return ISO code (e.g. 'IN') or None."""
        if not obj.country:
            return None
        return obj.country.code

    def get_country_name(self, obj):
        return obj.country.name if obj.country else None

    def get_church_count(self, obj):
        return obj.churches.count()


class DioceseCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Diocese
        fields = [
            'name',
            'metropolitan_name',
            'email',
            'phone_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'country',
            'postal_code',
            'website',
            'is_active',
        ]

    def validate_email(self, value):
        qs = Diocese.objects.filter(email=value)

        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                "A diocese with this email already exists."
            )

        return value

class ChurchListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Church
        fields = [
            "id",
            "name",
            "city",
            "diocese_name",
            "email",
            "phone_number",
            "is_active",
            "created_at",
        ]

class ChurchSelfUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Church
        fields = [
            "name", "established_year", "registration_number", "currency",
            "address", "address_line1", "city", "state",
            "country", "postal_code",
            "email", "phone_number", "alternate_phone", "website", "logo",
        ]


# registry/serializers.py - Update ChurchDetailSerializer
class ChurchDetailSerializer(serializers.ModelSerializer):
    subscription = serializers.SerializerMethodField()
    administrators = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    admin_count = serializers.SerializerMethodField()
    document_count = serializers.SerializerMethodField()
    current_package = serializers.SerializerMethodField()
    diocese_name = serializers.SerializerMethodField()
    is_verified = serializers.SerializerMethodField()
    logo_url = serializers.SerializerMethodField()

    # ✅ NEW — convert django_countries Country → plain string
    country = serializers.SerializerMethodField()

    class Meta:
        model = Church
        fields = "__all__"
        read_only_fields = ['id', 'code', 'created_at', 'updated_at']

    # =========================================================
    # COUNTRY (fixes: TypeError: Object of type Country is not JSON serializable)
    # =========================================================
    def get_country(self, obj):
        """
        django_countries' CountryField returns a Country object,
        which DRF's JSON encoder doesn't know how to serialize.

        Return the ISO code as a plain string so JSON works.
        """
        if not obj.country:
            return None
        return obj.country.code

    # =========================================================
    # SUBSCRIPTION
    # =========================================================
    def get_subscription(self, obj):
        subscription = getattr(obj, 'subscription', None)
        if not subscription:
            return None

        today = timezone.now().date()
        days_remaining = None
        progress_pct = 0

        if subscription.end_date:
            days_remaining = (subscription.end_date - today).days
            if days_remaining < 0:
                days_remaining = 0

            total_days = (subscription.end_date - subscription.start_date).days if subscription.start_date else 1
            used_days = (today - subscription.start_date).days if subscription.start_date else 0
            if total_days > 0:
                progress_pct = round((used_days / total_days) * 100, 2)
                if progress_pct > 100:
                    progress_pct = 100
                if progress_pct < 0:
                    progress_pct = 0

        return {
            'id': subscription.id,
            'package_name': subscription.package.name if subscription.package else None,
            'locked_package_name': subscription.locked_package_name,
            'package_id': subscription.package.id if subscription.package else None,
            'billing_cycle': subscription.billing_cycle,
            'payment_status': subscription.payment_status,
            'is_active': subscription.is_active,
            'start_date': subscription.start_date,
            'end_date': subscription.end_date,
            'started_on': subscription.start_date,
            'renews_on': subscription.end_date,
            'next_billing_date': subscription.end_date,
            'created_at': subscription.created_at,
            'days_remaining': days_remaining,
            'progress_pct': progress_pct,
            'duration_months': subscription.duration_months,
            'custom_capacity': subscription.custom_capacity,
            'credit_balance': float(subscription.credit_balance) if subscription.credit_balance else 0,
            'annual_value': float(subscription.get_total_price()) if subscription.get_total_price() else None,
        }

    # =========================================================
    # ADMINISTRATORS
    # =========================================================
    def get_administrators(self, obj):
        users = User.objects.filter(church=obj, role='CHURCH', is_active=True)
        return [
            {
                'id': user.id,
                'name': user.get_full_name() or user.email,
                'email': user.email,
                'role': 'Administrator',
                'status': 'Active' if user.is_active else 'Inactive'
            }
            for user in users
        ]

    def get_member_count(self, obj):
        return obj.members.filter(is_active=True, expired=False).count()

    def get_admin_count(self, obj):
        return User.objects.filter(church=obj, role='CHURCH', is_active=True).count()

    def get_document_count(self, obj):
        # Placeholder - implement if you have a Document model
        return 0

    def get_current_package(self, obj):
        subscription = getattr(obj, 'subscription', None)
        if subscription and subscription.package:
            return subscription.package.name
        return None

    def get_diocese_name(self, obj):
        if obj.diocese:
            return obj.diocese.name
        return None

    def get_is_verified(self, obj):
        return obj.is_active

    def get_logo_url(self, obj):
        request = self.context.get('request')
        if obj.logo and hasattr(obj.logo, 'url'):
            try:
                if request:
                    return request.build_absolute_uri(obj.logo.url)
                return obj.logo.url
            except Exception:
                return None
        return None

from rest_framework import serializers
from .models import Package, Church, ChurchSubscription, Bill

class PackageSerializer(serializers.ModelSerializer):
    is_in_use = serializers.SerializerMethodField()
    church_count = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()
    
    class Meta:
        model = Package
        fields = [
            "id", "code", "name", "member_limit",
            "rate_per_member_monthly", "rate_per_member_yearly",
            "is_active", "is_in_use", "church_count",
            "can_edit", "can_delete", "created_at", "updated_at",
        ]
        read_only_fields = ['code', 'created_at', 'updated_at']
    
    def get_is_in_use(self, obj):
        return obj.is_in_use
    
    def get_church_count(self, obj):
        return obj.church_count
    
    def get_can_edit(self, obj):
        return obj.can_edit_or_delete()
    
    def get_can_delete(self, obj):
        return obj.can_edit_or_delete()
    
    def validate_member_limit(self, value):
        """Validate member_limit is required and unique"""
        if value is None:
            raise serializers.ValidationError("Member limit is required")
        if value < 0:
            raise serializers.ValidationError("Member limit cannot be negative")
        
        # Check for uniqueness
        instance = getattr(self, 'instance', None)
        if instance:
            # For update operations - exclude current instance
            if Package.objects.exclude(pk=instance.pk).filter(member_limit=value).exists():
                raise serializers.ValidationError(
                    f"Member limit {value} is already in use by another package. Please use a different limit."
                )
        else:
            # For create operations
            if Package.objects.filter(member_limit=value).exists():
                raise serializers.ValidationError(
                    f"Member limit {value} is already in use. Please use a different limit."
                )
        
        return value

class SubscribeSerializer(serializers.Serializer):
    package_id = serializers.IntegerField()
    billing_cycle = serializers.ChoiceField(choices=['MONTHLY', 'YEARLY'])
    capacity = serializers.IntegerField(required=False, allow_null=True)
    
    def validate(self, data):
        package_id = data.get('package_id')
        billing_cycle = data.get('billing_cycle')
        capacity = data.get('capacity')
        
        try:
            package = Package.objects.get(id=package_id, is_active=True)
        except Package.DoesNotExist:
            raise serializers.ValidationError("Package not found or inactive")
        
        data['package'] = package
        
        # Validate capacity
        if package.member_limit:
            if capacity and capacity > package.member_limit:
                raise serializers.ValidationError(
                    f"Capacity exceeds package limit of {package.member_limit}"
                )
        
        return data




class WardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ward
        fields = "__all__"
        read_only_fields = ("church",)

    def validate_ward_number(self, value):
        church = self.context["church"]

        qs = Ward.objects.filter(church=church, ward_number=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                f'Ward number {value} already exists in this church.'
            )
        return value

    def create(self, validated_data):
        validated_data["church"] = self.context["church"]
        return super().create(validated_data)

class FamilySerializer(serializers.ModelSerializer):
    class Meta:
        model = Family
        fields = [
            "id",
            "church",
            "family_name",
            "history",
            "origin",
            "created_at",
            "updated_at",
        ]
        read_only_fields = (
            "id",
            "church",
            "created_at",
            "updated_at",
        )

    def validate_family_name(self, value):
        value = value.strip().capitalize()
        church = self.context["church"]

        qs = Family.objects.filter(
            church=church,
            family_name=value
        )

        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                f'A family named "{value}" already exists in this church.'
            )

        return value

    def create(self, validated_data):
        validated_data["church"] = self.context["church"]
        return super().create(validated_data)

class TombTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TombType
        fields = "__all__"
        read_only_fields = ("church", "created_at", "updated_at")  # ✅ Added timestamps


class TombFeeSerializer(serializers.ModelSerializer):

    class Meta:
        model = TombFee
        fields = "__all__"
        read_only_fields = ("church", "created_at", "updated_at")

    def validate(self, data):
        request = self.context.get("request")
        church = request.user.church
        tomb_type = data.get("tomb_type")
        indication = (data.get("indication") or "").strip()

        if not tomb_type:
            raise serializers.ValidationError(
                {"tomb_type": "This field is required."}
            )

        if tomb_type.church != church:
            raise serializers.ValidationError(
                {"tomb_type": "Invalid tomb type for this church."}
            )

        if not indication:
            raise serializers.ValidationError(
                {"indication": "Indication is required."}
            )

        qs = TombFee.objects.filter(
            church=church,
            tomb_type=tomb_type,
            indication=indication,
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError({
                "indication": (
                    "A tomb fee with this tomb type and indication "
                    "already exists for this church."
                )
            })

        return data

class DesignationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Designation
        fields = "__all__"
        read_only_fields = ("church", "reserved") # ✅ reserved is locked

    def validate_designation_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Designation name cannot be empty.")
            
        request = self.context.get("request")
        church = request.user.church if request else getattr(self.instance, "church", None)
        
        # Case-insensitive uniqueness check
        qs = Designation.objects.filter(church=church, designation_name__iexact=value.strip())
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
            
        if qs.exists():
            raise serializers.ValidationError(f'Designation "{value}" already exists in this church.')
            
        return value.strip()

    # ✅ Block edits on system reserved designations
    def update(self, instance, validated_data):
        if instance.reserved:
            raise serializers.ValidationError(
                "This is a system default designation and cannot be edited."
            )
        return super().update(instance, validated_data)

class DioceseSerializer(serializers.ModelSerializer):

    class Meta:
        model = Diocese
        fields = "__all__"
        read_only_fields = ("church",)

    def validate_phone_number(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Phone number must contain digits only")

        if len(value) < 10:
            raise serializers.ValidationError("Phone number must be at least 10 digits")

        return value

from datetime import date as date_cls

from django.db.models import Q
from rest_framework import serializers

from registry.models import Priest


class PriestSerializer(serializers.ModelSerializer):
 
    # ========================================================
    # DESIGNATION
    # ========================================================
 
    designation_label = serializers.CharField(
        source="get_designation_display",
        read_only=True
    )
 
    # ========================================================
    # IMAGE URL
    # ========================================================
 
    image_url = serializers.SerializerMethodField(
        read_only=True
    )
 
    # ========================================================
    # STATUS
    # ========================================================
 
    status = serializers.SerializerMethodField(
        read_only=True
    )
 
    class Meta:
        model = Priest
 
        fields = [
            # ==================================================
            # ID / CHURCH
            # ==================================================
 
            "id",
            "church",
 
            # ==================================================
            # IMAGE
            # ==================================================
 
            "image",
            "image_url",
 
            # ==================================================
            # BASIC INFORMATION
            # ==================================================
 
            "name",
            "family_name",
            "designation",
            "designation_label",
            "phone_number",
 
            # ==================================================
            # SERVICE INFORMATION
            # ==================================================
 
            "date_from",
            "date_to",
 
            # ==================================================
            # ADDRESS
            # ==================================================
 
            "address_line1",
            "address_line2",
            "city",
            "state",
            "country",
            "postal_code",
 
            # ==================================================
            # ACTIVE
            # ==================================================
 
            "is_active",
 
            # ==================================================
            # CALCULATED
            # ==================================================
 
            "status",
 
            # ==================================================
            # RECORD INFORMATION
            # ==================================================
 
            "created_at",
            "updated_at",
        ]
 
        read_only_fields = [
            "id",
            "church",
            "image_url",
            "designation_label",
            "status",
            "created_at",
            "updated_at",
        ]
 
    # ========================================================
    # IMAGE URL
    # ========================================================
 
    def get_image_url(self, obj):
 
        request = self.context.get("request")
 
        if not obj.image:
            return None
 
        try:
            url = obj.image.url
 
            if request:
                return request.build_absolute_uri(url)
 
            return url
 
        except Exception:
            return None
 
    # ========================================================
    # STATUS
    # ========================================================
 
    def get_status(self, obj):
 
        today = date_cls.today()
 
        # ----------------------------------------------------
        # Manually inactive
        # ----------------------------------------------------
 
        if not obj.is_active:
            return "PREVIOUS"
 
        # ----------------------------------------------------
        # Service hasn't started
        # ----------------------------------------------------
 
        if obj.date_from and obj.date_from > today:
            return "UPCOMING"
 
        # ----------------------------------------------------
        # Currently serving
        # ----------------------------------------------------
 
        if obj.date_from and obj.date_from <= today:
 
            # Ongoing
            if obj.date_to is None:
                return "CURRENT"
 
            # End date has not passed
            if obj.date_to >= today:
                return "CURRENT"
 
        # ----------------------------------------------------
        # Previous
        # ----------------------------------------------------
 
        return "PREVIOUS"
 
    # ========================================================
    # VALIDATION
    # ========================================================
 
    def validate(self, data):
 
        request = self.context.get("request")
 
        if not request or not request.user.is_authenticated:
            return data
 
        church = getattr(
            request.user,
            "church",
            None
        )
 
        if not church:
            raise serializers.ValidationError({
                "detail":
                    "No church is associated with this account."
            })
 
        # ====================================================
        # VALUES
        # ====================================================
 
        designation = data.get(
            "designation",
            getattr(
                self.instance,
                "designation",
                "MAIN"
            )
        )
 
        date_from = data.get(
            "date_from",
            getattr(
                self.instance,
                "date_from",
                None
            )
        )
 
        date_to = data.get(
            "date_to",
            getattr(
                self.instance,
                "date_to",
                None
            )
        )
 
        is_active = data.get(
            "is_active",
            getattr(
                self.instance,
                "is_active",
                True
            )
        )
 
        today = date_cls.today()
 
        # ====================================================
        # DATE FROM REQUIRED
        # ====================================================
 
        if not date_from:
 
            raise serializers.ValidationError({
                "date_from":
                    "Serving-from date is required."
            })
 
        # ====================================================
        # DATE VALIDATION
        # ====================================================
 
        if date_to and date_from:
 
            if date_to < date_from:
 
                raise serializers.ValidationError({
                    "date_to":
                        "Serving-to date cannot be earlier "
                        "than serving-from date."
                })
 
        # ====================================================
        # CURRENTLY SERVING
        # ====================================================
 
        if is_active and date_to:
 
            raise serializers.ValidationError({
                "date_to":
                    "A currently serving vicar cannot have "
                    "a Serving To date."
            })
 
        # ====================================================
        # PREVIOUS VICAR
        # ====================================================
 
        if not is_active and not date_to:
 
            raise serializers.ValidationError({
                "date_to":
                    "Serving-to date is required for a "
                    "previous vicar."
            })
 
        # ====================================================
        # ASSISTANT VICAR
        #
        # MAXIMUM 3 CURRENT ASSISTANT VICARS
        #
        # Assistants CAN overlap.
        # ====================================================
 
        if designation == "ASSISTANT" and is_active:
 
            assistant_count = Priest.objects.filter(
                church=church,
                designation="ASSISTANT",
                is_active=True,
 
                # Already started serving
                date_from__isnull=False,
                date_from__lte=today
            ).filter(
                # Still serving
                Q(date_to__isnull=True) |
                Q(date_to__gte=today)
            )
 
            # Don't count the same record when editing
            if self.instance:
 
                assistant_count = assistant_count.exclude(
                    pk=self.instance.pk
                )
 
            if assistant_count.count() >= 3:
 
                raise serializers.ValidationError({
                    "designation":
                        "Maximum of 3 active Assistant "
                        "Vicars are allowed."
                })
 
        # ====================================================
        # VICAR
        #
        # ONLY ONE VICAR
        #
        # Assistant Vicars are completely ignored here.
        # ====================================================
 
        if designation == "MAIN":
 
            # ================================================
            # CHECK IF THIS VICAR WILL BE IN ACTIVE PERIOD
            # ================================================
 
            is_serving_period = (
                date_from and
                date_from <= today and
                (date_to is None or date_to >= today)
            )
 
            # Only validate overlap if this vicar is/will be actively serving
            if is_serving_period:
 
                existing_vicars = Priest.objects.filter(
                    church=church,
                    designation="MAIN"
                )
 
                # Don't compare with itself during edit
                if self.instance:
 
                    existing_vicars = existing_vicars.exclude(
                        pk=self.instance.pk
                    )
 
                for existing in existing_vicars:
 
                    existing_start = existing.date_from
                    existing_end = existing.date_to
 
                    if not existing_start:
                        continue
 
                    # ========================================
                    # SKIP PAST VICARS
                    # ========================================
 
                    # If existing vicar already finished, no conflict
                    if existing_end and existing_end < today:
                        continue
 
                                        # ========================================
                    # EXISTING VICAR IS ONGOING
                    # ========================================
                    #
                    # Do NOT raise here. The model's save() will
                    # auto-close the previous open vicar by setting
                    # its date_to = new.date_from - 1 day and
                    # is_active = False. This allows a smooth
                    # handover without a manual edit.
                    #
                    # Genuine overlaps (existing vicar has a known
                    # end date and the new vicar starts before it)
                    # are still rejected by the check below.
                    # ========================================

                    if existing_end is None:
                        continue
 
                    # ========================================
                    # EXISTING VICAR HAS AN END DATE
                    # ========================================
 
                    # New Vicar starts on or before old Vicar ends
                    if date_from < existing_end:
 
                        until = existing_end.strftime(
                            "%d %b %Y"
                        )
 
                        raise serializers.ValidationError({
                            "date_from": (
                                f"{existing.name} is already "
                                f"serving as Vicar until {until}. "
                                "The service period cannot overlap."
                            )
                        })
 
        # ====================================================
        # DONE
        # ====================================================
 
        return data
    
from datetime import date

from django.db import DataError, IntegrityError
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth import get_user_model

from rest_framework import serializers

from .models import Member

import logging


logger = logging.getLogger(__name__)

# ============================================================
# CUSTOM USER MODEL
# ============================================================

User = get_user_model()


# ============================================================
# MEMBER SERIALIZER
# ============================================================

class MemberSerializer(serializers.ModelSerializer):

    class Meta:
        model = Member
        fields = "__all__"

        read_only_fields = (
            "church",
            "age",
            "ward",
            "address",
            "family_image",
        )

    # ========================================================
    # DATE OF BIRTH
    # ========================================================

    def validate_dob(self, value):

        if value and value > date.today():
            raise serializers.ValidationError(
                "Date of birth cannot be in the future."
            )

        return value

    # ========================================================
    # EMAIL
    # ========================================================

    def validate_email(self, value):
        if not value:
            return value

        # If updating the same member, exclude them from the check
        qs = Member.objects.filter(email=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                "This email is already used by another member in the system."
            )

        # Ensure the User login username doesn't conflict
        if User.objects.filter(username=value).exists():
            if not (self.instance and self.instance.email == value):
                raise serializers.ValidationError(
                    "This email is already used as a login username."
                )

        return value

    # ========================================================
    # SPOUSE
    # ========================================================

    def validate_spouse(self, value):

        if not value:
            return value

        # ----------------------------------------------------
        # Cannot be own spouse
        # ----------------------------------------------------

        if (
            self.instance
            and value.pk == self.instance.pk
        ):
            raise serializers.ValidationError(
                "A member cannot be their own spouse."
            )

        # ----------------------------------------------------
        # Gender validation
        # ----------------------------------------------------

        if (
            self.instance
            and self.instance.gender == value.gender
        ):
            raise serializers.ValidationError(
                "Spouse must be of opposite gender."
            )

        # ----------------------------------------------------
        # Already married
        # ----------------------------------------------------

        if (
            value.spouse
            and (
                not self.instance
                or value.spouse.pk != self.instance.pk
            )
        ):
            raise serializers.ValidationError(
                "This person is already married to someone else."
            )

        # ----------------------------------------------------
        # Expired member
        # ----------------------------------------------------

        if value.expired:
            raise serializers.ValidationError(
                "Cannot set an expired member as spouse."
            )

        return value

    # ========================================================
    # MAIN VALIDATION
    # ========================================================

    def validate(self, data):

        # ====================================================
        # IMPORTANT
        # ====================================================
        #
        # DO NOT call can_add_member() here.
        #
        # Subscription capacity applies ONLY to FAMILY HEADS.
        #
        # Dependents are allowed under an existing family head
        # and DO NOT consume subscription capacity.
        #
        # ====================================================

        # ====================================================
        # SPOUSE ONLY FOR MARRIED MEMBERS
        # ====================================================
        #
        # Only values sent in this request are checked, so an
        # existing record (e.g. a widowed member who still has
        # a spouse link) can be edited without being blocked.
        #
        # ====================================================

        marital_status = data.get(
            "marital_status",
            getattr(
                self.instance,
                "marital_status",
                None,
            ),
        )

        incoming_spouse = data.get("spouse")

        incoming_spouse_name = (
            data.get("spouse_name") or ""
        ).strip()

        if (
            marital_status != "MARRIED"
            and (
                incoming_spouse
                or incoming_spouse_name
            )
        ):

            raise serializers.ValidationError({
                "spouse_name":
                    "Spouse can only be added when marital status is Married."
            })

        # ====================================================
        # CREATE
        # ====================================================

        if not self.instance:

            # ------------------------------------------------
            # Family head cannot be created through this API
            # ------------------------------------------------

            if data.get("is_family_head"):

                raise serializers.ValidationError({
                    "is_family_head":
                        "Use family head API to create family head."
                })

            # ------------------------------------------------
            # Required family
            # ------------------------------------------------

            family = data.get("family")

            if not family:

                raise serializers.ValidationError({
                    "family":
                        "Family is required."
                })

            # ------------------------------------------------
            # House information
            # ------------------------------------------------

            house_name = data.get(
                "house_name"
            )

            house_sequence = data.get(
                "house_sequence",
                1
            )

            if not house_name:

                raise serializers.ValidationError({
                    "house_name":
                        "House name is required."
                })

            # ------------------------------------------------
            # Address cannot be manually assigned
            # ------------------------------------------------

            if data.get("address"):

                raise serializers.ValidationError({
                    "address":
                        "Address should not be assigned manually."
                })

            # ------------------------------------------------
            # Ward cannot be manually assigned
            # ------------------------------------------------

            if data.get("ward"):

                raise serializers.ValidationError({
                    "ward":
                        "Ward should not be assigned manually."
                })

            # ------------------------------------------------
            # Family image only for family head
            # ------------------------------------------------

            if data.get("family_image"):

                raise serializers.ValidationError({
                    "family_image":
                        "Family image can only be uploaded for family head."
                })

            # ------------------------------------------------
            # Find active family head for this household
            # ------------------------------------------------

            head = Member.objects.filter(
                family=family,
                house_name__iexact=house_name.strip(),
                house_sequence=house_sequence,
                is_family_head=True,
                is_active=True,
            ).first()

            # ------------------------------------------------
            # If exact household head doesn't exist
            # ------------------------------------------------

            if not head:

                # --------------------------------------------
                # Check whether same house has a head with
                # another sequence number
                # --------------------------------------------

                head_with_different_seq = Member.objects.filter(
                    family=family,
                    house_name__iexact=house_name.strip(),
                    is_family_head=True,
                    is_active=True,
                ).first()

                if head_with_different_seq:

                    raise serializers.ValidationError({
                        "house_name":
                            f"Cannot add member. Active head exists "
                            f"but with house_sequence="
                            f"{head_with_different_seq.house_sequence}. "
                            f"Please use "
                            f"house_sequence="
                            f"{head_with_different_seq.house_sequence}."
                    })

                # --------------------------------------------
                # No active head
                # --------------------------------------------

                raise serializers.ValidationError({
                    "house_name":
                        "Cannot add member. No active head for this house."
                })

        # ====================================================
        # UPDATE
        # ====================================================

        else:

            instance = self.instance

            # ------------------------------------------------
            # Relationship (may or may not be in the payload)
            # ------------------------------------------------

            relationship = data.get(
                "relationship",
                instance.relationship
            )

            # ✅ FIX — 400 fix
            # Whether the caller actually sent a relationship
            # in this PATCH. Used below to decide if the
            # relationship rules should run.
            relationship_was_sent = "relationship" in data

            # ------------------------------------------------
            # Family cannot be changed here
            # ------------------------------------------------

            family = instance.family

            # ------------------------------------------------
            # Expired cannot be manually changed
            # ------------------------------------------------

            if "expired" in data:

                raise serializers.ValidationError({
                    "expired":
                        "Use mark-dead API to mark a member as deceased."
                })

            # ------------------------------------------------
            # Family head cannot be assigned here
            # ------------------------------------------------

            if data.get("is_family_head"):

                raise serializers.ValidationError({
                    "is_family_head":
                        "Use family head API to assign family head."
                })

            # ------------------------------------------------
            # Family image
            # ------------------------------------------------

            if (
                "family_image" in data
                and not instance.is_family_head
            ):

                raise serializers.ValidationError({
                    "family_image":
                        "Only family head can have family image."
                })

            # ------------------------------------------------
            # Ward cannot be changed
            # ------------------------------------------------

            if "ward" in data:

                raise serializers.ValidationError({
                    "ward":
                        "Ward cannot be modified here."
                })

            # ------------------------------------------------
            # House sequence cannot be changed
            # ------------------------------------------------

            if (
                "house_sequence" in data
                and data["house_sequence"]
                != instance.house_sequence
            ):

                raise serializers.ValidationError({
                    "house_sequence":
                        "House sequence cannot be changed after creation."
                })

            # ------------------------------------------------
            # Find active head
            # ------------------------------------------------

            head = Member.objects.filter(
                family=family,
                house_name=instance.house_name,
                house_sequence=instance.house_sequence,
                is_family_head=True,
                is_active=True,
            ).first()

            # ------------------------------------------------
            # Family head cannot have relationship
            # ------------------------------------------------

            if (
                instance.is_family_head
                and relationship
            ):

                raise serializers.ValidationError({
                    "relationship":
                        "Family head cannot have a relationship."
                })

            # =================================================
            # RELATIONSHIP VALIDATION
            # =================================================

            if relationship and (
                relationship_was_sent or head is not None
            ):

                rel_name = relationship.name

                # ------------------------------------------------
                # Father / Mother (one per family)
                # ------------------------------------------------

                if rel_name in [
                    "Father",
                    "Mother",
                    "Father-in-Law",
                    "Mother-in-Law",
                ]:

                    existing = Member.objects.filter(
                        family=family,
                        relationship__name=rel_name,
                        expired=False,
                    ).exclude(
                        pk=instance.pk
                    )

                    if existing.exists():

                        raise serializers.ValidationError({
                            "relationship":
                                f"{rel_name} already exists in this family."
                        })

                # ------------------------------------------------
                # Son / Daughter (must be younger than head)
                # ------------------------------------------------

                if rel_name in [
                    "Son",
                    "Daughter",
                    "Son-in-Law",
                    "Daughter-in-Law",
                    "Step Son",
                    "Step Daughter",
                    "Adopted Son",
                    "Adopted Daughter",
                ]:

                    if not head:

                        raise serializers.ValidationError({
                            "relationship": (
                                "This household has no active family head. "
                                "Promote a family head before assigning a "
                                "child relationship."
                            )
                        })
                    
                    # ✅ FIX: Removed the strict DOB check.
                    # The child can now be saved regardless of age difference.

                # ------------------------------------------------
                # Spouse-type relations — require a linked spouse
                # in the same family
                # ------------------------------------------------

                SPOUSE_REQUIRED = {
                    "Husband",
                    "Wife",
                    "Son-in-Law",
                    "Daughter-in-Law",
                    "Brother-in-Law",
                    "Sister-in-Law",
                }

                if rel_name in SPOUSE_REQUIRED:

                    if not instance.spouse:

                        raise serializers.ValidationError({
                            "relationship":
                                f"{rel_name} requires a spouse to be linked."
                        })

                    if instance.spouse.family != family:

                        raise serializers.ValidationError({
                            "relationship":
                                "Spouse must be in the same family."
                        })

        return data

    # ============================================================
    # CREATE MEMBER
    # ============================================================

    def create(self, validated_data):

        family = validated_data.get(
            "family"
        )

        house_name = validated_data.get(
            "house_name"
        )

        house_sequence = validated_data.get(
            "house_sequence",
            1
        )

        # --------------------------------------------------------
        # Find family head
        # --------------------------------------------------------

        head = Member.objects.filter(
            family=family,
            house_name__iexact=house_name.strip(),
            house_sequence=house_sequence,
            is_family_head=True,
            is_active=True,
        ).first()

        # --------------------------------------------------------
        # Safety check
        # --------------------------------------------------------

        if not head:

            raise serializers.ValidationError({
                "house_name":
                    "Cannot add member. No active head for this house."
            })

        # --------------------------------------------------------
        # Automatically inherit head information
        # --------------------------------------------------------

        validated_data["ward"] = head.ward

        validated_data["church"] = self.context[
            "church"
        ]

        validated_data["family_image"] = head.family_image

        validated_data["address"] = head.address

        # --------------------------------------------------------
        # Create member
        # --------------------------------------------------------

        try:

            return super().create(
                validated_data
            )

        # --------------------------------------------------------
        # Database data error
        # --------------------------------------------------------

        except DataError as e:

            raise serializers.ValidationError({
                "dob":
                    f"Please check the date of birth. Error: {str(e)}"
            })

        # --------------------------------------------------------
        # Integrity error
        # --------------------------------------------------------

        except IntegrityError as e:

            logger.error(
                "Member creation IntegrityError: %s",
                str(e),
                exc_info=True,
            )

            raise serializers.ValidationError({
                "non_field_errors":
                    f"This member could not be saved. Error: {str(e)}"
            })

        # --------------------------------------------------------
        # Django validation error
        # --------------------------------------------------------

        except DjangoValidationError as e:

            raise serializers.ValidationError({
                "non_field_errors":
                    str(e)
            })

    # ============================================================
    # UPDATE MEMBER
    # ============================================================

    def update(
        self,
        instance,
        validated_data
    ):

        try:

            return super().update(
                instance,
                validated_data
            )

        # --------------------------------------------------------
        # Database data error
        # --------------------------------------------------------

        except DataError as e:

            raise serializers.ValidationError({
                "dob":
                    f"Please check the date of birth. Error: {str(e)}"
            })

        # --------------------------------------------------------
        # Integrity error
        # --------------------------------------------------------

        except IntegrityError as e:

            logger.error(
                "Member update IntegrityError: %s",
                str(e),
                exc_info=True,
            )

            raise serializers.ValidationError({
                "non_field_errors":
                    f"This member could not be saved. Error: {str(e)}"
            })

        # --------------------------------------------------------
        # Django validation error
        # --------------------------------------------------------

        except DjangoValidationError as e:

            raise serializers.ValidationError({
                "non_field_errors":
                    str(e)
            })
        
class RelationshipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Relationship
        fields = "__all__"
        read_only_fields = ("church", "reserved")

    # ========================================================
    # NAME VALIDATION
    # ========================================================

    def validate_name(self, value):
        cleaned = value.strip().title()

        if any(char.isdigit() for char in cleaned):
            raise serializers.ValidationError(
                "Relationship name should not contain numbers."
            )

        request = self.context.get("request")
        church = (
            request.user.church
            if request
            else getattr(self.instance, "church", None)
        )

        # Case-insensitive uniqueness within the church
        qs = Relationship.objects.filter(
            church=church,
            name__iexact=cleaned,
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                f'A relationship named "{cleaned}" already exists in this church.'
            )

        return cleaned

    # ========================================================
    # LOCK RESERVED ROWS
    # ========================================================

    def update(self, instance, validated_data):
        if instance.reserved:
            raise serializers.ValidationError(
                "This is a system default relationship and cannot be edited."
            )
        return super().update(instance, validated_data)



class GradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        fields = "__all__"
        read_only_fields = ("church",)

    def validate_name(self, value):
        value = value.strip()
        church = self.context["church"]

        qs = Grade.objects.filter(church=church, name=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(f'Grade "{value}" already exists in this church.')
        return value

    def create(self, validated_data):
        validated_data["church"] = self.context["church"]
        return super().create(validated_data)



class SubscribeSerializer(serializers.Serializer):
    package_id = serializers.IntegerField()
    billing_cycle = serializers.ChoiceField(
        choices=("MONTHLY", "YEARLY")
    )

    def validate(self, data):
        church = self.context["church"]

        if hasattr(church, "churchsubscription"):
            raise serializers.ValidationError(
                "Subscription already exists. Use upgrade."
            )

        try:
            package = Package.objects.get(id=data["package_id"])
        except Package.DoesNotExist:
            raise serializers.ValidationError("Invalid package")

        data["package"] = package
        return data


from registry.models import TaxType, TaxRate

class TaxTypeSerializer(serializers.ModelSerializer):
    """Serializer for Tax Type"""
    country_name = serializers.SerializerMethodField()
    tax_rate_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = TaxType
        fields = [
            'id',
            'tax_type_code',
            'tax_type_name',
            'country',
            'country_name',
            'is_active',
            'description',
            'tax_rate_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_country_name(self, obj):
        if obj.country:
            return obj.country.name
        return None


class TaxRateSerializer(serializers.ModelSerializer):
    """Serializer for Tax Rate"""
    tax_type_name = serializers.CharField(source='tax_type.tax_type_name', read_only=True)
    tax_type_code = serializers.CharField(source='tax_type.tax_type_code', read_only=True)
    is_effective = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = TaxRate
        fields = [
            'id',
            'tax_rate_code',
            'tax_rate_name',
            'tax_type',
            'tax_type_name',
            'tax_type_code',
            'rate_percentage',
            'effective_from',
            'effective_until',
            'is_active',
            'is_effective',
            'description',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_is_effective(self, obj):
        return obj.is_effective()

class TaxRateListSerializer(serializers.ModelSerializer):
    """Simplified Tax Rate Serializer for list view"""
    tax_type_display = serializers.CharField(source='tax_type.tax_type_name', read_only=True)
    
    class Meta:
        model = TaxRate
        fields = [
            'id',
            'tax_rate_code',
            'tax_rate_name',
            'tax_type_display',
            'rate_percentage',
            'effective_from',
            'effective_until',
            'is_active',
        ]


class TaxTypeListSerializer(serializers.ModelSerializer):
    """Simplified Tax Type Serializer for list view"""
    tax_rate_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = TaxType
        fields = [
            'id',
            'tax_type_code',
            'tax_type_name',
            'country',
            'is_active',
            'tax_rate_count',
            'created_at',
        ]



class UpgradeSerializer(serializers.Serializer):
    package_id = serializers.IntegerField()
    billing_cycle = serializers.ChoiceField(
        choices=['MONTHLY', 'YEARLY'], 
        required=True
    )
    capacity = serializers.IntegerField(required=False, allow_null=True)

    def validate(self, data):
        church = self.context.get("church")
        
        if not church:
            raise serializers.ValidationError("Church context is required")

        subscription = getattr(church, "churchsubscription", None)
        if not subscription or not subscription.is_active:
            raise serializers.ValidationError("No active subscription")

        try:
            new_package = Package.objects.get(id=data["package_id"], is_active=True)
        except Package.DoesNotExist:
            raise serializers.ValidationError("Invalid package or package is inactive")

        # Validate capacity
        capacity = data.get('capacity')
        if capacity:
            if new_package.member_limit and capacity > new_package.member_limit:
                raise serializers.ValidationError({
                    'capacity': f"Capacity exceeds package limit of {new_package.member_limit}"
                })

        # Check if upgrading to a higher package (based on member_limit)
        current_package = subscription.package
        if new_package.member_limit and current_package.member_limit:
            if new_package.member_limit <= current_package.member_limit:
                raise serializers.ValidationError(
                    "Upgrade must be to a package with higher member limit"
                )
        
        # Check if trying to upgrade to the same package
        if new_package.id == current_package.id:
            raise serializers.ValidationError(
                "Cannot upgrade to the same package"
            )

        # Check for pending bills
        from registry.models import Bill
        if Bill.objects.filter(
            subscription=subscription,
            status='UNPAID'
        ).exists():
            raise serializers.ValidationError(
                "Please clear pending bill before requesting upgrade"
            )

        data["subscription"] = subscription
        data["new_package"] = new_package
        data["current_package"] = current_package
        
        return data

    def create(self, validated_data):
        """
        Create upgrade request
        """
        from registry.models import UpgradeRequest
        
        subscription = validated_data["subscription"]
        new_package = validated_data["new_package"]
        
        upgrade_request = UpgradeRequest.objects.create(
            church=subscription.church,
            current_package=subscription.package,
            requested_package=new_package,
            status='PENDING',
            reason=validated_data.get('reason', ''),
        )
        
        return upgrade_request

#for knowing member count
class ChurchDashboardSerializer(serializers.Serializer):
    church = serializers.DictField()
    subscription = serializers.DictField(allow_null=True)
    members = serializers.DictField()
    upgrade_required = serializers.BooleanField()


class WardMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ward
        fields = ["id", "ward_name", "ward_number", "place"]


class FamilyMiniSerializer(serializers.ModelSerializer):
    ward = serializers.SerializerMethodField()

    class Meta:
        model = Family
        fields = ["id", "family_name", "ward"]

    def get_ward(self, obj):
        head = obj.get_active_head()

        if head and head.ward:
            return {
                "id": head.ward.id,
                "ward_name": head.ward.ward_name,
                "ward_number": head.ward.ward_number,
                "place": head.ward.place,
            }
        return None




class ChurchMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Church
        fields = ["id", "name", "city", "diocese_name"]


class MemberProfileSerializer(serializers.ModelSerializer):
    family = FamilyMiniSerializer()
    church = ChurchMiniSerializer()

    class Meta:
        model = Member
        fields = [
            "id",
            "name",
            "baptismal_name",
            "gender",
            "marital_status",
            "mobile_no",
            "blood_group",
            "dob",
            "age",
            "family",
            "church",
        ]

class BillListSerializer(serializers.ModelSerializer):
    package_name = serializers.CharField(
        source="subscription.package.name",
        read_only=True
    )

    class Meta:
        model = Bill
        fields = [
            "id",
            "bill_number",        # ← added
            "bill_type",
            "package_name",
            "billing_cycle",
            "duration_months",
            "amount",
            "status",
            "created_at",
            "paid_at",            # ← added
            "breakdown",
            "payment_receipt",
        ]


class BillDetailSerializer(serializers.ModelSerializer):
    package_name = serializers.CharField(
        source="subscription.package.name",
        read_only=True
    )

    church_name = serializers.CharField(
        source="church.name",
        read_only=True
    )

    class Meta:
        model = Bill
        fields = [
            "id",
            "bill_number",        # ← added for consistency
            "church_name",
            "package_name",
            "bill_type",
            "billing_cycle",
            "duration_months",
            "amount",
            "status",
            "created_at",
            "paid_at",
            "breakdown",
            "payment_receipt",
        ]

#expire
class SubscriptionExpirySerializer(serializers.Serializer):
    package = serializers.CharField()
    billing_cycle = serializers.CharField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    days_remaining = serializers.IntegerField()
    status = serializers.CharField()

#upgrade request
# registry/serializers.py

class UpgradeRequestSerializer(serializers.ModelSerializer):
    # ---------------------------------------------------------
    # Write field (PK input for create)
    # ---------------------------------------------------------
    requested_package = serializers.PrimaryKeyRelatedField(
        queryset=Package.objects.filter(is_active=True)
    )

    # ---------------------------------------------------------
    # Read-only display fields — MUST be declared explicitly
    # ---------------------------------------------------------
    church_name = serializers.CharField(source="church.name", read_only=True)
    current_package = serializers.CharField(
        source="current_package.name", read_only=True,
    )
    current_package_name = serializers.CharField(
        source="current_package.name", read_only=True,
    )
    requested_package_name = serializers.CharField(
        source="requested_package.name", read_only=True,
    )

    # Admin table expects "billing_cycle" and "amount".
    # Map them to the enquiry-time quote we stored on the model.
    billing_cycle = serializers.CharField(
        source="requested_billing_cycle", read_only=True,
    )
    amount = serializers.DecimalField(
        source="quoted_amount",
        max_digits=12, decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = UpgradeRequest
        fields = [
            "id",
            "church",
            "church_name",
            "current_package",
            "current_package_name",
            "requested_package",
            "requested_package_name",
            "requested_capacity",
            "requested_billing_cycle",
            "billing_cycle",
            "quoted_amount",
            "amount",
            "contact_person",
            "mobile",
            "email",
            "preferred_contact",
            "preferred_date",
            "reason",
            "status",
            "admin_note",
            "reviewed_by",
            "reviewed_at",
            
            "created_at",
           
        ]
        read_only_fields = [
            "id",
            "church",
            "status",
            "reviewed_by",
            "reviewed_at",
          
            "created_at",
           
        ]

    def validate(self, attrs):
        package = attrs.get("requested_package")
        capacity = attrs.get("requested_capacity")
        church = self.context.get('church') or attrs.get('church')
        
        # Get current subscription
        if church:
            subscription = getattr(church, "churchsubscription", None)
            if subscription:
                attrs['current_package'] = subscription.package
        
        # Validate package is active
        if not package.is_active:
            raise serializers.ValidationError(
                {"requested_package": "Requested package is not active"}
            )
        
        # Validate capacity against member limit
        if package.member_limit:
            if capacity and capacity > package.member_limit:
                raise serializers.ValidationError(
                    {"requested_capacity": f"Capacity cannot exceed package limit of {package.member_limit}"}
                )
        
        # Check if upgrading to the same package
        current_package = attrs.get('current_package')
        if current_package and package.id == current_package.id:
            raise serializers.ValidationError(
                {"requested_package": "Cannot upgrade to the same package"}
            )
        
        # Check if it's a higher package (based on member_limit)
        if current_package and package.member_limit and current_package.member_limit:
            if package.member_limit <= current_package.member_limit:
                raise serializers.ValidationError(
                    {"requested_package": "Must upgrade to a package with higher member limit"}
                )
        
        return attrs
#Baptism

class BaptismSerializer(serializers.ModelSerializer):
 
    # =========================================================
    # STRING REPRESENTATIONS
    # =========================================================
 
    house_name = serializers.SerializerMethodField()
    
    family_name = serializers.CharField(
        source="family.family_name",
        read_only=True
    )
 
    main_member_name = serializers.CharField(
        source="main_member",
        read_only=True,
        allow_null=True
    )
 
    relation_with_main_member_name = serializers.CharField(
        source="relation_with_main_member",
        read_only=True,
        allow_null=True
    )
 
    ward_name = serializers.SerializerMethodField()
 
    parish_of_baptism = serializers.CharField(
        read_only=False,
        required=False,
        allow_blank=True
    )
 
    # =========================================================
    # META
    # =========================================================
 
    class Meta:
        model = Baptism
        fields = "__all__"
        read_only_fields = ("register_number", "church")
 
    # =========================================================
    # HOUSE NAME
    # =========================================================
 
    def get_house_name(self, obj):
        """Get house name from associated member"""
        if obj.member:
            return obj.member.house_name
        return None
 
    # =========================================================
    # WARD NAME (NEW)
    # =========================================================
 
    def get_ward_name(self, obj):
        """
        Get ward name from member's ward relationship.
        Works for both PARISH and OTHER category baptisms.
        """
        # Try member's ward first (primary source)
        if obj.member and obj.member.ward:
            return obj.member.ward.ward_name
 
        # Fallback: try main_member's ward (for PARISH baptism)
        if obj.main_member and obj.main_member.ward:
            return obj.main_member.ward.ward_name
 
        return None
 
    # =========================================================
    # VALIDATION
    # =========================================================
 
    def validate(self, data):
        """
        Validate baptism data based on category.
        PARISH: requires family, main_member, relation_with_main_member
        OTHER: must NOT have family, main_member, relation_with_main_member
        """
 
        instance = self.instance
        request = self.context.get("request")
 
        church = request.user.church if request else None
 
        # =====================================================
        # Get values from request or existing instance
        # =====================================================
 
        category = data.get(
            "baptism_category",
            instance.baptism_category if instance else None
        )
 
        family = data.get(
            "family",
            instance.family if instance else None
        )
 
        main_member = data.get(
            "main_member",
            instance.main_member if instance else None
        )
 
        relation = data.get(
            "relation_with_main_member",
            instance.relation_with_main_member if instance else None
        )
 
        priest_name = data.get(
            "priest_name",
            instance.priest_name if instance else None
        )
 
        panchayath = data.get(
            "panchayath",
            instance.panchayath if instance else None
        )
 
        address = data.get(
            "address",
            instance.address if instance else None
        )
 
        # =====================================================
        # Required fields (all categories)
        # =====================================================
 
        if not priest_name:
            raise serializers.ValidationError({
                "priest_name": "Priest name is required."
            })
 
        if not panchayath:
            raise serializers.ValidationError({
                "panchayath": "Panchayath name is required."
            })
 
        # =====================================================
        # PARISH BAPTISM VALIDATION
        # =====================================================
 
        if category == "PARISH":
 
            if not family:
                raise serializers.ValidationError({
                    "family": "Family is required for parish baptism."
                })
 
            if not main_member:
                raise serializers.ValidationError({
                    "main_member": "Main member is required for parish baptism."
                })
 
            if not relation:
                raise serializers.ValidationError({
                    "relation_with_main_member": "Relationship is required for parish baptism."
                })
 
            # Main member must be family head
            if main_member and not main_member.is_family_head:
                raise serializers.ValidationError({
                    "main_member": "Main member must be a family head."
                })
 
            # Family must belong to this church
            if church and family and family.church != church:
                raise serializers.ValidationError({
                    "family": "Selected family does not belong to this church."
                })
 
        # =====================================================
        # OTHER PARISH MEMBER VALIDATION
        # =====================================================
 
        if category == "OTHER":
 
            if family or main_member or relation:
                raise serializers.ValidationError(
                    "Family, main member, and relationship must be empty for outsider baptism."
                )
 
            # Address is required for OTHER category
            if not address:
                raise serializers.ValidationError({
                    "address": "Address is required for outsider baptism."
                })
 
        return data
 
    # =========================================================
    # CREATE
    # =========================================================
 
    def create(self, validated_data):
        """Create baptism with church from request user"""
        request = self.context.get("request")
 
        if request and request.user:
            validated_data["church"] = request.user.church
 
        return super().create(validated_data)
 
    # =========================================================
    # UPDATE
    # =========================================================
 
    def update(self, instance, validated_data):
        """Preserve church on update"""
        validated_data["church"] = instance.church
        return super().update(instance, validated_data)
    
# registry/serializers.py - Complete corrected FamilyHeadCreateSerializer

class FamilyHeadCreateSerializer(serializers.ModelSerializer):
    # Override foreign key fields to handle ID inputs properly
    family = serializers.PrimaryKeyRelatedField(
        queryset=Family.objects.all(),
        required=True,
        allow_null=False,
        error_messages={
            'required': 'Family is required.',
            'does_not_exist': 'Invalid family selected.',
            'incorrect_type': 'Family must be a valid ID.'
        }
    )
    
    ward = serializers.PrimaryKeyRelatedField(
        queryset=Ward.objects.all(),
        required=True,
        allow_null=False,
        error_messages={
            'required': 'Ward is required.',
            'does_not_exist': 'Invalid ward selected.',
            'incorrect_type': 'Ward must be a valid ID.'
        }
    )
    
    grade = serializers.PrimaryKeyRelatedField(
        queryset=Grade.objects.all(),
        required=False,
        allow_null=True,
        error_messages={
            'does_not_exist': 'Invalid grade selected.',
            'incorrect_type': 'Grade must be a valid ID.'
        }
    )
    
    # Override the image field to handle file uploads properly
    family_image = serializers.ImageField(
        required=False,
        allow_null=True,
        use_url=True,
        max_length=100
    )

    class Meta:
        model = Member
        fields = [
            "family",
            "house_name",
            "ward",
            "family_image",
            "name",
            "baptismal_name",
            "gender",
            "email",
            "marital_status",
            "spouse_name",
            "dob",
            "mobile_no",
            "phone_no",
            "blood_group",
            "father_name",
            "mother_name",
            "date_of_baptism",
            "parish_of_baptism",
            "educational_qualification",
            "sunday_school_qualification",
            "profession",
            "grade",
            "joining_date",
            "transferred_from",
            "address",
        ]

        extra_kwargs = {
            # REQUIRED FIELDS - String fields support allow_blank
            "house_name": {
                "required": True,
                "allow_blank": False,
                "max_length": 255
            },
            "name": {
                "required": True,
                "allow_blank": False,
                "max_length": 255
            },
            "gender": {
                "required": True,
                "allow_blank": False,
            },
            "marital_status": {
                "required": True,
                "allow_blank": False,
            },
            "email": {
                "required": True,
                "allow_blank": False,
                "max_length": 254
            },
            
            # OPTIONAL STRING FIELDS (support allow_blank)
            "baptismal_name": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "spouse_name": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "mobile_no": {
                "required": False,
                "allow_blank": True,
                "max_length": 20
            },
            "phone_no": {
                "required": False,
                "allow_blank": True,
                "max_length": 20
            },
            "blood_group": {
                "required": False,
                "allow_blank": True,
                "max_length": 10
            },
            "father_name": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "mother_name": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "parish_of_baptism": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "educational_qualification": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "sunday_school_qualification": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "profession": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "transferred_from": {
                "required": False,
                "allow_blank": True,
                "max_length": 255
            },
            "address": {
                "required": False,
                "allow_blank": True,
                "max_length": 500
            },
            
            # OPTIONAL DATE FIELDS (support allow_null, NOT allow_blank)
            "dob": {
                "required": False,
                "allow_null": True
            },
            "date_of_baptism": {
                "required": False,
                "allow_null": True
            },
            "joining_date": {
                "required": False,
                "allow_null": True
            },
        }

    def validate(self, data):
        church = self.context["church"]

        family = data.get("family")
        ward = data.get("ward")
        email = data.get("email")
        house_name = data.get("house_name")

        # -----------------------------------------
        # FAMILY REQUIRED
        # -----------------------------------------
        if not family:
            raise serializers.ValidationError({
                "family": "Family is required."
            })

        # -----------------------------------------
        # FAMILY MUST BELONG TO CHURCH
        # -----------------------------------------
        if family.church_id != church.id:
            raise serializers.ValidationError({
                "family": "Invalid family selected."
            })

        # -----------------------------------------
        # HOUSE NAME
        # -----------------------------------------
        if not house_name or not house_name.strip():
            raise serializers.ValidationError({
                "house_name": "House name is required."
            })

        # -----------------------------------------
        # WARD
        # -----------------------------------------
        if not ward:
            raise serializers.ValidationError({
                "ward": "Ward is required for family head."
            })

        if ward.church_id != church.id:
            raise serializers.ValidationError({
                "ward": "Invalid ward selected."
            })

        # -----------------------------------------
        # EMAIL
        # -----------------------------------------
        if not email or not email.strip():
            raise serializers.ValidationError({
                "email": "Email is required for family head login."
            })

        if Member.objects.filter(email=email).exists():
            raise serializers.ValidationError({
                "email": "A member with this email already exists."
            })

        # -----------------------------------------
        # GRADE VALIDATION (if provided)
        # -----------------------------------------
        grade = data.get("grade")
        if grade and grade.church_id != church.id:
            raise serializers.ValidationError({
                "grade": "Invalid grade selected."
            })

        # -----------------------------------------
        # ONLY ONE ACTIVE HEAD
        # -----------------------------------------
        existing_head = Member.objects.filter(
            family=family,
            house_name__iexact=house_name.strip(),
            is_family_head=True,
            is_active=True,
            expired=False,
        ).first()

        if existing_head:
            raise serializers.ValidationError({
                "house_name": (
                    f"This house already has an active head: "
                    f"{existing_head.name}."
                )
            })

        # -----------------------------------------
        # SUBSCRIPTION CAPACITY — heads only
        # -----------------------------------------
        from .services import can_add_member

        allowed, message, _info = can_add_member(church)
        if not allowed:
            raise serializers.ValidationError({"detail": message})

        return data

    def create(self, validated_data):
        church = self.context["church"]

        from django.db import transaction, IntegrityError

        last_error = None
        for attempt in range(5):
            try:
                with transaction.atomic():
                    register_no = generate_register_number(church, "HEAD")
                    folio_no = generate_folio_number(church)

                    validated_data["church"] = church
                    validated_data["is_family_head"] = True
                    validated_data["is_active"] = True
                    validated_data["expired"] = False
                    validated_data["register_number"] = register_no
                    validated_data["folio_number"] = folio_no

                    head = Member.objects.create(**validated_data)
                return head
            except IntegrityError as e:
                last_error = e
                validated_data.pop("register_number", None)
                validated_data.pop("folio_number", None)
                if attempt == 4:
                    raise last_error
                continue
    
# ============================================================
# FAMILY MEMBER SERIALIZER
# ============================================================

class FamilyMemberSerializer(serializers.ModelSerializer):

    relationship = serializers.SerializerMethodField()
    grade_name = serializers.SerializerMethodField()
    family_name = serializers.SerializerMethodField()
    house_name = serializers.SerializerMethodField()
    family_image = serializers.SerializerMethodField()
    spouse_name = serializers.SerializerMethodField()

    class Meta:

        model = Member

        fields = [
            "id",
            "name",
            "gender",
            "dob",
            "mobile_no",
            "phone_no",
            "address",
            "profession",
            "marital_status",
            "spouse_name",
            "blood_group",
            "is_family_head",
            "relationship",
            "grade_name",
            "family_name",
            "family_image",
            "house_name",
            "register_number",
            "folio_number",
        ]

    # ========================================================
    # RELATIONSHIP
    # ========================================================

    def get_relationship(self, obj):

        # Family head has no relationship
        if obj.is_family_head:
            return None

        if obj.relationship:
            return obj.relationship.name

        return None

    # ========================================================
    # GRADE
    # ========================================================

    def get_grade_name(self, obj):

        if obj.grade:
            return obj.grade.name

        return None

    # ========================================================
    # FAMILY
    # ========================================================

    def get_family_name(self, obj):

        if obj.family:
            return obj.family.family_name

        return None

    # ========================================================
    # HOUSE
    # ========================================================

    def get_house_name(self, obj):

        return obj.house_name

    # ========================================================
    # SPOUSE
    # ========================================================

    def get_spouse_name(self, obj):

        # Prefer actual member relationship
        if obj.spouse:
            return obj.spouse.name

        # Fallback to manually stored spouse name
        if obj.spouse_name:
            return obj.spouse_name

        return None

    # ========================================================
    # FAMILY IMAGE
    # ========================================================

    def get_family_image(self, obj):

        request = self.context.get(
            "request"
        )

        if not request:
            return None

        # ----------------------------------------------------
        # If this member is the family head
        # ----------------------------------------------------

        if (
            obj.is_family_head
            and obj.family_image
        ):

            return request.build_absolute_uri(
                obj.family_image.url
            )

        # ----------------------------------------------------
        # Find active head of SAME HOUSEHOLD
        # ----------------------------------------------------

        head = Member.objects.filter(
            family=obj.family,
            house_name__iexact=obj.house_name.strip(),
            house_sequence=obj.house_sequence,
            is_family_head=True,
            is_active=True,
        ).first()

        # ----------------------------------------------------
        # Return head image
        # ----------------------------------------------------

        if head and head.family_image:

            return request.build_absolute_uri(
                head.family_image.url
            )

        return None

#mobile Directory apis
class WardWithFamilyCountSerializer(serializers.ModelSerializer):
    family_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Ward
        fields = ["id", "ward_name","place", "family_count","ward_number"]


class MobileFamilyListSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(read_only=True)
    family_name = serializers.SerializerMethodField()
    family_image = serializers.SerializerMethodField()
    family_id = serializers.IntegerField(source="family.id", read_only=True)

    class Meta:
        model = Member  # IMPORTANT
        fields = [
            "id",
            "family_name",
            "family_id",
            "house_name",
            "family_image",
            "name",  # head name
            "member_count",
        ]

    def get_family_name(self, obj):
        return obj.family.family_name

    def get_family_image(self, obj):
        request = self.context.get("request")
        if obj.family_image and request:
            return request.build_absolute_uri(obj.family_image.url)
        return None

    
class MobileFamilyMemberSerializer(serializers.ModelSerializer):
    relationship_name = serializers.SerializerMethodField()

    class Meta:
        model = Member
        fields = [
            "id",
            "name",
            "gender",
            "dob",
            "age",
            "mobile_no",
            "is_family_head",
            "relationship_name",
        ]

    def get_relationship_name(self, obj):
        if obj.is_family_head:
            return "HEAD"
        return obj.relationship.name if obj.relationship else None

class MobileFamilyDetailSerializer(serializers.Serializer):
    family_name = serializers.CharField()
    house_name = serializers.CharField()
    family_image = serializers.CharField()
    members = serializers.ListField()


    def get_members(self, obj):
        members = obj.members.filter(
            is_active=True,
            expired=False
        ).order_by("-is_family_head", "name")

        return MobileFamilyMemberSerializer(
            members,
            many=True
        ).data

class MobileFamilyBaptismSerializer(serializers.ModelSerializer):
    gender = serializers.CharField(source="member.gender", read_only=True)

    class Meta:
        model = Baptism
        fields = [
            "id",
            "name",
            "baptismal_name",
            "gender",
            "date_of_baptism",
            "register_number",
        ]

from rest_framework import serializers
from django.db import transaction
from django.utils import timezone
from datetime import date
from django.db.models import Q

from .models import Marriage, DheshaKuri, Member, Family, Relationship


# ============================================================
# MARRIAGE MEMBER SERIALIZER
# ============================================================
class MarriageMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        fields = [
            "id", 
            "name", 
            "dob", 
            "house_name", 
            "marital_status",
            "is_active", 
            "gender", 
            "address", 
            "father_name", 
            "mother_name", 
            "profession"
        ]


# ============================================================
# MAIN MARRIAGE SERIALIZER
# ============================================================
class MarriageSerializer(serializers.ModelSerializer):
    
    # Read-only fields for member details display
    groom = MarriageMemberSerializer(
        source="groom_member",
        read_only=True
    )
    
    bride = MarriageMemberSerializer(
        source="bride_member",
        read_only=True
    )
    
    # Write-only fields for form logic
    groom_family = serializers.PrimaryKeyRelatedField(
        queryset=Family.objects.none(),
        required=False,
        allow_null=True,
        write_only=True
    )
    
    bride_family = serializers.PrimaryKeyRelatedField(
        queryset=Family.objects.none(),
        required=False,
        allow_null=True,
        write_only=True
    )
    
    # Confession dates (only for TRANSFER_BRIDE)
    groom_confession_date = serializers.DateField(
        required=False,
        allow_null=True,
        write_only=True
    )
    
    bride_confession_date = serializers.DateField(
        required=False,
        allow_null=True,
        write_only=True
    )
    
    # Flags for form logic
    bride_is_internal = serializers.BooleanField(
        required=False,
        write_only=True,
        default=True
    )
    
    groom_is_internal = serializers.BooleanField(
        required=False,
        write_only=True,
        default=True
    )

    # Write-only inputs for the frontend form logic
    relation_of_bride_with_main_member = serializers.PrimaryKeyRelatedField(
        queryset=Relationship.objects.none(),
        required=False,
        allow_null=True,
        write_only=True
    )

    relation_of_groom_with_main_member = serializers.PrimaryKeyRelatedField(
        queryset=Relationship.objects.none(),
        required=False,
        allow_null=True,
        write_only=True
    )

    class Meta:
        model = Marriage
        fields = "__all__"
        read_only_fields = ("church", "register_number", "created_at")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        church = self.context.get("church")

        if "relation_of_bride_with_main_member" in self.fields:
            self.fields["relation_of_bride_with_main_member"].queryset = Relationship.objects.all()
        if "relation_of_groom_with_main_member" in self.fields:
            self.fields["relation_of_groom_with_main_member"].queryset = Relationship.objects.all()

        if church:
            if "groom_family" in self.fields:
                self.fields["groom_family"].queryset = Family.objects.filter(church=church)
            
            if "bride_family" in self.fields:
                self.fields["bride_family"].queryset = Family.objects.filter(church=church)
            
            # Filter available grooms
            if "groom_member" in self.fields:
                self.fields["groom_member"].queryset = Member.objects.filter(
                    church=church,
                    is_active=True,
                    expired=False  # ✅ FIXED: Was is_dead=False
                ).exclude(
                    gender="FEMALE"
                ).exclude(
                    Q(marital_status="MARRIED") | 
                    Q(marital_status="Married")
                )
            
            # Filter available brides
            if "bride_member" in self.fields:
                self.fields["bride_member"].queryset = Member.objects.filter(
                    church=church,
                    is_active=True,
                    expired=False,  # ✅ FIXED: Was is_dead=False
                    gender="FEMALE"
                ).exclude(
                    Q(marital_status="MARRIED") | 
                    Q(marital_status="Married")
                )

    def validate(self, data):
        church = self.context["church"]
        marriage_type = data.get("marriage_type")
        
        bride_is_internal = data.get("bride_is_internal", True)
        groom_is_internal = data.get("groom_is_internal", True)
        groom_family = data.get("groom_family")
        bride_family = data.get("bride_family")
        groom_member = data.get("groom_member")
        bride_member = data.get("bride_member")
        groom_confession = data.get("groom_confession_date")
        bride_confession = data.get("bride_confession_date")
        transfer_to = data.get("transfer_to")

        if groom_member and groom_member.church != church:
            raise serializers.ValidationError({
                "groom_member": "Groom does not belong to this church."
            })

        if bride_member and bride_member.church != church:
            raise serializers.ValidationError({
                "bride_member": "Bride does not belong to this church."
            })

        if not marriage_type:
            raise serializers.ValidationError({
                "marriage_type": "Marriage type is required."
            })

        # Spouse validation
        if groom_member and bride_member and groom_member == bride_member:
            raise serializers.ValidationError({
                "members": "Groom and bride cannot be the same member."
            })

        if groom_member and groom_member.spouse:
            raise serializers.ValidationError({
                "groom_member": "Groom already has a spouse linked."
            })

        if bride_member and bride_member.spouse:
            raise serializers.ValidationError({
                "bride_member": "Bride already has a spouse linked."
            })

        # --------------------------------------------
        # ADD_BRIDE VALIDATION
        # --------------------------------------------
        if marriage_type == "ADD_BRIDE":
            if not groom_member:
                raise serializers.ValidationError({
                    "groom_member": "Groom must be an existing member for ADD_BRIDE."
                })

            if groom_member.is_family_head:
                raise serializers.ValidationError({
                    "groom_member": (
                        "A family head cannot be married through this flow. "
                        "The groom must be a regular dependent member."
                    )
                })

            if not groom_family:
                raise serializers.ValidationError({
                    "groom_family": "Groom's family is required for ADD_BRIDE."
                })
            
            if groom_member.family != groom_family:
                raise serializers.ValidationError({
                    "groom_family": "Groom does not belong to selected family."
                })
            
            if bride_is_internal:
                if not bride_member:
                    raise serializers.ValidationError({
                        "bride_member": "Bride member required for internal bride."
                    })
                if not bride_family:
                    raise serializers.ValidationError({
                        "bride_family": "Bride's family required."
                    })
                if bride_member.family != bride_family:
                    raise serializers.ValidationError({
                        "bride_family": "Bride does not belong to selected family."
                    })
                if bride_member.gender != "FEMALE":
                    raise serializers.ValidationError({
                        "bride_member": "Selected member must be female."
                    })
            else:
                if not data.get("bride_name"):
                    raise serializers.ValidationError({
                        "bride_name": "Bride name required for external bride."
                    })
            
            if groom_confession or bride_confession:
                raise serializers.ValidationError({
                    "confession_dates": "Confession dates not required for ADD_BRIDE."
                })
            
            if transfer_to:
                raise serializers.ValidationError({
                    "transfer_to": "Transfer destination not required for ADD_BRIDE."
                })

        # --------------------------------------------
        # TRANSFER_BRIDE VALIDATION
        # --------------------------------------------
        elif marriage_type == "TRANSFER_BRIDE":
            if not bride_member:
                raise serializers.ValidationError({
                    "bride_member": "Bride must be an existing member for TRANSFER_BRIDE."
                })
            
            if not bride_family:
                raise serializers.ValidationError({
                    "bride_family": "Bride's family is required."
                })
            
            if bride_member.family != bride_family:
                raise serializers.ValidationError({
                    "bride_family": "Bride does not belong to selected family."
                })
            
            if bride_member.gender != "FEMALE":
                raise serializers.ValidationError({
                    "bride_member": "Selected member must be female."
                })
            
            if not transfer_to:
                raise serializers.ValidationError({
                    "transfer_to": "Transfer destination is required."
                })
            
            if groom_is_internal:
                if not groom_member:
                    raise serializers.ValidationError({
                        "groom_member": "Groom member required for internal groom."
                    })
                if not groom_family:
                    raise serializers.ValidationError({
                        "groom_family": "Groom's family required."
                    })
                if groom_member.family != groom_family:
                    raise serializers.ValidationError({
                        "groom_family": "Groom does not belong to selected family."
                    })
                if groom_member.gender == "FEMALE":
                    raise serializers.ValidationError({
                        "groom_member": "Selected member must be male."
                    })
            else:
                if not data.get("groom_name"):
                    raise serializers.ValidationError({
                        "groom_name": "Groom name required for external groom."
                    })
            
            if not groom_confession or not bride_confession:
                raise serializers.ValidationError({
                    "confession_dates": "Both confession dates are required."
                })
        
        return data

    def create(self, validated_data):
        marriage_type = validated_data.get("marriage_type")
        church = validated_data.get("church")
        
        groom_family = validated_data.pop("groom_family", None)
        bride_family = validated_data.pop("bride_family", None)
        groom_confession_date = validated_data.pop("groom_confession_date", None)
        bride_confession_date = validated_data.pop("bride_confession_date", None)
        bride_is_internal = validated_data.pop("bride_is_internal", True)
        groom_is_internal = validated_data.pop("groom_is_internal", True)

        # Pop out write-only inputs
        relation_of_bride = validated_data.pop("relation_of_bride_with_main_member", None)
        relation_of_groom = validated_data.pop("relation_of_groom_with_main_member", None)
        
        groom_member = validated_data.get("groom_member")
        bride_member = validated_data.get("bride_member")
        
        groom_dob = validated_data.get("groom_dob")
        groom_house_name = validated_data.get("groom_house_name", "")
        groom_family_name = validated_data.get("groom_family_name", "")
        groom_place = validated_data.get("groom_address", "")

        with transaction.atomic():
            # Lock groom
            if groom_member:
                groom_member = Member.objects.select_for_update().get(id=groom_member.id)
                if groom_member.spouse:
                    raise serializers.ValidationError({
                        "groom_member": "Groom already married."
                    })

            # Lock bride
            if bride_member:
                bride_member = Member.objects.select_for_update().get(id=bride_member.id)
                if bride_member.spouse:
                    raise serializers.ValidationError({
                        "bride_member": "Bride already married."
                    })

            # Auto-fill groom details if internal
            if groom_member:
                validated_data["groom_name"] = groom_member.name
                validated_data["groom_dob"] = groom_member.dob
                validated_data["groom_house_name"] = groom_member.house_name
                validated_data["groom_family_name"] = groom_member.family.family_name if groom_member.family else ""
                validated_data["groom_address"] = groom_member.address
                validated_data["groom_father"] = groom_member.father_name or ""
                validated_data["groom_mother"] = groom_member.mother_name or ""
                validated_data["nationality_of_groom"] = getattr(groom_member, "nationality", "") or ""

            # Auto-fill bride details if internal
            if bride_member:
                validated_data["bride_name"] = bride_member.name
                validated_data["bride_dob"] = bride_member.dob
                validated_data["bride_house_name"] = bride_member.house_name
                validated_data["bride_family_name"] = bride_member.family.family_name if bride_member.family else ""
                validated_data["bride_address"] = bride_member.address
                validated_data["bride_father"] = bride_member.father_name or ""
                validated_data["bride_mother"] = bride_member.mother_name or ""
                validated_data["nationality_of_bride"] = getattr(bride_member, "nationality", "") or ""

            # Create marriage
            marriage = Marriage.objects.create(**validated_data)

            # =================================================
            # ADD_BRIDE LOGIC
            # =================================================
            if marriage_type == "ADD_BRIDE":
                family = groom_member.family
                house_name = groom_member.house_name
                house_sequence = groom_member.house_sequence
                relation_bride = relation_of_bride

                if bride_member and bride_is_internal:
                    original_email = bride_member.email

                    bride_member.is_active = False
                    bride_member.inactive_reason = "MARRIED_MOVED_TO_HUSBAND_FAMILY"
                    bride_member.inactive_date = timezone.now().date()
                    bride_member.email = None
                    bride_member.save(update_fields=[
                        "is_active", "inactive_reason", "inactive_date", "email"
                    ])

                    new_bride = Member.objects.create(
                        church=church,
                        family=family,
                        house_name=house_name,
                        house_sequence=house_sequence,
                        name=bride_member.name,
                        gender=bride_member.gender,
                        dob=bride_member.dob,
                        email=original_email,
                        mobile_no=bride_member.mobile_no,
                        phone_no=bride_member.phone_no,
                        blood_group=bride_member.blood_group,
                        profession=bride_member.profession,
                        address=validated_data.get("bride_address") or groom_member.address,
                        grade=bride_member.grade,
                        educational_qualification=bride_member.educational_qualification,
                        relationship=relation_bride,
                        father_name=bride_member.father_name,
                        mother_name=bride_member.mother_name,
                        marital_status="MARRIED",
                        is_active=True,
                    )
                else:
                    bride_name = validated_data.get("bride_name")
                    if not bride_name:
                        raise serializers.ValidationError({
                            "bride_name": "Bride name is required for external bride."
                        })

                    new_bride = Member.objects.create(
                        church=church,
                        family=family,
                        house_name=house_name,
                        house_sequence=house_sequence,
                        name=bride_name,
                        gender="FEMALE",
                        dob=validated_data.get("bride_dob"),
                        father_name=validated_data.get("bride_father"),
                        mother_name=validated_data.get("bride_mother"),
                        relationship=relation_bride,
                        marital_status="MARRIED",
                        address=validated_data.get("bride_address") or groom_member.address,
                        is_active=True,
                    )

                # Link spouses
                groom_member.spouse = new_bride
                new_bride.spouse = groom_member
                groom_member.marital_status = "MARRIED"
                new_bride.marital_status = "MARRIED"
                groom_member.spouse_name = new_bride.name
                new_bride.spouse_name = groom_member.name

                groom_member.save(update_fields=["spouse", "marital_status", "spouse_name"])
                new_bride.save(update_fields=["spouse", "marital_status", "spouse_name"])

                marriage.bride_member = new_bride
                marriage.save(update_fields=["bride_member"])

            # =================================================
            # TRANSFER_BRIDE LOGIC
            # =================================================
            elif marriage_type == "TRANSFER_BRIDE":
                bride_member.marital_status = "MARRIED"
                bride_member.is_active = False
                bride_member.inactive_reason = "TRANSFERRED_AFTER_MARRIAGE"
                bride_member.inactive_date = timezone.now().date()
                bride_member.save(update_fields=[
                    "marital_status", "is_active", "inactive_reason", "inactive_date"
                ])

                if groom_member and groom_is_internal:
                    groom_member.marital_status = "MARRIED"
                    groom_member.save(update_fields=["marital_status"])

                groom_age = None
                if not groom_member and groom_dob:
                    today = date.today()
                    groom_age = today.year - groom_dob.year - (
                        (today.month, today.day) < (groom_dob.month, groom_dob.day)
                    )

                DheshaKuri.objects.create(
                    church=church,
                    marriage=marriage,
                    groom_confession_date=groom_confession_date,
                    bride_confession_date=bride_confession_date,
                    groom_name=groom_member.name if groom_member else validated_data.get("groom_name"),
                    groom_dob=groom_member.dob if groom_member else groom_dob,
                    groom_age=groom_member.age if groom_member else groom_age,
                    groom_house_name=groom_member.house_name if groom_member else groom_house_name,
                    groom_family_name=groom_member.family.family_name if groom_member else groom_family_name,
                    groom_place=groom_member.address if groom_member else groom_place,
                    groom_father=validated_data.get("groom_father"),
                    groom_mother=validated_data.get("groom_mother"),
                    bride_name=bride_member.name,
                    bride_dob=bride_member.dob,
                    bride_age=bride_member.age,
                    bride_house_name=bride_member.house_name,
                    bride_family_name=bride_member.family.family_name,
                    bride_father=validated_data.get("bride_father"),
                    bride_mother=validated_data.get("bride_mother"),
                    bride_place=bride_member.address,
                    transfer_to=validated_data.get("transfer_to"),
                )

            return marriage

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data.pop("bride_member", None)
        data.pop("groom_member", None)
        return data


# ============================================================
# MARRIAGE CERTIFICATE SERIALIZER
# ============================================================
class MarriageCertificateSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source="church.name")
    family_name = serializers.CharField(source="bride_family_name")
    
    groom_full_name = serializers.SerializerMethodField()
    bride_full_name = serializers.SerializerMethodField()
    groom_dob = serializers.SerializerMethodField()
    bride_dob = serializers.SerializerMethodField()
    groom_age = serializers.SerializerMethodField()
    bride_age = serializers.SerializerMethodField()
    groom_occupation = serializers.SerializerMethodField()
    bride_occupation = serializers.SerializerMethodField()
    groom_address = serializers.SerializerMethodField()
    bride_address = serializers.SerializerMethodField()

    class Meta:
        model = Marriage
        fields = [
            "id",
            "register_number",
            "date",
            "church_name",
            "family_name",
            "groom_full_name",
            "groom_dob",
            "groom_age",
            "groom_occupation",
            "groom_address",
            "bride_full_name",
            "bride_dob",
            "bride_age",
            "bride_occupation",
            "bride_address",
            "groom_father",
            "groom_mother",
            "bride_father",
            "bride_mother",
            "nationality_of_groom",
            "nationality_of_bride",
            "witness_bride_side",
            "witness_groom_side",
            "minister_of_marriage",
            "other_priests",
            "remarks",
        ]

    def get_groom_full_name(self, obj):
        return obj.groom_member.name if obj.groom_member else obj.groom_name

    def get_bride_full_name(self, obj):
        return obj.bride_member.name if obj.bride_member else obj.bride_name

    def get_groom_dob(self, obj):
        if obj.groom_member:
            return obj.groom_member.dob
        return obj.groom_dob

    def get_bride_dob(self, obj):
        if obj.bride_member:
            return obj.bride_member.dob
        return obj.bride_dob

    def get_groom_age(self, obj):
        if obj.groom_member:
            return obj.groom_member.age
        if obj.groom_dob:
            today = date.today()
            return today.year - obj.groom_dob.year - (
                (today.month, today.day) < (obj.groom_dob.month, obj.groom_dob.day)
            )
        return None
    
    def get_bride_age(self, obj):
        if obj.bride_member:
            return obj.bride_member.age
        if obj.bride_dob:
            today = date.today()
            return today.year - obj.bride_dob.year - (
                (today.month, today.day) < (obj.bride_dob.month, obj.bride_dob.day)
            )
        return None

    def get_groom_occupation(self, obj):
        return obj.groom_member.profession if obj.groom_member else None

    def get_bride_occupation(self, obj):
        return obj.bride_member.profession if obj.bride_member else None

    def get_groom_address(self, obj):
        if obj.groom_member:
            return obj.groom_member.address
        return obj.groom_address

    def get_bride_address(self, obj):
        if obj.bride_member:
            return obj.bride_member.address
        return obj.bride_address


# ============================================================
# DHESHA KURI SERIALIZER
# ============================================================
class DheshaKuriSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source="church.name")

    class Meta:
        model = DheshaKuri
        fields = [
            "id",
            "church_name",
            "created_at",
            "transfer_to",
            "groom_name",
            "groom_dob",
            "groom_age",
            "groom_house_name",
            "groom_family_name",
            "groom_father",
            "groom_mother",
            "groom_place",
            "groom_confession_date",
            "bride_name",
            "bride_dob",
            "bride_age",
            "bride_house_name",
            "bride_family_name",
            "bride_father",
            "bride_mother",
            "bride_place",
            "bride_confession_date",
        ]

# ============================================================
# INACTIVE MEMBER SERIALIZER
# ============================================================
class InactiveMemberSerializer(serializers.ModelSerializer):
    family_name = serializers.CharField(source="family.family_name", read_only=True)

    class Meta:
        model = Member
        fields = [
            "id",
            "name",
            "gender",
            "dob",
            "marital_status",
            "house_name",
            "family_name",
            "is_active",
            "inactive_reason",
            "inactive_date",
        ]
        
#Death Register
# registry/serializers.py

from datetime import date, timedelta

from rest_framework import serializers

from .models import DeathRegister, TombFee, Priest


class TombFeeMiniSerializer(serializers.ModelSerializer):
    """
    Minimal serializer for nested TombFee display inside Death Register.
    """
    tomb_type_name = serializers.CharField(
        source="tomb_type.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = TombFee
        fields = [
            "id",
            "tomb_type",
            "tomb_type_name",
            "tomb_fees",
            "church",
        ]

class DeathRegisterSerializer(serializers.ModelSerializer):
    """
    Main serializer for DeathRegister.

    Date rule:
    - Funeral date cannot be before date of death.
    - No upper bound on funeral date.
    - No future-date restriction.
    """

    # ---------------------------------------------------------
    # Read-only member information
    # ---------------------------------------------------------

    member_name = serializers.CharField(
        source="member.name",
        read_only=True
    )

    family_name = serializers.SerializerMethodField()

    house_name = serializers.CharField(
        source="member.house_name",
        read_only=True
    )

    # ---------------------------------------------------------
    # Member additional details
    # ---------------------------------------------------------

    register_number = serializers.CharField(
        source="member.register_number",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    folio_number = serializers.CharField(
        source="member.folio_number",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    marital_status = serializers.CharField(
        source="member.marital_status",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    profession = serializers.CharField(
        source="member.profession",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    gender = serializers.CharField(
        source="member.gender",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    date_of_birth = serializers.DateField(
        source="member.dob",
        read_only=True,
        default=None,
        allow_null=True
    )

    member_address = serializers.CharField(
        source="member.address",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    # ---------------------------------------------------------
    # Church information
    # ---------------------------------------------------------

    church_name = serializers.CharField(
        source="church.name",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    church_city = serializers.CharField(
        source="church.city",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    # ---------------------------------------------------------
    # Diocese information
    # ---------------------------------------------------------

    diocese_name = serializers.CharField(
        source="church.diocese.name",
        read_only=True,
        default=None,
        allow_null=True,
        allow_blank=True
    )

    # ---------------------------------------------------------
    # Vicar information
    # ---------------------------------------------------------

    vicar_name = serializers.SerializerMethodField()
    vicar_designation = serializers.SerializerMethodField()

    # ---------------------------------------------------------
    # Nested TombFee details
    # ---------------------------------------------------------

    tomb_fee_details = TombFeeMiniSerializer(
        source="tomb_fee",
        read_only=True
    )

    # ---------------------------------------------------------
    # Backward compatibility / display fields
    # ---------------------------------------------------------

    tomb_type_name = serializers.SerializerMethodField()

    tomb_charge = serializers.SerializerMethodField()

    # ---------------------------------------------------------
    # Available tomb fees
    # ---------------------------------------------------------

    available_tomb_fees = serializers.SerializerMethodField()

    # ---------------------------------------------------------
    # Date fields
    # ---------------------------------------------------------

    died_on = serializers.DateField(
        input_formats=[
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%Y/%m/%d",
            "%d/%m/%Y",
        ],
        required=True,
        allow_null=False
    )

    funeral_on = serializers.DateField(
        input_formats=[
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%Y/%m/%d",
            "%d/%m/%Y",
        ],
        required=True,
        allow_null=False
    )

    # ---------------------------------------------------------
    # Meta
    # ---------------------------------------------------------

    class Meta:
        model = DeathRegister

        fields = [
            "id",
            "church",
            "reg_no",

            "member",
            "member_name",
            "family_name",
            "house_name",

            # Member additional details
            "register_number",
            "folio_number",
            "marital_status",
            "profession",
            "gender",
            "date_of_birth",
            "member_address",

            # Church details
            "church_name",
            "church_city",

            # Diocese details
            "diocese_name",

            # Vicar details
            "vicar_name",
            "vicar_designation",

            "died_on",
            "funeral_on",

            "tomb_fee",
            "tomb_fee_details",
            "tomb_type_name",
            "tomb_charge",
            "available_tomb_fees",

            "tomb_idn",
            "reason_of_death",
            "remarks",

            "created_at",
        ]

        read_only_fields = (
            "reg_no",
            "church",
            "member",
            "tomb_type_name",
            "tomb_charge",
            "tomb_fee_details",
            "available_tomb_fees",
        )

    # =========================================================
    # DISPLAY FIELD HELPERS
    # =========================================================

    def get_family_name(self, obj):
        if obj.member and obj.member.family:
            return obj.member.family.family_name
        return None

    def get_tomb_type_name(self, obj):
        if obj.tomb_fee and obj.tomb_fee.tomb_type:
            return obj.tomb_fee.tomb_type.name
        return None

    def get_tomb_charge(self, obj):
        if obj.tomb_fee:
            return obj.tomb_fee.tomb_fees
        return None

    # =========================================================
    # VICAR INFORMATION
    # =========================================================

    def get_vicar_name(self, obj):
        if not obj.church:
            return None

        try:
            vicar = Priest.objects.filter(
                church=obj.church,
                designation="MAIN",
                is_active=True
            ).first()

            return vicar.name if vicar else None
        except Priest.DoesNotExist:
            return None

    def get_vicar_designation(self, obj):
        if not obj.church:
            return None

        try:
            vicar = Priest.objects.filter(
                church=obj.church,
                designation="MAIN",
                is_active=True
            ).first()

            if vicar:
                return vicar.get_designation_display()
            return None
        except Priest.DoesNotExist:
            return None

    # =========================================================
    # AVAILABLE TOMB FEES
    # =========================================================

    def get_available_tomb_fees(self, obj):
        if obj.tomb_fee:
            fees = TombFee.objects.filter(
                church=obj.church,
                tomb_type=obj.tomb_fee.tomb_type
            )

            return TombFeeMiniSerializer(fees, many=True).data

        return []

    # =========================================================
    # VALIDATION
    # =========================================================

    def validate(self, data):
        instance = self.instance
        is_update = instance is not None

        # -----------------------------------------------------
        # MEMBER
        # -----------------------------------------------------
        member = (
            data.get("member")
            or (instance.member if instance else None)
        )

        if not member:
            raise serializers.ValidationError({
                "member": "Member is required."
            })

        if member.expired and not is_update:
            raise serializers.ValidationError({
                "member": "Member is already marked as deceased."
            })

        # -----------------------------------------------------
        # DATES
        # -----------------------------------------------------
        died_on = data.get("died_on") or (
            instance.died_on if instance else None
        )

        funeral_on = data.get("funeral_on") or (
            instance.funeral_on if instance else None
        )

        # ✅ SINGLE RULE: funeral cannot be before death.
        # No upper bound. No future-date restriction.
        if died_on and funeral_on and funeral_on < died_on:
            raise serializers.ValidationError({
                "funeral_on": (
                    "Funeral date cannot be before the date of death."
                )
            })

        # -----------------------------------------------------
        # TOMB FEE
        # -----------------------------------------------------
        tomb_fee = data.get("tomb_fee") or (
            instance.tomb_fee if instance else None
        )

        reason_of_death = data.get("reason_of_death") or (
            instance.reason_of_death if instance else None
        )

        if not tomb_fee:
            raise serializers.ValidationError({
                "tomb_fee": "Tomb fee selection is required."
            })

        if not reason_of_death or not str(reason_of_death).strip():
            raise serializers.ValidationError({
                "reason_of_death": "Reason of death is required."
            })

        # -----------------------------------------------------
        # CHURCH / TOMB FEE CROSS-CHECK
        # -----------------------------------------------------
        church = (
            data.get("church")
            or (instance.church if instance else None)
        )

        if tomb_fee and church and tomb_fee.church_id != church.id:
            raise serializers.ValidationError({
                "tomb_fee": (
                    "Selected tomb fee does not belong to this church."
                )
            })

        if church and member.church_id != church.id:
            raise serializers.ValidationError({
                "member": "Member does not belong to this church."
            })

        return data

    # =========================================================
    # CREATE
    # =========================================================

    def create(self, validated_data):
        member = validated_data.get("member")

        # Mark member as deceased
        member.expired = True
        member.is_active = False
        member.inactive_reason = "DECEASED"
        member.inactive_date = date.today()
        member.save()

        # Update spouse status
        if member.spouse:
            member.spouse.marital_status = "WIDOWED"
            member.spouse.save()

        # Create death register
        death = DeathRegister.objects.create(**validated_data)

        return death


class DeathRegisterListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for list view.
    """

    member_name = serializers.CharField(
        source="member.name",
        read_only=True
    )

    family_name = serializers.SerializerMethodField()

    house_name = serializers.CharField(
        source="member.house_name",
        read_only=True
    )

    tomb_type_name = serializers.SerializerMethodField()

    tomb_charge = serializers.SerializerMethodField()

    class Meta:
        model = DeathRegister

        fields = [
            "id",
            "reg_no",
            "member",
            "member_name",
            "family_name",
            "house_name",
            "died_on",
            "funeral_on",
            "tomb_type_name",
            "tomb_charge",
            "created_at",
        ]

    def get_family_name(self, obj):
        if obj.member and obj.member.family:
            return obj.member.family.family_name
        return None

    def get_tomb_type_name(self, obj):
        if obj.tomb_fee and obj.tomb_fee.tomb_type:
            return obj.tomb_fee.tomb_type.name
        return None

    def get_tomb_charge(self, obj):
        if obj.tomb_fee:
            return obj.tomb_fee.tomb_fees
        return None


class DeathRegisterDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for single death record view."""

    # ✅ Return nested member object instead of just ID
    member = serializers.SerializerMethodField()

    member_name = serializers.CharField(
        source="member.name",
        read_only=True
    )
    family_name = serializers.SerializerMethodField()
    house_name = serializers.CharField(
        source="member.house_name",
        read_only=True
    )

    tomb_fee_details = TombFeeSerializer(
        source="tomb_fee",
        read_only=True
    )
    tomb_type_name = serializers.SerializerMethodField()
    tomb_charge = serializers.SerializerMethodField()

    days_since_death = serializers.SerializerMethodField()
    days_since_funeral = serializers.SerializerMethodField()

    class Meta:
        model = DeathRegister
        fields = [
            "id",
            "reg_no",
            "church",
            "member",
            "member_name",
            "family_name",
            "house_name",
            "died_on",
            "funeral_on",
            "tomb_fee",
            "tomb_fee_details",
            "tomb_type_name",
            "tomb_charge",
            "tomb_idn",
            "reason_of_death",
            "remarks",
            "days_since_death",
            "days_since_funeral",
            "created_at",
        ]

    def get_member(self, obj):
        if not obj.member:
            return None

        return {
            "id": obj.member.id,
            "name": obj.member.name,
            "gender": obj.member.gender,
            "email": obj.member.email,
            "mobile_no": obj.member.mobile_no,
            "dob": obj.member.dob,
            "age": obj.member.age,
            "house_name": obj.member.house_name,
            "house_sequence": obj.member.house_sequence,
            "is_family_head": obj.member.is_family_head,
            "is_active": obj.member.is_active,
            "expired": obj.member.expired,
            "marital_status": obj.member.marital_status,
            "family": {
                "id": obj.member.family.id,
                "family_name": obj.member.family.family_name,
            } if obj.member.family else None,
            "ward": {
                "id": obj.member.ward.id,
                "ward_name": obj.member.ward.ward_name,
            } if obj.member.ward else None,
        }

    def get_family_name(self, obj):
        if obj.member and obj.member.family:
            return obj.member.family.family_name
        return None

    def get_tomb_type_name(self, obj):
        if obj.tomb_fee and obj.tomb_fee.tomb_type:
            return obj.tomb_fee.tomb_type.name
        return None

    def get_tomb_charge(self, obj):
        if obj.tomb_fee:
            return obj.tomb_fee.tomb_fees
        return None

    def get_days_since_death(self, obj):
        return obj.get_days_since_death()

    def get_days_since_funeral(self, obj):
        return obj.get_days_since_funeral()
 
from django.contrib.auth import get_user_model
User = get_user_model()

class FamilyHeadUpdateSerializer(serializers.ModelSerializer):
    # Override foreign key fields to handle ID inputs properly
    ward = serializers.PrimaryKeyRelatedField(
        queryset=Ward.objects.all(),
        required=False,
        allow_null=True
    )
    
    grade = serializers.PrimaryKeyRelatedField(
        queryset=Grade.objects.all(),
        required=False,
        allow_null=True
    )

    class Meta:
        model = Member
        fields = [
            "name",
            "baptismal_name",
            "gender",
            "email",
            "marital_status",
            "spouse_name",
            "dob",
            "mobile_no",
            "phone_no",
            "blood_group",
            "father_name",
            "mother_name",
            "date_of_baptism",
            "parish_of_baptism",
            "educational_qualification",
            "sunday_school_qualification",
            "profession",
            "ward",
            "grade",
            "family_image",
            "joining_date",
            "transferred_from",
            "address",
            "relationship"
        ]
        
        extra_kwargs = {
            # STRING FIELDS (support allow_blank)
            "name": {
                "required": False,
                "allow_blank": False,
            },
            "baptismal_name": {
                "required": False,
                "allow_blank": True,
            },
            "gender": {
                "required": False,
                "allow_blank": False,
            },
            "email": {
                "required": False,
                "allow_blank": False,
            },
            "marital_status": {
                "required": False,
                "allow_blank": False,
            },
            "spouse_name": {
                "required": False,
                "allow_blank": True,
            },
            "mobile_no": {
                "required": False,
                "allow_blank": True,
            },
            "phone_no": {
                "required": False,
                "allow_blank": True,
            },
            "blood_group": {
                "required": False,
                "allow_blank": True,
            },
            "father_name": {
                "required": False,
                "allow_blank": True,
            },
            "mother_name": {
                "required": False,
                "allow_blank": True,
            },
            "parish_of_baptism": {
                "required": False,
                "allow_blank": True,
            },
            "educational_qualification": {
                "required": False,
                "allow_blank": True,
            },
            "sunday_school_qualification": {
                "required": False,
                "allow_blank": True,
            },
            "profession": {
                "required": False,
                "allow_blank": True,
            },
            "transferred_from": {
                "required": False,
                "allow_blank": True,
            },
            "address": {
                "required": False,
                "allow_blank": True,
            },
            
            # DATE FIELDS (support allow_null, NOT allow_blank)
            "dob": {
                "required": False,
                "allow_null": True,
            },
            "date_of_baptism": {
                "required": False,
                "allow_null": True,
            },
            "joining_date": {
                "required": False,
                "allow_null": True,
            },
            
            # FILE FIELDS
            "family_image": {
                "required": False,
                "allow_null": True,
            },
            
            # FOREIGN KEY FIELDS - handled by overridden fields above
            # We don't set extra_kwargs for ward, grade, relationship here
        }

    def validate(self, data):
        instance = self.instance

        if not instance.is_family_head:
            raise serializers.ValidationError(
                "This member is not a family head."
            )

        # Prevent duplicate email
        if "email" in data:
            email = data["email"]
            if email:
                if Member.objects.filter(email=email).exclude(pk=instance.pk).exists():
                    raise serializers.ValidationError({
                        "email": "Email already exists."
                    })
        
        # Validate ward belongs to church
        ward = data.get("ward")
        if ward and ward.church_id != instance.church_id:
            raise serializers.ValidationError({
                "ward": "Invalid ward selected."
            })
        
        # Validate grade belongs to church
        grade = data.get("grade")
        if grade and grade.church_id != instance.church_id:
            raise serializers.ValidationError({
                "grade": "Invalid grade selected."
            })

        return data

    def update(self, instance, validated_data):
        new_email = validated_data.get("email", instance.email)

        with transaction.atomic():
            member = super().update(instance, validated_data)

            # Update linked user email if head email changed
            if instance.is_family_head and instance.user:
                user = instance.user

                if user.email != new_email:
                    user.email = new_email
                    user.username = new_email  # username used for login
                    user.save(update_fields=["email", "username"])

        return member


class RegisterSettingSerializer(serializers.ModelSerializer):

    class Meta:
        model = RegisterSetting
        fields = "__all__"
        read_only_fields = (
            "church",
            "next_register_number",
            "next_folio_number",
            "current_financial_year_label",
            "created_at",
            "updated_at",
        )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["church_code"] = (
            instance.church.code if instance.church else None
        )
        return data

    def validate_separator(self, value):
        if value and len(value) > 5:
            raise serializers.ValidationError(
                "Separator must be 5 characters or fewer."
            )
        return value

    def validate(self, attrs):
        instance = self.instance
        if instance is None:
            return attrs

        new_next = attrs.get(
            "next_register_number", instance.next_register_number
        )
        if new_next < instance.next_register_number:
            raise serializers.ValidationError({
                "next_register_number": (
                    "The counter cannot be lowered. Already-issued "
                    "numbers would collide."
                )
            })

        new_folio = attrs.get(
            "next_folio_number", instance.next_folio_number
        )
        if new_folio < instance.next_folio_number:
            raise serializers.ValidationError({
                "next_folio_number": (
                    "The folio counter cannot be lowered."
                )
            })

        return attrs


class RegisterSettingCreateSerializer(serializers.ModelSerializer):
    starting_number = serializers.IntegerField(
        write_only=True, required=False, min_value=1, default=1
    )

    class Meta:
        model = RegisterSetting
        fields = "__all__"
        read_only_fields = (
            "church",
            "next_register_number",
            "next_folio_number",
            "created_at",
            "updated_at",
        )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["church_code"] = (
            instance.church.code if instance.church else None
        )
        return data

    def validate_separator(self, value):
        if value and len(value) > 5:
            raise serializers.ValidationError(
                "Separator must be 5 characters or fewer."
            )
        return value

    def validate_register_padding(self, value):
        if value is not None and (value < 1 or value > 10):
            raise serializers.ValidationError(
                "Padding must be between 1 and 10 digits."
            )
        return value

    def create(self, validated_data):
        starting = validated_data.pop("starting_number", 1)
        return RegisterSetting.objects.create(
            **validated_data,
            next_register_number=starting,
            next_folio_number=starting,
        )


class RegisterSettingPreviewSerializer(serializers.Serializer):
    """
    Accepts a draft RegisterSetting (unsaved) and returns the string
    that generate_register_number() would actually produce. Never
    touches the DB.
    """
    register_type = serializers.ChoiceField(
        choices=RegisterSetting.REGISTER_TYPES
    )
    register_prefix = serializers.CharField(
        required=False, allow_blank=True, max_length=20
    )
    register_suffix = serializers.CharField(
        required=False, allow_blank=True, max_length=20
    )
    register_padding = serializers.IntegerField(
        required=False, min_value=1, max_value=10, default=4
    )
    separator = serializers.CharField(
        required=False, allow_blank=True, max_length=5, default="/"
    )
    include_parish_code = serializers.BooleanField(default=True)
    include_leading_zeros = serializers.BooleanField(default=True)
    use_financial_year = serializers.BooleanField(default=False)
    financial_year_start_month = serializers.IntegerField(
        required=False, allow_null=True, min_value=1, max_value=12
    )
    financial_year_format = serializers.CharField(
        required=False, allow_blank=True, max_length=20, default="YYYY-YY"
    )
    next_register_number = serializers.IntegerField(
        required=False, min_value=1, default=1
    )

#priest master 
class PriestNameSerializer(serializers.ModelSerializer):

    class Meta:
        model = Church
        fields = ["vicar", "asst_vicar1", "asst_vicar2", "asst_vicar3"]


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Events
        fields = '__all__'
        read_only_fields = ("church", "created_at", "updated_at")  # Added updated_at

class OfferingSerializer(serializers.ModelSerializer):

    class Meta:
        model = Offering
        fields = "__all__"
        read_only_fields = (
            "church",
            "created_at",
            "updated_at",
        )

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Amount must be greater than zero"
            )
        return value

    def validate(self, data):
        is_cancelled = data.get(
            "is_cancelled",
            getattr(self.instance, "is_cancelled", False)
        )

        cancel_reason = data.get(
            "cancel_reason",
            getattr(self.instance, "cancel_reason", "")
        )

        if is_cancelled and not cancel_reason:
            raise serializers.ValidationError(
                {
                    "cancel_reason":
                    "Cancel reason is required when marking as cancelled."
                }
            )

        return data
    
class VisitorMasterSerializer(serializers.ModelSerializer):

    class Meta:
        model = VisitorMaster
        fields = "__all__"
        read_only_fields = ("church",)

    def validate_visitor_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Visitor name cannot be empty")
        return value
    
class SubscriptionSerializer(serializers.ModelSerializer):
    ledger_name = serializers.CharField(
        source="ledger.ledger_name", read_only=True, allow_null=True
    )
    grade_name = serializers.CharField(
        source="grade.name", read_only=True
    )

    class Meta:
        model = Subscription
        fields = "__all__"
        read_only_fields = ("church", "grade_name", "ledger_name")

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero")
        return value

    def validate(self, data):
        start_date = data.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )
        end_date = data.get(
            "end_date",
            getattr(self.instance, "end_date", None)
        )

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be before start date."}
            )

        is_cancelled = data.get(
            "is_cancelled",
            getattr(self.instance, "is_cancelled", False)
        )
        cancel_reason = data.get(
            "cancel_reason",
            getattr(self.instance, "cancel_reason", "")
        )
        if is_cancelled and not cancel_reason:
            raise serializers.ValidationError(
                {"cancel_reason": "Cancel reason is required when marking as cancelled."}
            )

        # Validate ledger if provided
        ledger = data.get("ledger")
        if ledger:
            request = self.context.get("request")
            church = request.user.church if request else None
            if church and ledger.church_id != church.id:
                raise serializers.ValidationError(
                    {"ledger": "Ledger does not belong to this church."}
                )

        return data
    
class AccountGroupMasterSerializer(serializers.ModelSerializer):
    under_group_name = serializers.CharField(
        source="under_group.group_name",
        read_only=True
    )

    ledgers_count = serializers.IntegerField(
        source="ledgers.count",
        read_only=True
    )

    sub_groups_count = serializers.IntegerField(
        source="sub_groups.count",
        read_only=True
    )

    class Meta:
        model = AccountGroupMaster
        fields = "__all__"
        read_only_fields = (
            "church",
            "ledgers_count",
            "sub_groups_count",
        )

    def validate_group_name(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "Group name cannot be empty"
            )
        return value

    def validate(self, data):
        # Prevent a group from being set as its own parent
        under_group = data.get("under_group")

        if (
            under_group
            and self.instance
            and under_group.id == self.instance.id
        ):
            raise serializers.ValidationError(
                {
                    "under_group":
                    "A group cannot be its own parent."
                }
            )

        return data
    
class AccountLedgerMasterSerializer(serializers.ModelSerializer):
    account_group_name = serializers.CharField(
        source="account_group.group_name", read_only=True
    )
    current_balance = serializers.SerializerMethodField()
    ledger_nature_display = serializers.CharField(
        source="get_ledger_nature_display", read_only=True
    )

    class Meta:
        model = AccountLedgerMaster
        fields = [
            "id",
            "ledger_code",
            "ledger_name",
            "alias",
            "account_group",
            "account_group_name",
            "ledger_nature",
            "ledger_nature_display",
            "status",
            "reserved",
            "op_balance",
            "current_balance",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ("church", "created_at", "updated_at", "current_balance")

    def get_current_balance(self, obj):
        return round(obj.get_current_balance(), 2)

    # --------------------------------------------------------
    # NAME UNIQUENESS
    # --------------------------------------------------------
    def validate_ledger_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Ledger name cannot be empty.")

        church = self.context.get("church") or getattr(self.instance, "church", None)
        if not church:
            return value.strip()

        qs = AccountLedgerMaster.objects.filter(
            church=church,
            ledger_name__iexact=value.strip(),
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                f'A ledger named "{value.strip()}" already exists in this church.'
            )
        return value.strip()

    # --------------------------------------------------------
    # LOCK RESERVED / VALIDATE GROUP
    # --------------------------------------------------------
    def validate(self, data):
        # Reserved rows can only have their status toggled
        if self.instance and self.instance.reserved:
            locked = {"ledger_name", "account_group", "ledger_nature", "ledger_code"}
            for field in locked:
                if field in data and data[field] != getattr(self.instance, field):
                    raise serializers.ValidationError({
                        field: (
                            "This is a system-seeded ledger. "
                            "Only the status field can be changed."
                        )
                    })

        # Block creating a reserved ledger through the API
        if not self.instance and data.get("reserved") is True:
            raise serializers.ValidationError({
                "reserved": (
                    "Reserved ledgers are seeded by the system, "
                    "not created via the API."
                )
            })

        # Group must belong to the same church
        church = self.context.get("church") or getattr(self.instance, "church", None)
        group = data.get("account_group") or getattr(self.instance, "account_group", None)
        if church and group and group.church_id != church.id:
            raise serializers.ValidationError({
                "account_group": "Group does not belong to this church."
            })

        return data

    # --------------------------------------------------------
    # LOCK OPENING BALANCE
    # --------------------------------------------------------
    def update(self, instance, validated_data):
        if "op_balance" in validated_data:
            new_balance = validated_data["op_balance"]
            old_balance = instance.op_balance or 0.0
            if old_balance > 0 and float(new_balance) != float(old_balance):
                raise serializers.ValidationError({
                    "op_balance": "Opening balance is already set and cannot be modified."
                })
        return super().update(instance, validated_data)

class LedgerEntrySerializer(serializers.ModelSerializer):
    ledger_name = serializers.CharField(
        source="ledger.ledger_name", read_only=True
    )
    account_group_name = serializers.CharField(
        source="ledger.account_group.group_name",
        read_only=True,
        allow_null=True,
    )
    ledger_nature = serializers.CharField(
        source="ledger.ledger_nature",
        read_only=True,
        allow_null=True,
    )
    payment_voucher = serializers.CharField(
        source="payment.voucher_number",
        read_only=True,
        allow_null=True,
    )
    receipt_voucher = serializers.CharField(
        source="receipt.receipt_number",
        read_only=True,
        allow_null=True,
    )
    contra_voucher = serializers.CharField(
        source="contra.voucher_number",
        read_only=True,
        allow_null=True,
    )
    
    # ✅ NEW FIELDS: Extract from related voucher
    member_name = serializers.SerializerMethodField()
    party_name = serializers.SerializerMethodField()
    
    running_balance = serializers.SerializerMethodField()

    class Meta:
        model = LedgerEntry
        fields = [
            "id",
            "church",
            "ledger",
            "ledger_name",
            "account_group_name",
            "ledger_nature",
            "entry_type",
            "amount",
            "entry_date",
            "narration",
            "payment",
            "payment_voucher",
            "receipt",
            "receipt_voucher",
            "contra",
            "contra_voucher",
            "is_cancelled",
            "is_reversal",
            "reversed_entry",
            "running_balance",
            "created_at",
            # ✅ NEW
            "member_name",
            "party_name",
        ]
        read_only_fields = (
            "church",
            "payment",
            "receipt",
            "contra",
            "is_cancelled",
            "is_reversal",
            "reversed_entry",
            "running_balance",
            "created_at",
        )

    def get_running_balance(self, obj):
        ctx = self.context.get("running_balance_context")
        if not ctx:
            return None
        return ctx.get(obj.id)

    def get_member_name(self, obj):
        """Return the member name from the linked Receipt"""
        if obj.receipt and obj.receipt.member:
            return obj.receipt.member.name
        return None

    def get_party_name(self, obj):
        """Return the party name from the linked Payment"""
        if obj.payment:
            return obj.payment.party_name
        return None
    
# ============================================================
# BANK ACCOUNT SERIALIZER
# ============================================================
from .models import BankAccount, AccountGroupMaster, AccountLedgerMaster, LedgerEntry
from .models import get_bank_ledger
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
class BankAccountSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    
    # ✅ ADDED: Field to show dynamic balance in the UI
    current_balance = serializers.SerializerMethodField()

    class Meta:
        model = BankAccount
        fields = [
            "id",
            "bank_name",
            "account_number",
            "masked_account_number",
            "display_name",
            "ifsc_code",
            "branch",
            "opening_balance",
            "current_balance",  # ✅ ADDED
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ("masked_account_number", "created_at", "updated_at")

        extra_kwargs = {
            "bank_name": {"required": True, "allow_blank": False},
            "account_number": {"required": True, "allow_blank": False},
            "ifsc_code": {"required": True, "allow_blank": False},
            "branch": {"required": True, "allow_blank": False},
            "opening_balance": {"required": True, "allow_null": False},
        }

    # ✅ ADDED: Calculate the dynamic balance
    def get_current_balance(self, obj):
        if obj.ledger:
            return round(obj.ledger.get_current_balance(), 2)
        return 0.0

    def validate_bank_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Bank name cannot be empty.")
        return value.strip()

    def validate_account_number(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Account number cannot be empty.")
        return value.strip()

    def _resolve_church(self, validated_data):
        """
        Resolve the church from context, then validated_data,
        then request.user. Never raises a raw KeyError.
        """
        church = self.context.get("church")

        if church is None:
            church = validated_data.get("church")

        if church is None:
            request = self.context.get("request")
            if request is not None:
                church = getattr(request.user, "church", None)

        if church is None:
            raise serializers.ValidationError({
                "detail": (
                    "Church context is missing. The bank account "
                    "cannot be created without a church."
                )
            })

        return church

    def _post_opening_balance(self, bank_account):
        """
        Post the opening balance pair ONCE per bank account.
        DEBIT  Bank Ledger
        CREDIT Capital Receipt Ledger (not Equity!)
        """
        church = bank_account.church
        opening = bank_account.opening_balance or 0

        if opening <= 0:
            return

        bank_ledger = bank_account.ledger
        if not bank_ledger:
            raise serializers.ValidationError({
                "opening_balance": "Bank ledger is not configured for this account."
            })

        capital_ledger = AccountLedgerMaster.objects.filter(
            church=church,
            ledger_name__iexact="Other donation for capital expenditute",
            account_group__group_name="A. Corpus Donations",
            status=True,
        ).first()

        if not capital_ledger:
            raise serializers.ValidationError({
                "opening_balance": (
                    "The 'Other donation for capital expenditute' ledger is not "
                    "configured. Run the chart-of-accounts seeder."
                )
            })

        narration = f"Opening Balance for {bank_account.bank_name} ({bank_account.masked_account_number})"

        with transaction.atomic():
            LedgerEntry.objects.create(
                church=church,
                ledger=bank_ledger,
                bank_account=bank_account,
                entry_type="DEBIT",
                amount=opening,
                entry_date=timezone.now().date(),
                narration=narration,
            )
            LedgerEntry.objects.create(
                church=church,
                ledger=capital_ledger,
                entry_type="CREDIT",
                amount=opening,
                entry_date=timezone.now().date(),
                narration=narration,
            )

    @transaction.atomic
    def create(self, validated_data):
        church = self._resolve_church(validated_data)
        validated_data.setdefault("church", church)

        bank_account = super().create(validated_data)

        from .models import AccountGroupMaster, AccountLedgerMaster
        opening_group = AccountGroupMaster.objects.get(church=church, group_name="I. Opening Balances")
        
        bank_ledger = AccountLedgerMaster.objects.create(
            church=church,
            ledger_name=f"Bank - {bank_account.bank_name} {bank_account.masked_account_number}",
            account_group=opening_group,
            ledger_nature="ASSET",
            status=True,
            reserved=False,
            ledger_code=1000, 
        )
        
        bank_account.ledger = bank_ledger
        bank_account.save(update_fields=["ledger"])

        self._post_opening_balance(bank_account)
        return bank_account

    @transaction.atomic
    def update(self, instance, validated_data):
        old_opening = float(instance.opening_balance or 0)
        new_opening_value = validated_data.get("opening_balance", instance.opening_balance)
        new_opening = float(new_opening_value or 0)

        if old_opening > 0 and new_opening != old_opening:
            raise serializers.ValidationError({
                "opening_balance": (
                    f"Opening balance is locked at ₹{old_opening:,.2f}. "
                    f"It cannot be changed to ₹{new_opening:,.2f} after "
                    f"the account is created. To correct it, post a contra "
                    f"entry or a journal adjustment between this account "
                    f"and the correcting ledger."
                )
            })

        bank_account = super().update(instance, validated_data)

        if old_opening == 0 and new_opening > 0:
            self._post_opening_balance(bank_account)

        return bank_account
# ============================================================
# PAYMENT SERIALIZERS
# ============================================================

class PaymentMasterSerializer(serializers.ModelSerializer):
    account_ledger_name = serializers.CharField(
        source="account_ledger.ledger_name",
        read_only=True,
    )
    bank_account_display = serializers.CharField(
        source="bank_account.display_name",
        read_only=True,
        allow_null=True,
    )
    payment_type_label = serializers.CharField(
        source="get_payment_type_display",
        read_only=True,
    )
    payment_mode_label = serializers.CharField(
        source="get_payment_mode_display",
        read_only=True,
    )
    cancel_reason_label = serializers.CharField(
        source="get_cancel_reason_display",
        read_only=True,
        allow_null=True,
    )
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = PaymentMaster
        fields = [
            "id",
            "voucher_number",
            "ref_no",
            "payment_date",
            "party_name",
            "payment_type",
            "payment_type_label",
            "payment_mode",
            "payment_mode_label",
            "bank_account",
            "bank_account_display",
            "account_ledger",
            "account_ledger_name",
            "amount",
            "narration",
            "is_cancelled",
            "cancel_reason",
            "cancel_reason_label",
            "cancel_remarks",
            "cancelled_at",
            "status_label",
            "created_at",
            "updated_at",
        ]
        read_only_fields = (
            "voucher_number",
            "is_cancelled",
            "cancel_reason",
            "cancel_remarks",
            "cancelled_at",
            "created_at",
            "updated_at",
        )

    def get_status_label(self, obj):
        return "Cancelled" if obj.is_cancelled else "Paid"

    def validate_amount(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError(
                "Amount must be greater than zero."
            )
        return value

    def validate_party_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Party name cannot be empty.")
        return value.strip()

    def validate(self, data):
        church = self.context.get("church")

        payment_type = data.get(
            "payment_type",
            getattr(self.instance, "payment_type", "BANK"),
        )
        bank_account = data.get(
            "bank_account",
            getattr(self.instance, "bank_account", None),
        )

        # ------------------------------------------------------
        # CASH — force bank_account to None
        # ------------------------------------------------------
        if payment_type == "CASH":
            data["bank_account"] = None
            bank_account = None

        # ------------------------------------------------------
        # BANK — bank_account is required (with auto-fill for
        # the single-account case)
        # ------------------------------------------------------
        elif payment_type == "BANK":
            if not church:
                raise serializers.ValidationError({
                    "detail":
                        "No church context. Cannot validate bank account."
                })

            active_banks = church.bank_accounts.filter(is_active=True)

            if bank_account is None:
                if active_banks.count() == 0:
                    raise serializers.ValidationError({
                        "bank_account": (
                            "No bank accounts configured. "
                            "Add a bank account first."
                        )
                    })
                if active_banks.count() == 1:
                    bank_account = active_banks.first()
                    data["bank_account"] = bank_account
                else:
                    raise serializers.ValidationError({
                        "bank_account": (
                            "Please select which bank account this "
                            "payment was made from."
                        )
                    })
            else:
                if bank_account.church_id != church.id:
                    raise serializers.ValidationError({
                        "bank_account":
                            "Bank account does not belong to this church."
                    })
                if not bank_account.is_active:
                    raise serializers.ValidationError({
                        "bank_account":
                            "Selected bank account is inactive."
                    })

        # ------------------------------------------------------
        # Account ledger validation
        # ------------------------------------------------------
        ledger = data.get(
            "account_ledger",
            getattr(self.instance, "account_ledger", None),
        )
        if ledger is None:
            raise serializers.ValidationError({
                "account_ledger": "Account ledger is required."
            })

        if church and ledger.church_id != church.id:
            raise serializers.ValidationError({
                "account_ledger": "Ledger does not belong to this church."
            })

        nature = (ledger.ledger_nature or "").upper()
        if nature not in ("EXPENSE", "ASSET", "LIABILITY"):
            raise serializers.ValidationError({
                "account_ledger": (
                    f"Payments can only be posted to expense, asset, "
                    f"or liability ledgers. '{ledger.ledger_name}' is "
                    f"{nature.lower()}."
                )
            })

        # ======================================================
        # Insufficient balance check
        #
        # CASH -> the church's Cash in Hand ledger
        # BANK -> the SELECTED bank account's own ledger
        # ======================================================
        amount = data.get("amount")
        if church and amount and payment_type:
            if payment_type == "CASH":
                source_ledger = get_cash_ledger(church)
                source_label = "cash"
            else:
                source_ledger = bank_account.ledger if bank_account else None
                source_label = (
                    bank_account.display_name if bank_account else "bank"
                )

            if not source_ledger:
                raise serializers.ValidationError({
                    "detail": (
                        f"No ledger is configured for {source_label}. "
                        f"Cannot post payment."
                    )
                })

            available = source_ledger.get_current_balance()
            requested = float(amount)

            if requested > available:
                raise serializers.ValidationError({
                    "amount": (
                        f"Insufficient balance in {source_label}. "
                        f"Available: ₹{available:.2f}, "
                        f"requested: ₹{requested:.2f}."
                    )
                })

        return data
    
    def create(self, validated_data):
        validated_data["church"] = self.context["church"]
        return super().create(validated_data)


class PaymentCancelSerializer(serializers.Serializer):
    cancel_reason = serializers.ChoiceField(
        choices=PaymentMaster.CANCEL_REASON_CHOICES
    )
    cancel_remarks = serializers.CharField(required=True, allow_blank=False)
    acknowledge = serializers.BooleanField()

    def validate_acknowledge(self, value):
        if not value:
            raise serializers.ValidationError(
                "You must acknowledge that this record will remain in the audit history."
            )
        return value
    
class QurbanaReceiptsSerializer(serializers.ModelSerializer):

    class Meta:
        model = QurbanaReceipts
        fields = "__all__"
        read_only_fields = ("church")

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Name cannot be empty")
        return value

from rest_framework import serializers

from .models import CommitteeMaster
from rest_framework import serializers
from .models import CommitteeMaster, Priest

class CommitteeMasterSerializer(serializers.ModelSerializer):
    # ✅ Read-only fields to return the names and designations to the frontend
    president_name = serializers.CharField(source="president.name", read_only=True)
    president_designation = serializers.CharField(source="president.get_designation_display", read_only=True)
    vice_president_name = serializers.CharField(source="vice_president.name", read_only=True)
    vice_president_designation = serializers.CharField(source="vice_president.get_designation_display", read_only=True)

    class Meta:
        model = CommitteeMaster
        fields = "__all__"
        read_only_fields = (
            "church",
            "committee_code",
            # ✅ Make the auto-fetched names read-only
            "president_name",
            "president_designation",
            "vice_president_name",
            "vice_president_designation",
        )

    def validate(self, data):
        from_date = data.get(
            "committee_from_date",
            getattr(self.instance, "committee_from_date", None)
        )

        to_date = data.get(
            "committee_to_date",
            getattr(self.instance, "committee_to_date", None)
        )

        if from_date and to_date and to_date < from_date:
            raise serializers.ValidationError({
                "committee_to_date":
                    "To date cannot be before from date."
            })

        members = data.get("members", [])

        if not isinstance(members, list):
            raise serializers.ValidationError({
                "members": "Members must be a list."
            })

        for index, item in enumerate(members):
            if not isinstance(item, dict):
                raise serializers.ValidationError({
                    "members": f"Member {index + 1} must be an object."
                })

            if not item.get("member"):
                raise serializers.ValidationError({
                    "members":
                        f"Member {index + 1}: member is required."
                })

            if not item.get("designation"):
                raise serializers.ValidationError({
                    "members":
                        f"Member {index + 1}: designation is required."
                })

            if not item.get("phone"):
                raise serializers.ValidationError({
                    "members":
                        f"Member {index + 1}: phone is required."
                })

            phone = str(item.get("phone", "")).strip()

            if len(phone) < 7 or len(phone) > 20:
                raise serializers.ValidationError({
                    "members":
                        f"Member {index + 1}: phone must be between 7 and 20 characters."
                })

        # =========================================================
        # ✅ AUTO-ASSIGN PRESIDENT & VICE PRESIDENT
        # =========================================================
        # We only run this on CREATE (not update) to prevent overriding
        # historical data if a vicar changes later.
        request = self.context.get("request")
        
        if request and not self.instance:
            church = request.user.church
            
            # 1. Auto-assign Active Vicar as President
            if not data.get("president"):
                active_vicar = Priest.objects.filter(
                    church=church, 
                    designation="MAIN", 
                    is_active=True
                ).order_by("-date_from").first()
                
                if active_vicar:
                    data["president"] = active_vicar

            # 2. Auto-assign Active Assistant Vicar as Vice President
            if not data.get("vice_president"):
                active_asst_vicar = Priest.objects.filter(
                    church=church, 
                    designation="ASSISTANT", 
                    is_active=True
                ).order_by("-date_from").first()
                
                if active_asst_vicar:
                    data["vice_president"] = active_asst_vicar

        return data

class MemberDirectorySerializer(serializers.ModelSerializer):
    relationship = serializers.CharField(source="relationship.name", read_only=True)
    family_name = serializers.CharField(source="family.family_name", read_only=True)
    ward_name = serializers.CharField(source="ward.ward_name", read_only=True)
    grade = serializers.CharField(source="grade.name", read_only=True)

    class Meta:
        model = Member
        fields = [
            "id",
            "name",
            "gender",
            "age",
            "email",
            "mobile_no",
            "phone_no",
            "marital_status",
            "spouse_name",
            "relationship",
            "is_family_head",
            "family_name",
            "ward_name",
            "grade",
            "profession",
            "blood_group",
            "father_name",
            "mother_name",
            "house_name",
            "address",
        ]
# registry/serializers.py - Add this after the existing MemberSerializer

# ============================================================
# MEMBER DETAIL SERIALIZER - For detailed member views
# ============================================================

class MemberDetailSerializer(serializers.ModelSerializer):
    """
    Detailed Member serializer with nested relationship data.
    This resolves foreign keys to their display names.
    """
    
    # Nested relationship fields with display data
    relationship = serializers.SerializerMethodField()
    family = serializers.SerializerMethodField()
    ward = serializers.SerializerMethodField()
    grade = serializers.SerializerMethodField()
    
    # Additional computed fields
    family_name = serializers.SerializerMethodField()
    family_head_name = serializers.SerializerMethodField()
    ward_name = serializers.SerializerMethodField()
    grade_name = serializers.SerializerMethodField()
    relationship_name = serializers.SerializerMethodField()
    
    # Image URL
    family_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Member
        fields = [
            "id",
            "register_number",
            "folio_number",
            "name",
            "baptismal_name",
            "gender",
            "email",
            "marital_status",
            "spouse_name",
            "dob",
            "age",
            "mobile_no",
            "phone_no",
            "blood_group",
            "expired",
            "father_name",
            "mother_name",
            "date_of_baptism",
            "parish_of_baptism",
            "educational_qualification",
            "sunday_school_qualification",
            "profession",
            "house_name",
            "address",
            "is_family_head",
            "is_active",
            "joining_date",
            "transferred_from",
            "created_at",
            "updated_at",
            # Nested objects
            "relationship",
            "family",
            "ward",
            "grade",
            # Display fields
            "family_name",
            "family_head_name",
            "ward_name",
            "grade_name",
            "relationship_name",
            "family_image_url",
        ]
    
    def get_relationship(self, obj):
        """Return relationship as nested object with id and name"""
        if obj.relationship:
            return {
                "id": obj.relationship.id,
                "name": obj.relationship.name
            }
        return None
    
    def get_family(self, obj):
        """Return family as nested object with id and family_name"""
        if obj.family:
            return {
                "id": obj.family.id,
                "family_name": obj.family.family_name
            }
        return None
    
    def get_ward(self, obj):
        """Return ward as nested object with id, ward_name, ward_number, place"""
        if obj.ward:
            return {
                "id": obj.ward.id,
                "ward_name": obj.ward.ward_name,
                "ward_number": obj.ward.ward_number,
                "place": obj.ward.place
            }
        return None
    
    def get_grade(self, obj):
        """Return grade as nested object with id and name"""
        if obj.grade:
            return {
                "id": obj.grade.id,
                "name": obj.grade.name
            }
        return None
    
    def get_family_name(self, obj):
        """Get family name as string"""
        return obj.family.family_name if obj.family else None
    
    def get_family_head_name(self, obj):
        """Get the family head name for this member's household"""
        if obj.family and obj.house_name:
            head = Member.objects.filter(
                family=obj.family,
                house_name=obj.house_name,
                house_sequence=obj.house_sequence,
                is_family_head=True,
                is_active=True,
                expired=False
            ).first()
            return head.name if head else None
        return None
    
    def get_ward_name(self, obj):
        """Get ward name as string"""
        return obj.ward.ward_name if obj.ward else None
    
    def get_grade_name(self, obj):
        """Get grade name as string"""
        return obj.grade.name if obj.grade else None
    
    def get_relationship_name(self, obj):
        """Get relationship name as string"""
        if obj.is_family_head:
            return "HEAD"
        return obj.relationship.name if obj.relationship else None
    
    def get_family_image_url(self, obj):
        """Get family image URL with fallback to head's image"""
        request = self.context.get("request")
        
        if not request:
            return None
        
        # If this member is the head and has an image
        if obj.is_family_head and obj.family_image:
            try:
                return request.build_absolute_uri(obj.family_image.url)
            except:
                return None
        
        # Find the head of this household
        head = Member.objects.filter(
            family=obj.family,
            house_name=obj.house_name,
            house_sequence=obj.house_sequence,
            is_family_head=True,
            is_active=True,
            expired=False
        ).first()
        
        if head and head.family_image:
            try:
                return request.build_absolute_uri(head.family_image.url)
            except:
                return None
        
        return None


# -------------------------------------------------OLD DTATA---------------------------------------------------------------


# ============================================================
# LEGACY BAPTISM SERIALIZER
# ============================================================

class LegacyBaptismSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source="church.name", read_only=True)

    class Meta:
        model = LegacyBaptism
        fields = "__all__"
        read_only_fields = ("church", "created_at", "updated_at")

    def validate_date_of_baptism(self, value):
        if value and value > date.today():
            raise serializers.ValidationError(
                "Date of baptism cannot be in the future."
            )
        return value

    def validate_dob(self, value):
        if value and value > date.today():
            raise serializers.ValidationError(
                "Date of birth cannot be in the future."
            )
        return value

    def validate(self, data):
        church = self.context.get("church")
        register_number = data.get("register_number")

        if church and register_number:
            qs = LegacyBaptism.objects.filter(
                church=church,
                register_number=register_number
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({
                    "register_number":
                        "A legacy baptism with this register number "
                        "already exists in this church."
                })
        return data

    def create(self, validated_data):
        validated_data["church"] = self.context["church"]
        return super().create(validated_data)


class LegacyBaptismListSerializer(serializers.ModelSerializer):
    class Meta:
        model = LegacyBaptism
        fields = [
            "id",
            "register_number",
            "date_of_baptism",
            "name",
            "baptismal_name",
            "gender",
            "family_name",
            "house_name",
            "parish_of_baptism",
            "created_at",
        ]


# ============================================================
# LEGACY MARRIAGE SERIALIZER
# ============================================================

class LegacyMarriageSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source="church.name", read_only=True)

    class Meta:
        model = LegacyMarriage
        fields = "__all__"
        read_only_fields = ("church", "created_at", "updated_at")

    def validate_date(self, value):
        if value and value > date.today():
            raise serializers.ValidationError(
                "Marriage date cannot be in the future."
            )
        return value

    def validate(self, data):
        church = self.context.get("church")
        register_number = data.get("register_number")

        if church and register_number:
            qs = LegacyMarriage.objects.filter(
                church=church,
                register_number=register_number
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({
                    "register_number":
                        "A legacy marriage with this register number "
                        "already exists in this church."
                })
        return data

    def create(self, validated_data):
        validated_data["church"] = self.context["church"]
        return super().create(validated_data)


class LegacyMarriageListSerializer(serializers.ModelSerializer):
    class Meta:
        model = LegacyMarriage
        fields = [
            "id",
            "register_number",
            "date",
            "marriage_type",
            "groom_name",
            "bride_name",
            "minister_of_marriage",
            "created_at",
        ]


# ============================================================
# LEGACY DEATH SERIALIZER
# ============================================================

class LegacyDeathSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source="church.name", read_only=True)

    class Meta:
        model = LegacyDeath
        fields = "__all__"
        read_only_fields = ("church", "created_at", "updated_at")

    def validate_died_on(self, value):
        if value and value > date.today():
            raise serializers.ValidationError(
                "Date of death cannot be in the future."
            )
        return value

    def validate(self, data):
        church = self.context.get("church")
        reg_no = data.get("reg_no")

        # Duplicate register number within church
        if church and reg_no:
            qs = LegacyDeath.objects.filter(
                church=church,
                reg_no=reg_no
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({
                    "reg_no":
                        "A legacy death record with this register "
                        "number already exists in this church."
                })

        # Funeral cannot be before death
        died_on = data.get(
            "died_on",
            getattr(self.instance, "died_on", None)
        )
        funeral_on = data.get(
            "funeral_on",
            getattr(self.instance, "funeral_on", None)
        )

        if died_on and funeral_on and funeral_on < died_on:
            raise serializers.ValidationError({
                "funeral_on":
                    "Funeral date cannot be before the date of death."
            })

        return data

    def create(self, validated_data):
        validated_data["church"] = self.context["church"]
        return super().create(validated_data)


class LegacyDeathListSerializer(serializers.ModelSerializer):
    class Meta:
        model = LegacyDeath
        fields = [
            "id",
            "reg_no",
            "name",
            "gender",
            "age_at_death",
            "family_name",
            "house_name",
            "died_on",
            "funeral_on",
            "created_at",
        ]

# ============================================================
# RECEIPT SERIALIZERS
# ============================================================

class ReceiptLineSerializer(serializers.ModelSerializer):
    ledger_name = serializers.CharField(
        source="ledger.ledger_name", read_only=True
    )
    subscription_label = serializers.SerializerMethodField()

    class Meta:
        model = ReceiptLine
        fields = [
            "id",
            "ledger",
            "ledger_name",
            "subscription",
            "subscription_label",
            "amount",
            "position",
        ]
        read_only_fields = ("id", "ledger_name", "subscription_label")

    def get_subscription_label(self, obj):
        if not obj.subscription:
            return None
        return f"{obj.subscription.grade.name} — {obj.subscription.term}"

    

class ReceiptMasterListSerializer(serializers.ModelSerializer):
    member_name = serializers.SerializerMethodField()
    payment_details = serializers.SerializerMethodField()
    particulars = serializers.SerializerMethodField()

    class Meta:
        model = ReceiptMaster
        fields = [
            "id",
            "receipt_number",
            "receipt_date",
            "member",
            "member_name",
            "non_member_name",
            "ref_no",
            "payment_details",
            "particulars",
            "grand_total",
            "is_cancelled",
            "created_at",
        ]

    def get_member_name(self, obj):
        if obj.member_id:
            return obj.member.name
        return obj.non_member_name or "Non-Member"

    def get_payment_details(self, obj):
        if obj.payment_type == "BANK":
            parts = ["Bank"]
            if obj.transaction_type:
                parts.append(obj.get_transaction_type_display())

            label = " · ".join(parts)

            if obj.bank_account:
                display = (
                    getattr(obj.bank_account, "display_name", None)
                    or obj.bank_account.bank_name
                )
                label += f"; {display}"

            return label

        return "Cash"

    def get_particulars(self, obj):
        names = [
            line.ledger.ledger_name
            for line in obj.lines.all()
        ]
        return " + ".join(names) if names else "—"



class ReceiptMasterSerializer(serializers.ModelSerializer):
    lines = ReceiptLineSerializer(many=True)

    member_name = serializers.SerializerMethodField()
    bank_account_display = serializers.SerializerMethodField()
    payment_details = serializers.SerializerMethodField()

    class Meta:
        model = ReceiptMaster
        fields = [
            "id",
            "receipt_number",
            "receipt_date",
            "ref_no",
            "member",
            "member_name",
            "non_member_name",
            "payment_type",
            "transaction_type",
            "bank_account",
            "bank_account_display",
            "payment_details",
            "narration",
            "grand_total",
            "is_cancelled",
            "cancel_reason",
            "cancel_remarks",
            "cancelled_at",
            "lines",
            "created_at",
            "updated_at",
        ]

        read_only_fields = (
            "receipt_number",
            "grand_total",
            "is_cancelled",
            "cancel_reason",
            "cancel_remarks",
            "cancelled_at",
            "created_at",
            "updated_at",
            "member_name",
            "bank_account_display",
            "payment_details",
        )

    def get_member_name(self, obj):
        if obj.member_id:
            return obj.member.name

        return obj.non_member_name or "Non-Member"

    def get_payment_details(self, obj):
        if obj.payment_type == "BANK":
            label = "Bank"

            if obj.transaction_type:
                label += f" · {obj.get_transaction_type_display()}"

            if obj.bank_account:
                display = (
                    getattr(obj.bank_account, "display_name", None)
                    or obj.bank_account.bank_name
                )
                label += f"; {display}"

            return label

        return "Cash"

    def get_bank_account_display(self, obj):
        if not obj.bank_account:
            return None

        return (
            getattr(obj.bank_account, "display_name", None)
            or f"{obj.bank_account.bank_name} {obj.bank_account.masked_account_number or ''}".strip()
        )

    # ==========================================================
    # VALIDATION
    # ==========================================================

    def validate(self, data):
        church = self.context.get("church")

        # A cancelled receipt must never be edited / re-posted
        if self.instance and self.instance.is_cancelled:
            raise serializers.ValidationError({
                "detail": "A cancelled receipt cannot be edited."
            })

        payment_type = data.get(
            "payment_type",
            getattr(self.instance, "payment_type", "BANK"),
        )

        transaction_type = data.get(
            "transaction_type",
            getattr(self.instance, "transaction_type", None),
        )

        bank_account = data.get(
            "bank_account",
            getattr(self.instance, "bank_account", None),
        )

        # ------------------------------------------------------
        # RECEIPT PARTY: MEMBER OR NON-MEMBER
        # ------------------------------------------------------

        member_was_provided = "member" in data
        name_was_provided = "non_member_name" in data

        if self.instance:
            member = (
                data["member"]
                if member_was_provided
                else self.instance.member
            )

            non_member_name = (
                data["non_member_name"]
                if name_was_provided
                else self.instance.non_member_name
            )
        else:
            member = data.get("member")
            non_member_name = data.get("non_member_name", "")

        non_member_name = (non_member_name or "").strip()

        if member is not None:

            if church and member.church_id != church.id:
                raise serializers.ValidationError({
                    "member": "Member does not belong to this church."
                })

            # A non-member name must not be submitted together
            # with a selected member.
            if name_was_provided and non_member_name:
                raise serializers.ValidationError({
                    "non_member_name": (
                        "Select either a member or a non-member, not both."
                    )
                })

            # Switching to a member clears the previous
            # non-member name.
            data["non_member_name"] = ""

        else:
            # Non-member receipts require a name.
            if not non_member_name:
                raise serializers.ValidationError({
                    "non_member_name": (
                        "Enter a name for the non-member receipt."
                    )
                })

            # Ensure member=NULL is saved when creating or
            # switching to a non-member receipt.
            data["member"] = None
            data["non_member_name"] = non_member_name

        # ------------------------------------------------------
        # CASH — force bank_account to None
        # ------------------------------------------------------

        if payment_type == "CASH":
            data["bank_account"] = None
            data["transaction_type"] = None

        # ------------------------------------------------------
        # BANK — bank_account is required (with auto-fill for
        # the single-account case)
        # ------------------------------------------------------

        elif payment_type == "BANK":
            if not transaction_type:
                raise serializers.ValidationError({
                    "transaction_type":
                        "Transaction type is required for bank receipts."
                })

            if not church:
                raise serializers.ValidationError({
                    "detail":
                        "No church context. Cannot validate bank account."
                })

            active_banks = church.bank_accounts.filter(is_active=True)

            if bank_account is None:
                if active_banks.count() == 0:
                    raise serializers.ValidationError({
                        "bank_account": (
                            "No bank accounts configured. "
                            "Add a bank account first."
                        )
                    })

                if active_banks.count() == 1:
                    data["bank_account"] = active_banks.first()

                else:
                    raise serializers.ValidationError({
                        "bank_account": (
                            "Please select which bank account "
                            "received this payment."
                        )
                    })

            else:
                if bank_account.church_id != church.id:
                    raise serializers.ValidationError({
                        "bank_account":
                            "Bank account does not belong to this church."
                    })

                if not bank_account.is_active:
                    raise serializers.ValidationError({
                        "bank_account":
                            "Selected bank account is inactive."
                    })

        # ------------------------------------------------------
        # Lines (required on create; optional on PATCH)
        # ------------------------------------------------------

        if self.instance and "lines" not in data:
            return data

        lines = data.get("lines") or []

        if not lines:
            raise serializers.ValidationError({
                "lines": "At least one Particulars line is required."
            })

        total = 0

        for idx, line in enumerate(lines):
            amount = line.get("amount")
            ledger = line.get("ledger")

            if amount is None or amount <= 0:
                raise serializers.ValidationError({
                    "lines":
                        f"Line {idx + 1}: amount must be greater than zero."
                })

            if ledger is None:
                raise serializers.ValidationError({
                    "lines":
                        f"Line {idx + 1}: ledger is required."
                })

            if church and ledger.church_id != church.id:
                raise serializers.ValidationError({
                    "lines":
                        f"Line {idx + 1}: ledger does not belong to this church."
                })

            # Legacy ledger is retained for historical records only.
            # It must not be used for new receipt postings.
            if (
                (ledger.ledger_name or "").strip().casefold()
                == "monthly subscription (legacy ledger)"
            ):
                raise serializers.ValidationError({
                    "lines": (
                        f"Line {idx + 1}: this is a legacy ledger and "
                        "cannot be used for new receipt postings. "
                        "Select a ledger under the Monthly subscription group."
                    )
                })

            # Only INCOME ledgers can be posted to a receipt line
            if (ledger.ledger_nature or "").upper() != "INCOME":
                raise serializers.ValidationError({
                    "lines": (
                        f"Line {idx + 1}: only INCOME ledgers can be used "
                        f"on a receipt. '{ledger.ledger_name}' is "
                        f"{(ledger.ledger_nature or 'UNKNOWN').lower()}."
                    )
                })

            total += amount

        data["_computed_total"] = total

        return data

    # ==========================================================
    # CREATE
    # ==========================================================

    @transaction.atomic
    def create(self, validated_data):
        lines_data = validated_data.pop("lines", [])
        validated_data.pop("_computed_total", None)

        church = self.context.get("church")

        if church:
            validated_data["church"] = church

        validated_data["grand_total"] = sum(
            (l.get("amount") or 0) for l in lines_data
        )

        receipt = ReceiptMaster.objects.create(**validated_data)

        for idx, line in enumerate(lines_data):
            ReceiptLine.objects.create(
                receipt=receipt,
                ledger=line["ledger"],
                subscription=line.get("subscription"),
                amount=line["amount"],
                position=idx,
            )

        total = (
            ReceiptLine.objects
            .filter(receipt=receipt)
            .aggregate(s=Sum("amount"))["s"]
            or 0
        )

        receipt.grand_total = total
        receipt.save(update_fields=["grand_total"])

        try:
            receipt.post_to_ledger()
        except DjangoValidationError as e:
            # Atomic block rolls back the receipt + lines
            raise serializers.ValidationError({"detail": e.messages})

        return receipt

    # ==========================================================
    # UPDATE
    # ==========================================================

    @transaction.atomic
    def update(self, instance, validated_data):
        lines_data = validated_data.pop("lines", None)
        validated_data.pop("_computed_total", None)

        if instance.is_cancelled:
            raise serializers.ValidationError({
                "detail": "A cancelled receipt cannot be edited."
            })

        if instance.ledger_entries.filter(
            is_cancelled=False, is_reversal=False
        ).exists():
            instance.reverse_ledger_entry()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        if lines_data is not None:
            instance.lines.all().delete()

            for idx, line in enumerate(lines_data):
                ReceiptLine.objects.create(
                    receipt=instance,
                    ledger=line["ledger"],
                    subscription=line.get("subscription"),
                    amount=line["amount"],
                    position=idx,
                )

            total = (
                ReceiptLine.objects
                .filter(receipt=instance)
                .aggregate(s=Sum("amount"))["s"]
                or 0
            )

            instance.grand_total = total
            instance.save(update_fields=["grand_total"])

        try:
            instance.post_to_ledger()
        except DjangoValidationError as e:
            raise serializers.ValidationError({"detail": e.messages})

        return instance


class ReceiptCancelSerializer(serializers.Serializer):
    cancel_reason = serializers.ChoiceField(
        choices=ReceiptMaster.CANCEL_REASON_CHOICES
    )
    cancel_remarks = serializers.CharField(
        required=True, allow_blank=False
    )
    acknowledge = serializers.BooleanField()

    def validate_acknowledge(self, value):
        if not value:
            raise serializers.ValidationError(
                "You must acknowledge that this record will remain "
                "in the audit history."
            )
        return value

# ----------------------------------------------------Contra--------------------------------------------------------------------

class ContraMasterSerializer(serializers.ModelSerializer):
    from_ledger_name = serializers.SerializerMethodField()
    to_ledger_name = serializers.SerializerMethodField()

    contra_type_label = serializers.CharField(
        source="get_contra_type_display",
        read_only=True,
    )

    cancel_reason_label = serializers.CharField(
        source="get_cancel_reason_display",
        read_only=True,
        allow_null=True,
    )

    status_label = serializers.SerializerMethodField()

    class Meta:
        model = ContraMaster
        fields = [
            "id",
            "voucher_number",
            "contra_date",
            "ref_no",
            "contra_type",
            "contra_type_label",
            "from_ledger",
            "from_ledger_name",
            "to_ledger",
            "to_ledger_name",
            "from_bank_account",
            "to_bank_account",
            "amount",
            "narration",
            "is_cancelled",
            "cancel_reason",
            "cancel_reason_label",
            "cancel_remarks",
            "cancelled_at",
            "status_label",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "voucher_number",
            "is_cancelled",
            "cancel_reason",
            "cancel_remarks",
            "cancelled_at",
            "created_at",
            "updated_at",
        ]

        extra_kwargs = {
            "from_ledger": {
                "required": False,
                "allow_null": True,
            },
            "to_ledger": {
                "required": False,
                "allow_null": True,
            },
            "from_bank_account": {
                "required": False,
                "allow_null": True,
            },
            "to_bank_account": {
                "required": False,
                "allow_null": True,
            },
        }

    # ---------------------------------------------------------
    # DISPLAY METHODS
    # ---------------------------------------------------------

    def get_from_ledger_name(self, obj):
        return (
            obj.from_ledger.ledger_name
            if obj.from_ledger_id else None
        )

    def get_to_ledger_name(self, obj):
        return (
            obj.to_ledger.ledger_name
            if obj.to_ledger_id else None
        )

    def get_status_label(self, obj):
        return "Cancelled" if obj.is_cancelled else "Posted"

    # ---------------------------------------------------------
    # AMOUNT VALIDATION
    # ---------------------------------------------------------

    def validate_amount(self, value):
        if value is None or value <= Decimal("0.00"):
            raise serializers.ValidationError(
                "Amount must be greater than zero."
            )

        return value

    # ---------------------------------------------------------
    # MAIN VALIDATION
    # ---------------------------------------------------------

    def validate(self, data):

        church = self.context.get("church")

        if not church:
            raise serializers.ValidationError({
                "detail": "Church context is missing."
            })

        if self.instance and self.instance.is_cancelled:
            raise serializers.ValidationError({
                "detail": "Cancelled contra vouchers cannot be edited."
            })

        # Merge existing values for PATCH requests.
        contra_type = data.get(
            "contra_type",
            getattr(self.instance, "contra_type", None),
        )

        from_bank = data.get(
            "from_bank_account",
            getattr(self.instance, "from_bank_account", None),
        )

        to_bank = data.get(
            "to_bank_account",
            getattr(self.instance, "to_bank_account", None),
        )

        amount = data.get(
            "amount",
            getattr(self.instance, "amount", None),
        )

        if not contra_type:
            raise serializers.ValidationError({
                "contra_type": "Contra type is required."
            })

        # -----------------------------------------------------
        # BANK ACCOUNT VALIDATION
        # -----------------------------------------------------

        def resolve_bank_ledger(bank, field_name):

            if not bank:
                raise serializers.ValidationError({
                    field_name: "Select a bank account."
                })

            # Ensure bank belongs to the logged-in church.
            if bank.church_id != church.id:
                raise serializers.ValidationError({
                    field_name: (
                        "This bank account does not belong to your church."
                    )
                })

            if not bank.is_active:
                raise serializers.ValidationError({
                    field_name: "This bank account is inactive."
                })

            # Do not create ledgers during validation.
            if not bank.ledger_id:
                raise serializers.ValidationError({
                    field_name: (
                        f"No ledger is linked to {bank.bank_name}. "
                        "Please configure its bank ledger first."
                    )
                })

            ledger = bank.ledger

            if ledger.church_id != church.id:
                raise serializers.ValidationError({
                    field_name: "Bank ledger belongs to another church."
                })

            if not ledger.status:
                raise serializers.ValidationError({
                    field_name: "The linked bank ledger is inactive."
                })

            if (ledger.ledger_nature or "").upper() != "ASSET":
                raise serializers.ValidationError({
                    field_name: "Bank ledger must have Asset nature."
                })

            return ledger

        # -----------------------------------------------------
        # RESOLVE CASH LEDGER
        # -----------------------------------------------------

        cash_ledger = get_cash_ledger(church)

        if not cash_ledger:
            cash_ledger = AccountLedgerMaster.objects.filter(
                church=church,
                ledger_name__iexact="Cash in Hand",
                status=True,
            ).first()

        if not cash_ledger:
            raise serializers.ValidationError({
                "detail": "Cash in Hand ledger is not configured."
            })

        if cash_ledger.church_id != church.id:
            raise serializers.ValidationError({
                "detail": "Cash ledger belongs to another church."
            })

        if not cash_ledger.status:
            raise serializers.ValidationError({
                "detail": "Cash ledger is inactive."
            })

        if (cash_ledger.ledger_nature or "").upper() != "ASSET":
            raise serializers.ValidationError({
                "detail": "Cash ledger must have Asset nature."
            })

        # -----------------------------------------------------
        # RESOLVE SOURCE AND DESTINATION
        # -----------------------------------------------------

        if contra_type == "CASH_TO_BANK":

            from_ledger = cash_ledger
            to_ledger = resolve_bank_ledger(
                to_bank,
                "to_bank_account",
            )

            from_bank = None

        elif contra_type == "BANK_TO_CASH":

            from_ledger = resolve_bank_ledger(
                from_bank,
                "from_bank_account",
            )

            to_ledger = cash_ledger
            to_bank = None

        elif contra_type == "BANK_TO_BANK":

            from_ledger = resolve_bank_ledger(
                from_bank,
                "from_bank_account",
            )

            to_ledger = resolve_bank_ledger(
                to_bank,
                "to_bank_account",
            )

        else:
            raise serializers.ValidationError({
                "contra_type": "Invalid contra type."
            })

        # -----------------------------------------------------
        # LEDGER SANITY CHECKS
        # -----------------------------------------------------

        if from_ledger.pk == to_ledger.pk:
            raise serializers.ValidationError({
                "to_bank_account": (
                    "Source and destination ledgers must be different."
                )
            })

        if from_ledger.church_id != church.id:
            raise serializers.ValidationError({
                "detail": "Source ledger belongs to another church."
            })

        if to_ledger.church_id != church.id:
            raise serializers.ValidationError({
                "detail": "Destination ledger belongs to another church."
            })

        # Store the resolved values.
        data["contra_type"] = contra_type
        data["from_ledger"] = from_ledger
        data["to_ledger"] = to_ledger
        data["from_bank_account"] = from_bank
        data["to_bank_account"] = to_bank

        # -----------------------------------------------------
        # DECIMAL BALANCE VALIDATION
        # -----------------------------------------------------

        if amount is not None:

            amount = Decimal(str(amount))

            available = Decimal(
                str(from_ledger.get_current_balance())
            )

            # During editing, add back the old voucher amount
            # if the source ledger remains unchanged.
            if (
                self.instance
                and self.instance.from_ledger_id == from_ledger.pk
            ):
                available += Decimal(str(self.instance.amount))

            if amount > available:

                raise serializers.ValidationError({
                    "amount": (
                        f"Insufficient balance in "
                        f"'{from_ledger.ledger_name}'. "
                        f"Available: ₹{available:.2f}, "
                        f"requested: ₹{amount:.2f}."
                    )
                })

        return data

    # ---------------------------------------------------------
    # CREATE
    # ---------------------------------------------------------

    def create(self, validated_data):

        validated_data["church"] = self.context["church"]

        return super().create(validated_data)



class ContraCancelSerializer(serializers.Serializer):
    cancel_reason = serializers.ChoiceField(choices=ContraMaster.CANCEL_REASON_CHOICES)
    cancel_remarks = serializers.CharField(required=True, allow_blank=False)
    acknowledge = serializers.BooleanField()

    def validate_acknowledge(self, value):
        if not value:
            raise serializers.ValidationError(
                "You must acknowledge that this record will remain in the audit history."
            )
        return value


from rest_framework import serializers
from .models import FinancialYear
from django.utils import timezone

class FinancialYearSerializer(serializers.ModelSerializer):
    # Map updated_at to last_updated for the UI
    last_updated = serializers.DateTimeField(source="updated_at", format="%d %b %Y, %I:%M %p", read_only=True)
    
    class Meta:
        model = FinancialYear
        fields = "__all__"
        read_only_fields = ("church", "closed_on", "closed_by", "last_updated")

    def validate(self, data):
        start_date = data.get("start_date", getattr(self.instance, "start_date", None))
        end_date = data.get("end_date", getattr(self.instance, "end_date", None))

        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError({
                "end_date": "End date must be after start date."
            })

        # Prevent overlapping years for the same church
        church = self.context.get("church")
        if church and start_date and end_date:
            overlaps = FinancialYear.objects.filter(
                church=church,
                start_date__lte=end_date,
                end_date__gte=start_date
            )
            if self.instance:
                overlaps = overlaps.exclude(pk=self.instance.pk)
            
            if overlaps.exists():
                raise serializers.ValidationError(
                    "This date range overlaps with an existing financial year."
                )

        return data