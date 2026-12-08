from datetime import date, timedelta
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    UpdateAPIView,
)
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsChurchAuthenticated,IsChurchUser, IsMemberUser
from accounts.utils import create_family_head_user
from registry.services import calculate_new_bill_amount, calculate_prorated_upgrade_amount, generate_folio_number, get_next_subscription_action, handle_member_death
from .models import (
    Baptism,
    Bill,
    Church,
    DeathRegister,
    Designation,
    DheshaKuri,
    Diocese,
    Events,
    Grade,
    Marriage,
    Priest,
    RegisterSetting,
    Relationship,
    TombFee,
    TombType,
    UpgradeRequest,
    Ward,
    Family,
    Member,
    Package,
    Offering,
    VisitorMaster,
    Subscription,
    AccountGroupMaster,
    AccountLedgerMaster,
    PaymentMaster,
    QurbanaReceipts,
    CommitteeMaster,
    LegacyBaptism,
    LegacyMarriage,
    LegacyDeath,
    ReceiptMaster,
    ReceiptLine,
    LedgerEntry,
    ContraMaster,FinancialYear,
)
from .serializers import BaptismSerializer, BillDetailSerializer, BillListSerializer, FinancialYearSerializer, LedgerEntrySerializer,RegisterSettingCreateSerializer, ChurchDetailSerializer,MemberDetailSerializer, ChurchListSerializer, DeathRegisterSerializer, DesignationSerializer, DheshaKuriSerializer, DioceseSerializer, EventSerializer, FamilyHeadCreateSerializer, FamilyHeadUpdateSerializer, FamilyMemberSerializer, GradeSerializer, InactiveMemberSerializer, MarriageCertificateSerializer, MarriageSerializer, MemberProfileSerializer, MobileFamilyBaptismSerializer, MobileFamilyDetailSerializer, MobileFamilyListSerializer, MobileFamilyMemberSerializer,  PriestNameSerializer,PriestSerializer, RegisterSettingSerializer, RelationshipSerializer, SubscriptionExpirySerializer, TombFeeSerializer, TombTypeSerializer, UpgradeSerializer,  WardSerializer, FamilySerializer, MemberSerializer,PackageSerializer, WardWithFamilyCountSerializer, OfferingSerializer, VisitorMasterSerializer, SubscriptionSerializer, AccountGroupMasterSerializer, AccountLedgerMasterSerializer, PaymentMasterSerializer, QurbanaReceiptsSerializer, CommitteeMasterSerializer, MemberDirectorySerializer, LegacyBaptismSerializer, LegacyMarriageSerializer, LegacyDeathSerializer, LegacyBaptismListSerializer, LegacyMarriageListSerializer, LegacyDeathListSerializer,ReceiptMasterSerializer, ReceiptMasterListSerializer, ReceiptCancelSerializer, ContraMasterSerializer
from rest_framework.generics import ListAPIView
from .models import ChurchSubscription
from .serializers import SubscribeSerializer,UpgradeRequestSerializer
from rest_framework.views import APIView
from django.db import transaction
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from django.db.models import Count,Sum
from django.db.models import Q,F
from registry.services import generate_register_number
from rest_framework.exceptions import NotFound
from django.db import transaction, IntegrityError
from django.db import transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsAdminUser
from registry.models import Diocese
from registry.serializers import (
    DioceseSerializer,
    DioceseListSerializer,
    DioceseCreateUpdateSerializer
)
from django.shortcuts import get_object_or_404
import logging

logger = logging.getLogger(__name__)

class DioceseListCreateAPIView(APIView):
    """
    API View to list all dioceses and create new diocese
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        """Get all active dioceses"""
        try:
            dioceses = Diocese.objects.filter(is_active=True).order_by('name')
            serializer = DioceseListSerializer(dioceses, many=True)
            return Response({
                "status": "success",
                "count": dioceses.count(),
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error fetching dioceses: {str(e)}")
            return Response({
                "status": "error",
                "message": "Failed to fetch dioceses"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        """Create a new diocese"""
        try:
            serializer = DioceseCreateUpdateSerializer(data=request.data)
            
            if not serializer.is_valid():
                return Response({
                    "status": "error",
                    "errors": serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Save the diocese
            diocese = serializer.save()
            
            # Return the created diocese details
            detail_serializer = DioceseSerializer(diocese)
            return Response({
                "status": "success",
                "message": "Diocese created successfully",
                "data": detail_serializer.data
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"Error creating diocese: {str(e)}")
            return Response({
                "status": "error",
                "message": "Failed to create diocese"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DioceseDetailAPIView(APIView):
    """
    API View to get, update, and delete a specific diocese
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request, pk):
        """Get a specific diocese by ID"""
        try:
            diocese = get_object_or_404(Diocese, pk=pk)
            serializer = DioceseSerializer(diocese)
            return Response({
                "status": "success",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error fetching diocese {pk}: {str(e)}")
            return Response({
                "status": "error",
                "message": "Diocese not found or error occurred"
            }, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        """Update a specific diocese"""
        try:
            diocese = get_object_or_404(Diocese, pk=pk)
            serializer = DioceseCreateUpdateSerializer(diocese, data=request.data, partial=False)
            
            if not serializer.is_valid():
                return Response({
                    "status": "error",
                    "errors": serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Update the diocese
            updated_diocese = serializer.save()
            detail_serializer = DioceseSerializer(updated_diocese)
            
            return Response({
                "status": "success",
                "message": "Diocese updated successfully",
                "data": detail_serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error updating diocese {pk}: {str(e)}")
            return Response({
                "status": "error",
                "message": "Failed to update diocese"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def patch(self, request, pk):
        """Partially update a specific diocese"""
        try:
            diocese = get_object_or_404(Diocese, pk=pk)
            serializer = DioceseCreateUpdateSerializer(diocese, data=request.data, partial=True)
            
            if not serializer.is_valid():
                return Response({
                    "status": "error",
                    "errors": serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Update the diocese
            updated_diocese = serializer.save()
            detail_serializer = DioceseSerializer(updated_diocese)
            
            return Response({
                "status": "success",
                "message": "Diocese updated successfully",
                "data": detail_serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error partially updating diocese {pk}: {str(e)}")
            return Response({
                "status": "error",
                "message": "Failed to update diocese"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, pk):
        """Soft delete a specific diocese (set is_active=False)"""
        try:
            diocese = get_object_or_404(Diocese, pk=pk)
            
            # Check if diocese has churches
            church_count = diocese.churches.filter(is_deleted=False).count()
            if church_count > 0:
                return Response({
                    "status": "error",
                    "message": f"Cannot deactivate diocese because it has {church_count} active churches. Please reassign or deactivate churches first."
                }, status=status.HTTP_400_BAD_REQUEST)
            
            diocese.is_active = False
            diocese.save()
            
            return Response({
                "status": "success",
                "message": f"Diocese '{diocese.name}' deactivated successfully"
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error deleting diocese {pk}: {str(e)}")
            return Response({
                "status": "error",
                "message": "Failed to deactivate diocese"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class ChurchContextMixin:

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def get_queryset(self):
        if not hasattr(self.model, "church"):
            raise Exception(
                f"{self.model.__name__} must have a church field."
            )

        return self.model.objects.filter(
            church=self.request.user.church
        )


class ChurchList(ListAPIView):
    permission_classes=[IsAuthenticated]
    serializer_class = ChurchListSerializer
    queryset = Church.objects.all().order_by("-created_at")

from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

class MyChurchAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        church = request.user.church
        serializer = ChurchDetailSerializer(church, context={"request": request})
        return Response(serializer.data)

    def patch(self, request):
        church = request.user.church
        serializer = ChurchDetailSerializer(
            church, data=request.data, partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)



class WardListCreateAPIView(ChurchContextMixin,ListCreateAPIView):
    model = Ward
    serializer_class = WardSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]


class WardDetailAPIView(ChurchContextMixin,RetrieveUpdateDestroyAPIView):
    model = Ward
    serializer_class = WardSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

class FamilyListCreateAPIView(ChurchContextMixin,ListCreateAPIView):
    model = Family
    serializer_class = FamilySerializer
    permission_classes = [IsAuthenticated, IsChurchUser]
    
class RelationshipListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = RelationshipSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = getattr(self.request.user, "church", None)
        if not church:
            return Relationship.objects.none()
        return Relationship.objects.filter(church=church).order_by("name")

    def perform_create(self, serializer):
        church = getattr(self.request.user, "church", None)
        if not church:
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                {"detail": "Your user is not associated with a church."}
            )
        serializer.save(church=church)


class RelationshipDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = RelationshipSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = getattr(self.request.user, "church", None)

        if not church:
            return Relationship.objects.none()

        return Relationship.objects.filter(church=church)

    # ========================================================
    # BLOCK UPDATE ON RESERVED
    # ========================================================

    def perform_update(self, serializer):
        if serializer.instance.reserved:
            raise ValidationError(
                "This is a system default relationship and cannot be edited."
            )
        serializer.save()

    # ========================================================
    # BLOCK DELETE ON RESERVED
    # ========================================================

    def perform_destroy(self, instance):
        if instance.reserved:
            raise ValidationError(
                "This is a system default relationship and cannot be deleted."
            )
        instance.delete()

    

class GradeListCreateview(ChurchContextMixin,ListCreateAPIView):
    model=Grade
    serializer_class=GradeSerializer
    permission_classes=[IsAuthenticated,IsChurchUser]

class GradeDetailview(ChurchContextMixin,RetrieveUpdateDestroyAPIView):
    model=Grade
    serializer_class=GradeSerializer
    permission_classes=[IsAuthenticated,IsChurchUser]




class FamilyDetailAPIView(
    ChurchContextMixin,
    RetrieveUpdateDestroyAPIView
):
    model = Family
    serializer_class = FamilySerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def destroy(self, request, *args, **kwargs):
        family = self.get_object()

        members = family.members.filter(is_active=True)

        # âŒ More than one member â†’ block delete
        if members.count() > 1:
            return Response(
                {
                    "detail": (
                        "Family cannot be deleted because "
                        "it has more than one active member."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # âŒ Single member but not head â†’ block delete
        if members.exists() and not members.first().is_family_head:
            return Response(
                {
                    "detail": (
                        "Family cannot be deleted because "
                        "the remaining member is not the family head."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # âœ… Safe to delete
        return super().destroy(request, *args, **kwargs)

# registry/views.py - Update FamilyHeadCreateAPIView

from rest_framework.parsers import MultiPartParser, FormParser
from django.db import transaction


class FamilyHeadCreateAPIView(APIView):
    permission_classes = [
        IsAuthenticated,
        IsChurchUser,
    ]
    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request):
        church = request.user.church

        # -----------------------------------------------------
        # LOCK the subscription row so two parallel creates
        # cannot both pass the capacity check.
        # -----------------------------------------------------
        from .models import ChurchSubscription

        ChurchSubscription.objects.select_for_update().filter(
            church=church
        ).first()

        # -----------------------------------------------------
        # SUBSCRIPTION CAPACITY CHECK
        # -----------------------------------------------------
        from .services import can_add_member

        allowed, message, info = can_add_member(church)
        if not allowed:
            return Response(
                {"detail": message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = FamilyHeadCreateSerializer(
            data=request.data,
            context={
                "church": church,
                "request": request,
            },
        )

        serializer.is_valid(raise_exception=True)
        head = serializer.save()

        return Response(
            {
                "message": "Family head created successfully.",
                "member_id": head.id,
                "family_id": head.family_id,
                "register_number": head.register_number,
                "folio_number": head.folio_number,
                "capacity": info,
            },
            status=status.HTTP_201_CREATED,
        )


class MemberListCreateAPIView(ChurchContextMixin, ListCreateAPIView):
    model = Member
    serializer_class = MemberSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)




class MemberDetailAPIView(
    ChurchContextMixin,
    RetrieveUpdateDestroyAPIView
):
    model = Member
    serializer_class = MemberSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def perform_update(self, serializer):
        instance = self.get_object()
        validated_data = serializer.validated_data

        # ðŸ”¥ Prevent promoting to head here
        if (
            "is_family_head" in validated_data
            and validated_data["is_family_head"] is True
            and not instance.is_family_head
        ):
            raise ValidationError(
                "Use family head API to promote a member to head."
            )

        # ðŸ”¥ If member is NOT head â†’ block ward & image
        if not instance.is_family_head:
            if "ward" in validated_data:
                raise ValidationError({
                    "ward": "Only family head can have ward."
                })

            if "family_image" in validated_data:
                raise ValidationError({
                    "family_image": "Only family head can have family image."
                })

        serializer.save()

    def destroy(self, request, *args, **kwargs):
        member = self.get_object()

        # ðŸ”¥ Prevent deleting head if dependents exist in SAME HOUSE
        if member.is_family_head:
            other_members = Member.objects.filter(
                family=member.family,
                house_name=member.house_name,
                house_sequence=member.house_sequence,  # ðŸ”¥ FIX: Include house_sequence
                is_active=True
            ).exclude(pk=member.pk)

            if other_members.exists():
                return Response(
                    {
                        "detail": (
                            f"Cannot delete family head while "
                            f"{other_members.count()} dependents exist in this house."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        return super().destroy(request, *args, **kwargs)


# registry/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db import transaction
from django.shortcuts import get_object_or_404
from .models import Package, ChurchSubscription, Bill
from .serializers import SubscribeSerializer, PackageSerializer

def get_upgrade_baseline(subscription):
    """
    Capacity a target package must strictly exceed to count as an upgrade.
    Uses the largest of: purchased package limit, locked capacity,
    and the effective (custom) capacity.
    """
    return max(
        subscription.locked_capacity or 0,
        subscription.package.member_limit or 0,
        subscription.get_capacity() or 0,
    )


# ------------------------------------------------------------
# 1. PACKAGE LIST (only real upgrades, never the current plan)
# ------------------------------------------------------------
class PackageListAPIView(ListAPIView):
    permission_classes = [IsAuthenticated, IsChurchAuthenticated]
    serializer_class = PackageSerializer

    def get_queryset(self):
        church = self.request.user.church
        qs = Package.objects.filter(is_active=True)

        subscription = getattr(church, "subscription", None)

        if subscription:
            # Expired â†’ must renew, not upgrade
            if subscription.is_expired():
                return Package.objects.none()

            qs = qs.exclude(id=subscription.package_id).filter(
                member_limit__gt=get_upgrade_baseline(subscription)
            )

        return qs.order_by("member_limit")


class SubscribeAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchAuthenticated]

    @transaction.atomic
    def post(self, request):
        church = request.user.church

        if hasattr(church, "subscription"):
            return Response(
                {"detail": "Subscription already exists"},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = SubscribeSerializer(
            data=request.data,
            context={"church": church}
        )
        serializer.is_valid(raise_exception=True)

        package = serializer.validated_data["package"]
        billing_cycle = serializer.validated_data.get("billing_cycle")
        capacity = serializer.validated_data.get("capacity")

        duration_months = 12 if billing_cycle == "YEARLY" else 1

        if capacity:
            resolved_capacity = capacity
        else:
            resolved_capacity = package.member_limit

        subscription = ChurchSubscription.objects.create(
            church=church,
            package=package,
            billing_cycle=billing_cycle,
            duration_months=duration_months,
            custom_capacity=capacity if capacity else None,
            payment_status="UNPAID",
            is_active=False,
        )

        amount = subscription.get_total_price()

        bill = Bill.objects.create(
            church=church,
            subscription=subscription,
            bill_type="NEW",
            billing_cycle=billing_cycle,
            duration_months=duration_months,
            amount=amount,
            breakdown={
                "items": [{
                    "type": "NEW",
                    "calculation": (
                        f"{resolved_capacity} Ã— {subscription.get_rate()}"
                    ),
                    "total": float(amount),
                }],
                "grand_total": float(amount),
                "credit_generated": 0,
                "apply": {
                    "package_id": package.id,
                    "billing_cycle": billing_cycle,
                    "duration_months": duration_months,
                    "custom_capacity": capacity,
                }
            }
        )

        return Response(
            {
                "detail": "Subscription created. Awaiting payment.",
                "bill_id": bill.id,
                "amount": bill.amount,
            },
            status=status.HTTP_201_CREATED
        )




class UpgradeAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    @transaction.atomic
    def post(self, request):
        church = request.user.church

        # -------------------------------------------------
        # LOCK SUBSCRIPTION
        # -------------------------------------------------
        subscription = (
            ChurchSubscription.objects
            .select_for_update()
            .select_related("package")
            .filter(church=church)
            .first()
        )

        if not subscription or not subscription.is_active:
            return Response(
                {"detail": "No active subscription."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if subscription.is_expired():
            return Response(
                {
                    "detail": (
                        "Your subscription has expired. "
                        "Please renew before upgrading."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # CHECK PENDING BILLS
        # -------------------------------------------------
        if Bill.objects.filter(
            subscription=subscription,
            status="UNPAID",
        ).exists():
            return Response(
                {"detail": "Please clear pending bills first."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # INPUT VALIDATION
        # -------------------------------------------------
        package_id = request.data.get("package_id")
        billing_cycle = str(
            request.data.get("billing_cycle", "")
        ).strip().upper()

        capacity_input = request.data.get("capacity")

        if not package_id or not billing_cycle:
            return Response(
                {
                    "detail": (
                        "package_id and billing_cycle are required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if billing_cycle not in ("MONTHLY", "YEARLY"):
            return Response(
                {"detail": "Invalid billing cycle."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # TARGET PACKAGE
        # -------------------------------------------------
        try:
            target_package = Package.objects.get(
                pk=package_id,
                is_active=True,
            )
        except (
            Package.DoesNotExist,
            ValueError,
            TypeError,
        ):
            return Response(
                {"detail": "Selected package is unavailable."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if target_package.member_limit is None:
            return Response(
                {
                    "detail": (
                        "Selected package has no member limit."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if target_package.id == subscription.package_id:
            return Response(
                {"detail": "You are already on this package."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # CURRENT CAPACITY
        # -------------------------------------------------
        baseline = get_upgrade_baseline(subscription)

        if target_package.member_limit <= baseline:
            return Response(
                {
                    "detail": (
                        "Target package must have a higher "
                        "member capacity than your current package."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # CUSTOM CAPACITY
        # -------------------------------------------------
        if capacity_input not in (None, ""):
            if isinstance(capacity_input, bool):
                return Response(
                    {"detail": "Invalid member capacity."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                capacity = int(capacity_input)
            except (ValueError, TypeError):
                return Response(
                    {"detail": "Invalid member capacity."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            capacity = target_package.member_limit

        if capacity <= baseline:
            return Response(
                {
                    "detail": (
                        "Requested capacity must exceed "
                        "your current subscription capacity."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if capacity > target_package.member_limit:
            return Response(
                {
                    "detail": (
                        "Requested capacity exceeds the "
                        "target package limit."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------
        # SERVER-SIDE PRORATED QUOTE
        # -------------------------------------------------
        result = calculate_prorated_upgrade_amount(
            subscription=subscription,
            target_package=target_package,
            target_billing_cycle=billing_cycle,
            target_capacity=capacity,
        )

        if result["amount"] <= 0:
            return Response(
                {"detail": "No payable upgrade amount."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        new_duration = (
            12 if billing_cycle == "YEARLY" else 1
        )

        # -------------------------------------------------
        # CREATE UNPAID UPGRADE BILL
        # -------------------------------------------------
        bill_breakdown = {
            "items": [
                result["breakdown"]
            ],
            "grand_total": float(result["amount"]),
            "credit_generated": float(result["credit"]),

            "quote": {
                "amount": float(result["amount"]),
                "credit": float(result["credit"]),
                "breakdown": result["breakdown"],
            },

            "package_name": target_package.name,
            "source": "CHURCH_SELF_SERVICE_UPGRADE",

            "apply": {
                "package_id": target_package.id,
                "billing_cycle": billing_cycle,
                "duration_months": new_duration,
                "custom_capacity": (
                    capacity
                    if capacity != target_package.member_limit
                    else None
                ),
            },
        }

        bill = Bill.objects.create(
            church=church,
            subscription=subscription,
            bill_type="UPGRADE",
            billing_cycle=billing_cycle,
            duration_months=new_duration,
            amount=result["amount"],
            status="UNPAID",
            breakdown=bill_breakdown,
        )

        # -------------------------------------------------
        # RESPONSE
        # -------------------------------------------------
        return Response(
            {
                "detail": "Upgrade bill generated successfully.",
                "bill_id": bill.id,
                "amount": float(bill.amount),
                "payment_status": bill.status,
                "package_name": target_package.name,
                "billing_cycle": billing_cycle,
                "capacity": capacity,
                "credit_generated": float(result["credit"]),
            },
            status=status.HTTP_201_CREATED,
        )

    
class ChurchDashboardAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchAuthenticated]

    def get(self, request):
        try:
            church = request.user.church

            if not church:
                return Response(
                    {
                        "detail": "No church is associated with this account."
                    },
                    status=400
                )

            # =========================================================
            # CHURCH LOGO
            # =========================================================

            logo_url = None

            if church.logo:
                try:
                    logo_url = request.build_absolute_uri(
                        church.logo.url
                    )
                except Exception:
                    logo_url = None

            # =========================================================
            # CHURCH DATA
            # =========================================================

            church_data = {
                "id": church.id,
                "name": church.name,
                "code": getattr(church, "code", None),

                "city": getattr(church, "city", None),
                "state": getattr(church, "state", None),               # âœ… ADDED
                "postal_code": getattr(church, "postal_code", None),   # âœ… ADDED
                "address_line1": getattr(church, "address_line1", None), # âœ… ADDED

                "diocese": (
                    church.diocese.name
                    if getattr(church, "diocese", None)
                    else None
                ),

                "email": getattr(church, "email", None),

                "phone": getattr(
                    church,
                    "phone_number",
                    None
                ),

                "phone_number": getattr(
                    church,
                    "phone_number",
                    None
                ),

                "is_active": getattr(
                    church,
                    "is_active",
                    True
                ),

                # IMPORTANT
                "logo": logo_url,
                "logo_url": logo_url,

                "created_at": getattr(
                    church,
                    "created_at",
                    None
                ),

                # Optional fields
                "established_year": getattr(
                    church,
                    "established_year",
                    None
                ),

                "registration_number": getattr(
                    church,
                    "registration_number",
                    None
                ),

                "financial_year": getattr(
                    church,
                    "financial_year",
                    None
                ),

                "currency": getattr(
                    church,
                    "currency",
                    None
                ),

                "timezone": getattr(
                    church,
                    "timezone",
                    None
                ),

                "address": getattr(
                    church,
                    "address",
                    None
                ),

                "full_address": getattr(
                    church,
                    "full_address",
                    None
                ),
            }

            # =========================================================
            # SUBSCRIPTION
            # =========================================================

            subscription = getattr(
                church,
                "subscription",
                None
            )

            if subscription:

                package = subscription.package

                subscription_data = {
                    "package": package.name if package else None,
                    "package_name": package.name if package else None,
                    "package_id": package.id if package else None,          # NEW
                    "package_code": package.code if package else None,
                    "member_limit": package.member_limit if package else 0,
                    "billing_cycle": subscription.get_billing_cycle_display(),
                    "start_date": subscription.start_date,
                    "end_date": subscription.end_date,
                    "renewal_date": subscription.end_date,
                    "payment_status": subscription.payment_status,
                    "is_active": subscription.is_active,
                    "is_expired": subscription.is_expired(),                 # NEW
                    "status": subscription.get_status(),                     # NEW
                    "capacity": subscription.get_capacity(),
                    "allowed_limit": subscription.get_capacity(),
                    "days_remaining": subscription.get_remaining_days(),
                }

                allowed_limit = (
                    subscription.get_capacity()
                )

            else:

                subscription_data = None
                allowed_limit = None

            # =========================================================
            # MEMBER COUNT
            # =========================================================

            # Active family heads
            current_count = church.members.filter(
                is_active=True,
                expired=False,
                is_family_head=True
            ).count()

            # All active individuals
            total_individuals = church.members.filter(
                is_active=True,
                expired=False
            ).count()

            # =========================================================
            # MEMBER DATA
            # =========================================================

            members_data = {
                "current_count": current_count,

                "active_count": current_count,

                "total_individuals": total_individuals,

                "total_families": current_count,

                "allowed_limit": allowed_limit,

                "remaining": (
                    allowed_limit - current_count
                    if allowed_limit is not None
                    else None
                ),
            }

            # =========================================================
            # UPGRADE REQUIRED
            # =========================================================

            upgrade_required = bool(
                subscription
                and allowed_limit is not None
                and current_count > allowed_limit
            )

            # =========================================================
            # RESPONSE
            # =========================================================

            response_data = {
                "church": church_data,
                "subscription": subscription_data,
                "members": members_data,
                "upgrade_required": upgrade_required,
            }

            return Response(response_data)

        except Exception as e:

            import traceback
            traceback.print_exc()

            return Response(
                {
                    "detail": "Unable to load church dashboard.",
                    "error": str(e)
                },
                status=500
            )
        
#member
class MemberProfileAPIView(APIView):
    permission_classes = [IsAuthenticated, IsMemberUser]

    def get(self, request):
        member = request.user.member
        serializer = MemberProfileSerializer(member)
        return Response(serializer.data)
    
#Bill
class ChurchBillListAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church

        bills = (
            Bill.objects
            .filter(church=church)
            .select_related("subscription", "subscription__package")
            .order_by("-created_at")
        )

        # Optional filter
        bill_status = request.query_params.get("status")
        if bill_status in ["PAID", "UNPAID"]:
            bills = bills.filter(status=bill_status)

        serializer = BillListSerializer(bills, many=True)

        return Response(
            {
                "count": bills.count(),
                "results": serializer.data,
            },
            status=status.HTTP_200_OK
        )
    
class ChurchBillDetailAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request, pk):
        church = request.user.church

        bill = get_object_or_404(
            Bill.objects.select_related(
                "church",
                "subscription",
                "subscription__package",
            ),
            pk=pk,
            church=church,  # ðŸ”’ critical security check
        )

        serializer = BillDetailSerializer(bill)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
    
#expire
class SubscriptionExpiryAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church
        subscription = getattr(church, "subscription", None)

        if not subscription or not subscription.end_date:
            return Response(
                {"detail": "No active subscription"},
                status=status.HTTP_404_NOT_FOUND
            )

        today = date.today()
        days_remaining = (subscription.end_date - today).days

        if days_remaining < 0:
            expiry_status = "EXPIRED"
        elif days_remaining <= 7:
            expiry_status = "EXPIRING_SOON"
        else:
            expiry_status = "ACTIVE"

        data = {
            "package": subscription.package.name,
            "billing_cycle": subscription.billing_cycle,
            "start_date": subscription.start_date,
            "end_date": subscription.end_date,
            "days_remaining": max(days_remaining, 0),
            "status": expiry_status,
        }

        serializer = SubscriptionExpirySerializer(data)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UpgradeRequestAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request):
        church = request.user.church
        subscription = getattr(church, "subscription", None)

        if not subscription or not subscription.is_active:
            return Response({"detail": "No active subscription"}, status=400)

        if subscription.is_expired():
            return Response(
                {"detail": "Your current subscription has expired. Please renew to upgrade."},
                status=400,
            )

        package_id = request.data.get("package_id")
        if not package_id:
            return Response({"detail": "package_id is required"}, status=400)

        try:
            requested_package = Package.objects.get(id=package_id, is_active=True)
        except Package.DoesNotExist:
            return Response({"detail": "Package not found"}, status=404)

        # Cannot enquire about the plan already held
        if requested_package.id == subscription.package_id:
            return Response(
                {"detail": "You are already on this package."},
                status=400,
            )

        if get_upgrade_baseline(subscription) >= requested_package.member_limit:
            return Response(
                {"detail": "Target package must be larger than current."},
                status=400,
            )

        billing_cycle = str(
            request.data.get("billing_cycle")
            or subscription.billing_cycle
            or "YEARLY"
        ).strip().upper()

        if billing_cycle not in ("MONTHLY", "YEARLY"):
            return Response(
                {"detail": "Invalid billing cycle. Choose MONTHLY or YEARLY."},
                status=400,
            )

        UpgradeRequest.objects.create(
            church=church,
            current_package=subscription.package,
            requested_package=requested_package,
            requested_capacity=request.data.get("expected_members") or None,
            contact_person=request.data.get("contact_person", ""),
            mobile=request.data.get("mobile", ""),
            email=request.data.get("email", ""),
            preferred_contact=request.data.get("preferred_contact", ""),
            preferred_date=request.data.get("preferred_date") or None,
            reason=request.data.get("requirements", ""),
            requested_billing_cycle=billing_cycle,
            status="PENDING",
        )

        return Response(
            {"detail": "Upgrade enquiry sent successfully. Admin will contact you."},
            status=201,
        )

#change family head
class ChangeFamilyHeadAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    @transaction.atomic
    def post(self, request):
        family_id = request.data.get("family_id")
        new_head_id = request.data.get("member_id")

        if not family_id or not new_head_id:
            return Response(
                {"detail": "family_id and member_id are required"},
                status=400
            )

        church = request.user.church

        family = get_object_or_404(
            Family,
            id=family_id,
            church=church
        )

        new_head = get_object_or_404(
            Member,
            id=new_head_id,
            family=family,
            church=church,
            expired=False,
            is_active=True
        )

        # Remove existing head
        family.members.filter(
            is_family_head=True
        ).update(is_family_head=False)

        # Set new head
        new_head.is_family_head = True
        new_head.save(update_fields=["is_family_head"])

        return Response(
            {"detail": "Family head updated successfully"},
            status=200
        )   
#baptism
class BaptismAPIView(APIView):
    permission_classes = [IsChurchUser]

    def get(self, request):
        """
        List baptisms with optional category filter
        ?category=PARISH | OTHER
        """
        category = request.query_params.get("category")

        baptisms = Baptism.objects.filter(
            church=request.user.church
        )

        if category:
            category = category.upper()
            if category not in ["PARISH", "OTHER"]:
                return Response(
                    {"detail": "Invalid category. Use PARISH or OTHER."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            baptisms = baptisms.filter(baptism_category=category)

        baptisms = baptisms.select_related(
            "family",
            "main_member",
            "relation_with_main_member",
            "member"
        ).order_by("-created_at")

        serializer = BaptismSerializer(baptisms, many=True)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )



    def post(self, request):
        data = request.data.copy()
        data["church"] = request.user.church.id

        serializer = BaptismSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            baptism = serializer.save(
            church=request.user.church
             )

            member=None
            # AUTO CREATE MEMBER ONLY FOR PARISH
            if (
                baptism.baptism_category == "PARISH"
                and baptism.member is None
            ):
                main_member = baptism.main_member

                # ðŸ”¥ STRICT VALIDATION
                if not main_member.is_family_head:
                    raise ValidationError(
                    "Main member must be a family head."
                    )

                if main_member.family != baptism.family:
                    raise ValidationError(
                        "Main member does not belong to selected family."
                )

                member = Member.objects.create(
                    church=baptism.church,
                    family=baptism.family,
                    house_name=main_member.house_name,  # âœ… CRITICAL
                    ward=main_member.ward,              # âœ… CRITICAL
                    name=baptism.name,
                    baptismal_name=baptism.baptismal_name,
                    gender=baptism.gender,
                    dob=baptism.dob,
                    address=baptism.address,
                    relationship=baptism.relation_with_main_member,
                    father_name=baptism.father_name,
                    mother_name=baptism.mother_name,
                    date_of_baptism=baptism.date_of_baptism,
                    parish_of_baptism=baptism.parish_of_baptism,
                    is_family_head=False,
                    is_active=True
                )

            if member:
                baptism.member = member
                baptism.save(update_fields=["member"])

        return Response(
            BaptismSerializer(baptism).data,
            status=status.HTTP_201_CREATED
        )




class BaptismDetailAPIView(APIView):
    permission_classes = [IsChurchUser]

    def get_object(self, request, pk):
        return get_object_or_404(
            Baptism.objects.select_related(
                "church",
                "family",
                "main_member",
                "relation_with_main_member",
                "member",
            ),
            pk=pk,
            church=request.user.church,
        )

    # ==========================================================
    # GET
    # ==========================================================

    def get(self, request, pk):
        baptism = self.get_object(request, pk)

        serializer = BaptismSerializer(
            baptism,
            context={"request": request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # ==========================================================
    # PUT
    # ==========================================================

    def put(self, request, pk):
        baptism = self.get_object(request, pk)

        serializer = BaptismSerializer(
            baptism,
            data=request.data,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # ==========================================================
    # PATCH
    # ==========================================================

    def patch(self, request, pk):
        baptism = self.get_object(request, pk)

        serializer = BaptismSerializer(
            baptism,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # ==========================================================
    # DELETE
    # ==========================================================

    def delete(self, request, pk):
        baptism = self.get_object(request, pk)

        if baptism.member:
            return Response(
                {
                    "detail": (
                        "This baptism record cannot be deleted "
                        "because a member has already been created "
                        "from this baptism."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        baptism.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )


class BaptismCertificateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        # ðŸ”’ Ensure logged-in user is a family head
        member = getattr(request.user, "member", None)

        if not member or not member.is_family_head:
            return Response(
                {"detail": "Only family head can access certificates."},
                status=status.HTTP_403_FORBIDDEN
            )

        # ðŸ”’ Fetch baptism only inside same family + house
        baptism = get_object_or_404(
            Baptism.objects.select_related(
                "church",
                "family",
                "main_member",
                "relation_with_main_member",
                "member",
            ),
            pk=pk,
            baptism_category="PARISH",
            family=member.family,
            member__house_name=member.house_name,
            member__is_active=True,
            member__expired=False,
        )

        baptism_member = baptism.member
        main_member = baptism.main_member

        data = {
            "certificate_type": "PARISH",

            # -------------------------
            # CHURCH INFO
            # -------------------------
            "church": {
                "name": baptism.church.name,
                "address": baptism.church.address,
                "city": baptism.church.city,
                "email": baptism.church.email,
                "phone": baptism.church.phone_number,
            },

            # -------------------------
            # BAPTISM DETAILS
            # -------------------------
            "register_number": baptism.register_number,
            "date_of_baptism": baptism.date_of_baptism,
            "parish_of_baptism": baptism.parish_of_baptism,
            "panchayath": baptism.panchayath,
            "priest_name": baptism.priest_name,

            # -------------------------
            # PERSON DETAILS
            # -------------------------
            "name": baptism.name,
            "baptismal_name": baptism.baptismal_name,
            "gender": baptism.gender,
            "date_of_birth": baptism.dob,
            "place_of_birth": baptism.place_of_birth,
            "address": baptism.address,

            # -------------------------
            # PARENTS
            # -------------------------
            "father_name": baptism.father_name,
            "mother_name": baptism.mother_name,

            # -------------------------
            # GODPARENTS
            # -------------------------
            "god_father": baptism.god_father,
            "god_mother": baptism.god_mother,

            # -------------------------
            # PARISH DETAILS
            # -------------------------
            "parish_member_details": {
                "family_name": member.family.family_name,
                "house_name": member.house_name,
                "main_member_name": (
                    main_member.name if main_member else None
                ),
                "relationship": (
                    baptism.relation_with_main_member.name
                    if baptism.relation_with_main_member
                    else None
                ),
                "member_id": (
                    str(baptism_member.id) if baptism_member else None
                ),
            },
        }

        return Response(data, status=status.HTTP_200_OK)
#baptims certificate for church
class ChurchBaptismCertificateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request, pk):

        baptism = get_object_or_404(
            Baptism.objects.select_related(
                "church",
                "family",
                "main_member",
                "relation_with_main_member",
                "member",
            ),
            pk=pk,
            church=request.user.church
        )

        baptism_member = baptism.member
        main_member = baptism.main_member

        data = {
            "certificate_type": baptism.baptism_category,

            # -------------------------
            # CHURCH INFO
            # -------------------------
            "church": {
                "name": baptism.church.name,
                "address": baptism.church.address,
                "city": baptism.church.city,
                "email": baptism.church.email,
                "phone": baptism.church.phone_number,
            },

            # -------------------------
            # BAPTISM DETAILS
            # -------------------------
            "register_number": baptism.register_number,
            "date_of_baptism": baptism.date_of_baptism,
            "parish_of_baptism": baptism.parish_of_baptism,
            "panchayath": baptism.panchayath,
            "priest_name": baptism.priest_name,

            # -------------------------
            # PERSON DETAILS
            # -------------------------
            "name": baptism.name,
            "baptismal_name": baptism.baptismal_name,
            "gender": baptism.gender,
            "date_of_birth": baptism.dob,
            "place_of_birth": baptism.place_of_birth,
            "address": baptism.address,

            # -------------------------
            # PARENTS
            # -------------------------
            "father_name": baptism.father_name,
            "mother_name": baptism.mother_name,

            # -------------------------
            # GODPARENTS
            # -------------------------
            "god_father": baptism.god_father,
            "god_mother": baptism.god_mother,

            # -------------------------
            # PARISH DETAILS
            # -------------------------
            "parish_member_details": {
                "family_name": (
                    baptism.family.family_name if baptism.family else None
                ),
                "house_name": (
                    baptism_member.house_name if baptism_member else None
                ),
                "main_member_name": (
                    main_member.name if main_member else None
                ),
                "relationship": (
                    baptism.relation_with_main_member.name
                    if baptism.relation_with_main_member else None
                ),
                "member_id": (
                    str(baptism_member.id) if baptism_member else None
                ),
            },
        }

        return Response(data, status=status.HTTP_200_OK)



class FamilyMembersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, family_id, house_name):
        family = get_object_or_404(
            Family,
            id=family_id,
            church=request.user.church
        )

        # ðŸ”¥ Option 1: Show ONLY the family head
        members = Member.objects.filter(
            family=family,
            house_name=house_name,
            is_active=True,
            expired=False,
            is_family_head=True  # ðŸ”¥ Only heads
        ).order_by("name")

        # ðŸ”¥ Option 2: Show head first, then dependents (if you want both)
        # members = Member.objects.filter(
        #     family=family,
        #     house_name=house_name,
        #     is_active=True,
        #     expired=False
        # ).order_by("-is_family_head", "name")

        serializer = FamilyMemberSerializer(
            members,
            many=True,
            context={"request": request}
        )

        return Response(serializer.data, status=status.HTTP_200_OK)



#mobile directory apis
class WardListWithFamilyCountAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        wards = Ward.objects.filter(
            church=request.user.church
        ).annotate(
            family_count=Count(
                "members",
                filter=Q(
                    members__is_family_head=True,
                    members__is_active=True,
                    members__expired=False
                )
            )
        ).order_by("ward_name")

        serializer = WardWithFamilyCountSerializer(wards, many=True)
        return Response(serializer.data)

    
class WardFamiliesMobileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, ward_id):
        ward = get_object_or_404(
            Ward,
            id=ward_id,
            church=request.user.church
        )

        heads = (
            Member.objects
            .filter(
                ward=ward,
                is_family_head=True,
                is_active=True,
                expired=False
            )
            .annotate(
                member_count=Count(
                    "family__members",
                    filter=Q(
                        family__members__house_name=F("house_name"),
                        family__members__is_active=True,
                        family__members__expired=False
                    )
                )
            )
            .order_by("family__family_name")
        )

        serializer = MobileFamilyListSerializer(
            heads,
            many=True,
            context={"request": request}
        )

        return Response({
            "total_families": heads.count(),
            "total_members": sum([h.member_count for h in heads]),
            "families": serializer.data
        })

    
class FamilyDetailMobileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, family_id, house_name):
        family = get_object_or_404(
            Family,
            id=family_id,
            church=request.user.church
        )

        members = Member.objects.filter(
            family=family,
            house_name=house_name,
            is_active=True,
            expired=False
        ).order_by("-is_family_head", "name")

        head = members.filter(is_family_head=True).first()

        return Response({
            "family_name": family.family_name,
            "house_name": house_name,
            "member_count": members.count(),
            "family_image": (
                request.build_absolute_uri(head.family_image.url)
                if head and head.family_image else None
            ),
            "members": MobileFamilyMemberSerializer(
                members,
                many=True
            ).data
        })



class FamilyBaptismsMobileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        # ðŸ”’ Must be family head
        if request.user.role != "USER":
            return Response(
                {"detail": "Only family members allowed."},
                status=403
            )

        member = request.user.member

        if not member or not member.is_family_head:
            return Response(
                {"detail": "Only family head can access this."},
                status=403
            )

        family = member.family
        house_name = member.house_name

        baptisms = (
            Baptism.objects
            .select_related("member")
            .filter(
                family=family,
                baptism_category="PARISH",
                member__house_name=house_name,
                member__is_active=True,
                member__expired=False
            )
            .order_by("-date_of_baptism")
        )

        serializer = MobileFamilyBaptismSerializer(
            baptisms,
            many=True
        )

        return Response({
            "family_name": family.family_name,
            "house_name": house_name,
            "baptism_count": baptisms.count(),
            "baptisms": serializer.data
        })

#pre announcement
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView, ListAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q

from .models import Marriage, DheshaKuri, Member
from .serializers import (
    MarriageSerializer,
    MarriageCertificateSerializer,
    DheshaKuriSerializer,
    InactiveMemberSerializer,
)
from .permissions import IsChurchUser


# ============================================================
# MARRIAGE VIEWS
# ============================================================

# ============================================================
# MARRIAGE VIEWS
# ============================================================

class MarriageListCreateAPIView(ListCreateAPIView):
    """
    List all marriages or create a new marriage.
    Create handles both ADD_BRIDE and TRANSFER_BRIDE types.

    âœ… @transaction.atomic on perform_create ensures that
       generate_register_number() and the Marriage INSERT
       commit or roll back together. Without this, the
       register counter could advance even when the INSERT
       failed (e.g. unique collision), leaving the counter
       out of sync with the DB.
    """
    serializer_class = MarriageSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = self.request.user.church
        return Marriage.objects.filter(
            church=church
        ).select_related(
            "groom_member",
            "bride_member",
        ).order_by("-date")

    @transaction.atomic
    def perform_create(self, serializer):
        church = self.request.user.church
        serializer.save(church=church)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context


class MarriageDetailAPIView(RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a marriage.
    """
    serializer_class = MarriageSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = self.request.user.church
        return Marriage.objects.filter(church=church)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def perform_destroy(self, instance):
        """Check if marriage has DheshaKuri before deleting."""
        if hasattr(instance, 'dhesha_kuri'):
            raise serializers.ValidationError(
                "Cannot delete. Transfer certificate (Dhesha Kuri) already created."
            )
        instance.delete()


# ============================================================
# CERTIFICATE VIEWS
# ============================================================

class MarriageCertificateAPIView(APIView):
    """Get marriage certificate for church users."""
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request, pk):
        marriage = get_object_or_404(
            Marriage,
            pk=pk,
            church=request.user.church
        )
        serializer = MarriageCertificateSerializer(marriage)
        return Response(serializer.data)


class DheshaKuriAPIView(APIView):
    """Get Dhesha Kuri (transfer certificate)."""
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request, pk):
        dhesha = get_object_or_404(
            DheshaKuri.objects.select_related("church", "marriage"),
            marriage__id=pk,
            church=request.user.church
        )
        serializer = DheshaKuriSerializer(dhesha)
        return Response(serializer.data)


# ============================================================
# MOBILE VIEWS
# ============================================================

class FamilyMarriagesMobileAPIView(APIView):
    """List ADD_BRIDE marriages for a family head."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        member = getattr(request.user, "member", None)

        if not member or not member.is_family_head:
            return Response(
                {"detail": "Only family head can access this."},
                status=status.HTTP_403_FORBIDDEN
            )

        marriages = (
            Marriage.objects
            .select_related("groom_member", "bride_member")
            .filter(
                church=member.church,
                family=member.family,
                marriage_type="ADD_BRIDE"
            )
            .filter(
                Q(bride_member__house_name=member.house_name) |
                Q(groom_member__house_name=member.house_name)
            )
            .order_by("-date")
        )

        data = []
        for marriage in marriages:
            data.append({
                "id": marriage.id,
                "marriage_type": marriage.marriage_type,
                "register_number": marriage.register_number,
                "date": marriage.date,
                "groom_name": (
                    marriage.groom_member.name
                    if marriage.groom_member
                    else marriage.groom_name
                ),
                "bride_name": (
                    marriage.bride_member.name
                    if marriage.bride_member
                    else marriage.bride_name
                ),
            })

        return Response({
            "family_name": member.family.family_name,
            "house_name": member.house_name,
            "marriage_count": marriages.count(),
            "marriages": data
        })


class MarriageCertificateMobileAPIView(APIView):
    """Get marriage certificate for ADD_BRIDE marriages only."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        member = getattr(request.user, "member", None)

        if not member or not member.is_family_head:
            return Response(
                {"detail": "Only family head can access certificates."},
                status=status.HTTP_403_FORBIDDEN
            )

        marriage = get_object_or_404(
            Marriage.objects.select_related(
                "church",
                "family",
                "groom_member",
                "bride_member",
            ),
            pk=pk,
            family=member.family,
            church=member.church,
        )

        # Block TRANSFER_BRIDE
        if marriage.marriage_type != "ADD_BRIDE":
            return Response(
                {"detail": "Marriage certificate available only for ADD_BRIDE."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # House level security
        if not (
            (marriage.bride_member and marriage.bride_member.house_name == member.house_name) or
            (marriage.groom_member and marriage.groom_member.house_name == member.house_name)
        ):
            return Response(
                {"detail": "You do not have permission to access this marriage."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = MarriageCertificateSerializer(marriage)
        return Response(serializer.data)


class UserDheshaKuriAPIView(APIView):
    """Get DheshaKuri for a family head's family."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        member = getattr(request.user, "member", None)

        if not member or not member.is_family_head:
            return Response(
                {"detail": "Only family head can access this."},
                status=status.HTTP_403_FORBIDDEN
            )

        dhesha = (
            DheshaKuri.objects
            .select_related("church", "marriage")
            .filter(
                church=member.church,
                marriage__family=member.family,
                marriage__marriage_type="TRANSFER_BRIDE"
            )
            .order_by("-created_at")
            .first()
        )

        if not dhesha:
            return Response(
                {"detail": "Dhesha Kuri not found for your family."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = DheshaKuriSerializer(dhesha)
        return Response(serializer.data)


# ============================================================
# INACTIVE MEMBERS VIEW
# ============================================================

class InactiveMembersAPIView(ListAPIView):
    """List all inactive members for a church."""
    serializer_class = InactiveMemberSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = self.request.user.church
        return Member.objects.filter(
            church=church,
            is_active=False,
            expired=False
        ).order_by("family__family_name", "house_name", "name")

#Death Register
class DeathRegisterFinalizeView(APIView):
    """
    Finalize a death registration.
    Kept as an alias â€” prefer DeathRegisterCreateAPIView.
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request):
        serializer = DeathRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        member = serializer.validated_data.get("member")

        if not member:
            member_id = request.data.get("member")
            if member_id:
                try:
                    member = Member.objects.get(
                        id=member_id,
                        church=request.user.church,
                    )
                except Member.DoesNotExist:
                    return Response(
                        {"error": "Member not found."},
                        status=status.HTTP_404_NOT_FOUND,
                    )
            else:
                return Response(
                    {"error": "Member is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        with transaction.atomic():
            # Check inside the transaction to avoid race conditions
            if DeathRegister.objects.filter(member=member).exists():
                return Response(
                    {"error": "Death record already exists for this member."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            death = serializer.save()

        return Response(
            DeathRegisterSerializer(death).data,
            status=status.HTTP_201_CREATED,
        )
 
    
# registry/views.py

class PromoteFamilyHeadAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):
        try:
            member = Member.objects.get(
                pk=pk,
                church=request.user.church,
            )
        except Member.DoesNotExist:
            return Response(
                {"error": "Member not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if member.expired:
            return Response(
                {"error": "Cannot promote expired member as head."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if member.is_family_head:
            return Response(
                {"error": "Member is already head."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not member.email:
            return Response(
                {"error": "Member must have an email to become family head."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -----------------------------------------------------
        # Check household
        # -----------------------------------------------------
        existing_head = Member.objects.filter(
            family=member.family,
            house_name=member.house_name,
            house_sequence=member.house_sequence,
            is_family_head=True,
        ).exclude(pk=member.pk).first()

        # Block ONLY if there is an ACTIVE head (alive AND not expired).
        if existing_head and existing_head.is_active and not existing_head.expired:
            return Response(
                {
                    "error": (
                        f"This household already has an active head, "
                        f"{existing_head.name}. Mark them deceased or "
                        f"reassign them before promoting a new head."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if this household is a REPLACEMENT or NEW SLOT
        household_ever_had_head = Member.objects.filter(
            family=member.family,
            house_name=member.house_name,
            house_sequence=member.house_sequence,
        ).exclude(pk=member.pk).filter(
            Q(is_family_head=True) | Q(register_number__isnull=False)
        ).exists()

        # -----------------------------------------------------
        # SUBSCRIPTION CAPACITY CHECK (Only for new households)
        # -----------------------------------------------------
        if not household_ever_had_head:
            from .services import can_add_member

            allowed, message, _info = can_add_member(request.user.church)
            if not allowed:
                return Response(
                    {"error": message},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            with transaction.atomic():

                # Re-lock inside the transaction
                from .models import ChurchSubscription
                ChurchSubscription.objects.select_for_update().filter(
                    church=request.user.church
                ).first()

                # 1. If a previous head exists, demote them cleanly
                if existing_head:
                    existing_head.is_family_head = False
                    existing_head.register_number = None  # âœ… Clear old register number
                    existing_head.folio_number = None     # âœ… Clear old folio number
                    existing_head.relationship = None     # âœ… Clear relationship
                    existing_head.save(update_fields=[
                        "is_family_head", 
                        "register_number", 
                        "folio_number", 
                        "relationship"
                    ])

                    if hasattr(existing_head, "user") and existing_head.user:
                        existing_head.user.is_active = False
                        existing_head.user.save(update_fields=["is_active"])

                # 2. Promote the new head
                member.relationship = None
                member.is_family_head = True
                member.is_active = True

                if not member.register_number:
                    member.register_number = generate_register_number(
                        member.church, "HEAD"
                    )

                if not member.folio_number:
                    member.folio_number = generate_folio_number(member.church)

                member.save(update_fields=[
                    "is_family_head",
                    "is_active",
                    "relationship",
                    "register_number",
                    "folio_number",
                ])

                # 3. Activate or create the user login
                if hasattr(member, "user") and member.user:
                    member.user.is_active = True
                    member.user.save(update_fields=["is_active"])
                else:
                    create_family_head_user(member)

        except IntegrityError as e:
            # Roll back happens automatically here.
            return Response(
                {
                    "error": (
                        f"The email '{member.email}' is already used by "
                        f"another account. Please use a different email."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "message": "Family head assigned successfully.",
                "member_id": member.id,
                "register_number": member.register_number,
                "folio_number": member.folio_number,
            },
            status=status.HTTP_200_OK,
        )

# registry/views.py

class TransferAndPromoteHeadAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):
        try:
            member = Member.objects.get(
                pk=pk, church=request.user.church
            )
        except Member.DoesNotExist:
            return Response(
                {"error": "Member not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if member.is_family_head:
            return Response(
                {
                    "error": (
                        "A family head cannot be transferred. Promote a "
                        "replacement or mark them deceased first."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        new_family_id = request.data.get("family")
        new_house_name = request.data.get("house_name")

        if not new_family_id or not new_house_name:
            return Response(
                {"error": "family and house_name are required to transfer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            new_family = Family.objects.get(
                pk=new_family_id, church=request.user.church
            )
        except Family.DoesNotExist:
            return Response(
                {"error": "Target family not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if member.expired:
            return Response(
                {"error": "Cannot transfer or promote an expired member."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not member.email:
            return Response(
                {"error": "Member must have an email to become family head."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cleaned_house_name = new_house_name.strip()

        # -----------------------------------------------------
        # Determine if this is a REPLACEMENT or NEW SLOT
        # -----------------------------------------------------
        household_ever_had_head = (
            Member.objects.filter(
                family=new_family,
                house_name__iexact=cleaned_house_name,
            )
            .exclude(pk=member.pk)
            .filter(
                Q(is_family_head=True) | Q(register_number__isnull=False)
            )
            .exists()
        )

        # -----------------------------------------------------
        # SUBSCRIPTION CAPACITY CHECK (Only for new households)
        # -----------------------------------------------------
        if not household_ever_had_head:
            from .services import can_add_member

            allowed, message, _info = can_add_member(request.user.church)
            if not allowed:
                return Response(
                    {"error": message},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            with transaction.atomic():

                # Re-lock subscription inside transaction
                from .models import ChurchSubscription
                ChurchSubscription.objects.select_for_update().filter(
                    church=request.user.church
                ).first()

                # Auto-assign next house_sequence safely
                last_sequence = (
                    Member.objects.select_for_update()
                    .filter(
                        family=new_family,
                        house_name__iexact=cleaned_house_name,
                    )
                    .order_by("-house_sequence")
                    .values_list("house_sequence", flat=True)
                    .first()
                )

                next_sequence = (last_sequence or 0) + 1

                # -----------------------------------------------------
                # Block if target house already has an ACTIVE head
                # -----------------------------------------------------
                existing_target_head = Member.objects.filter(
                    family=new_family,
                    house_name__iexact=cleaned_house_name,
                    house_sequence=next_sequence,
                    is_family_head=True,
                    is_active=True,
                    expired=False,
                ).exclude(pk=member.pk).first()

                if existing_target_head:
                    return Response(
                        {
                            "error": (
                                f"This house already has an active head "
                                f"({existing_target_head.name}). Demote or "
                                f"mark them inactive before transferring "
                                f"a new head here."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                member.family = new_family
                member.house_name = cleaned_house_name
                member.house_sequence = next_sequence
                member.relationship = None

                if not member.register_number:
                    member.register_number = generate_register_number(
                        member.church, "HEAD"
                    )
                if not member.folio_number:
                    member.folio_number = generate_folio_number(member.church)

                member.is_family_head = True
                member.is_active = True  # Ensure active

                member.save(update_fields=[
                    "family", "house_name", "house_sequence",
                    "relationship", "register_number", "folio_number",
                    "is_family_head", "is_active",
                ])

                if hasattr(member, "user") and member.user:
                    member.user.is_active = True
                    member.user.save(update_fields=["is_active"])
                else:
                    create_family_head_user(member)

        except IntegrityError:
            return Response(
                {
                    "error": (
                        f"The email {member.email} is already used by "
                        f"another account. Use a different email for this "
                        f"member before promoting them."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": (
                    "Member transferred and promoted to head successfully."
                ),
                "member_id": member.id,
                "register_number": member.register_number,
                "folio_number": member.folio_number,
                "is_replacement": household_ever_had_head,
            },
            status=status.HTTP_200_OK,
        )

class ChangeMemberHeadAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):
        try:
            member = Member.objects.get(pk=pk, church=request.user.church)
        except Member.DoesNotExist:
            return Response(
                {"error": "Member not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        new_head_id = request.data.get("head")
        if not new_head_id:
            return Response(
                {"error": "head is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            new_head = Member.objects.get(
                pk=new_head_id,
                church=request.user.church,
                is_family_head=True,
                is_active=True
            )
        except Member.DoesNotExist:
            return Response(
                {"error": "Target head not found or is not an active family head."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Cannot change head of a family head
        if member.is_family_head:
            return Response(
                {"error": "Cannot change head of a family head."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # If the member is already under this head, do nothing
        if (member.family == new_head.family and 
            member.house_name == new_head.house_name and 
            member.house_sequence == new_head.house_sequence):
            return Response(
                {"message": "Member is already under this head."},
                status=status.HTTP_200_OK
            )

        # Move the member to the new head's household
        member.family = new_head.family
        member.house_name = new_head.house_name
        member.house_sequence = new_head.house_sequence
        member.ward = new_head.ward
        member.address = new_head.address
        member.family_image = new_head.family_image
        member.save()

        return Response(
            {
                "message": f"Member moved to household of {new_head.name} successfully.",
                "member_id": member.id,
                "new_head_id": new_head.id
            },
            status=status.HTTP_200_OK
        )
     
# registry/views.py

class DeathRegisterListAPIView(ListAPIView):
    """List all death registers for a church"""
    serializer_class = DeathRegisterSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]
 
    def get_queryset(self):
        church = self.request.user.church
        queryset = DeathRegister.objects.filter(
            church=church
        ).select_related(
            "member",
            "member__family",
            "tomb_fee",  # NEW: Include tomb_fee
            "tomb_fee__tomb_type"  # NEW: Include related tomb type
        )
 
        return queryset.order_by("-created_at")
 



from django.utils.dateparse import parse_date

class DeathRegisterUpdateAPIView(
    RetrieveUpdateDestroyAPIView
):
    """
    Retrieve, update and delete an existing death register.
    """

    serializer_class = DeathRegisterSerializer
    permission_classes = [
        IsAuthenticated,
        IsChurchUser
    ]

    def get_queryset(self):
        return (
            DeathRegister.objects
            .filter(
                church=self.request.user.church
            )
            .select_related(
                "member",
                "member__family",
                "tomb_fee",
                "tomb_fee__tomb_type",
            )
        )

    def perform_update(self, serializer):
        with transaction.atomic():
            serializer.save()
 




#family head edit details
class FamilyHeadUpdateAPIView(UpdateAPIView):
    serializer_class = FamilyHeadUpdateSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        return Member.objects.filter(
            church=self.request.user.church,
            is_family_head=True,
            is_active=True
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

#members under a church
class ChurchMembersAPIView(ListAPIView):
    serializer_class = FamilyMemberSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = self.request.user.church

        return Member.objects.filter(
            church=church,
            is_active=True
        ).select_related(
            "family",
            "relationship",
            "grade",
            "spouse"
        ).order_by("name")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context
    
#new tables and crud
#tomb
class TombTypeListCreateView(generics.ListCreateAPIView):
    permission_classes=[IsAuthenticated, IsChurchUser]
    serializer_class = TombTypeSerializer
    def get_queryset(self):
        return TombType.objects.filter(
            church=self.request.user.church
        )

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class TombTypeDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes=[IsAuthenticated, IsChurchUser]
    serializer_class = TombTypeSerializer
    def get_queryset(self):
        return TombType.objects.filter(
            church=self.request.user.church
        )


class TombFeeListCreateView(generics.ListCreateAPIView):
    permission_classes=[IsAuthenticated, IsChurchUser]
    serializer_class = TombFeeSerializer
    def get_queryset(self):
        return TombFee.objects.filter(
            church=self.request.user.church
        ).select_related("tomb_type")

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class TombFeeDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes=[IsAuthenticated, IsChurchUser]
    serializer_class = TombFeeSerializer
    def get_queryset(self):
        return TombFee.objects.filter(
            church=self.request.user.church
        ).select_related("tomb_type")


# ============================================================
# DESIGNATION VIEWS
# ============================================================

class DesignationListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = DesignationSerializer

    def get_queryset(self):
        return Designation.objects.filter(
            church=self.request.user.church
        ).order_by("designation_name")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class DesignationDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = DesignationSerializer

    def get_queryset(self):
        return Designation.objects.filter(
            church=self.request.user.church
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    # âœ… Block update on reserved
    def perform_update(self, serializer):
        if serializer.instance.reserved:
            raise ValidationError(
                "This is a system default designation and cannot be edited."
            )
        serializer.save()

    # âœ… Block delete on reserved
    def perform_destroy(self, instance):
        if instance.reserved:
            raise ValidationError(
                "This is a system default designation and cannot be deleted."
            )
        instance.delete()

#dioces
class DioceseListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = DioceseSerializer

    def get_queryset(self):
        return Diocese.objects.filter(
            church=self.request.user.church
        ).order_by("name")

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class DioceseDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = DioceseSerializer

    def get_queryset(self):
        return Diocese.objects.filter(church=self.request.user.church)

from datetime import date as date_cls

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from registry.models import Priest
from registry.serializers import PriestSerializer

from accounts.permissions import IsChurchUser


# ============================================================
# VICAR MASTER
# ============================================================

class PriestMasterAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsChurchUser
    ]

    def get(self, request):

        church = getattr(
            request.user,
            "church",
            None
        )

        if not church:

            return Response({
                "current": [],
                "previous": [],
                "upcoming": [],
                "counts": {
                    "current": 0,
                    "previous": 0,
                    "upcoming": 0,
                    "total": 0
                }
            })

        today = date_cls.today()

        priests = Priest.objects.filter(
            church=church
        ).order_by(
            "-date_from",
            "name"
        )

        current = []
        previous = []
        upcoming = []

        for priest in priests:

            serializer = PriestSerializer(
                priest,
                context={
                    "request": request
                }
            )

            item = serializer.data

            # ==================================================
            # CURRENT
            # ==================================================

            if (
                priest.date_from
                and priest.date_from <= today
                and (
                    priest.date_to is None
                    or priest.date_to >= today
                )
            ):

                current.append(item)

            # ==================================================
            # PREVIOUS
            # ==================================================

            elif (
                priest.date_to
                and priest.date_to < today
            ):

                previous.append(item)

            # ==================================================
            # UPCOMING
            # ==================================================

            elif (
                priest.date_from
                and priest.date_from > today
            ):

                upcoming.append(item)

        return Response({

            "current": current,

            "previous": previous,

            "upcoming": upcoming,

            "counts": {
                "current": len(current),
                "previous": len(previous),
                "upcoming": len(upcoming),
                "total": (
                    len(current)
                    + len(previous)
                    + len(upcoming)
                )
            }
        })


# ============================================================
# PRIEST DROPDOWN
# ============================================================

class PriestDropdownAPIView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsChurchUser
    ]

    def get(self, request):

        church = getattr(
            request.user,
            "church",
            None
        )

        if not church:
            return Response([])

        priests = Priest.objects.filter(
            church=church,
            is_active=True
        ).order_by(
            "name"
        )

        data = []

        for priest in priests:

            data.append({
                "id": priest.id,
                "name": priest.name,
                "family_name": priest.family_name,
                "designation": priest.designation,
                "designation_label":
                    priest.get_designation_display(),
            })

        return Response(data)

from .services import reseal_vicar_windows
# ============================================================
# CREATE PRIEST
# ============================================================

class PriestListCreateView(generics.ListCreateAPIView):

    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = PriestSerializer

    def get_queryset(self):
        return Priest.objects.filter(
            church=self.request.user.church
        ).order_by("-date_from", "name")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)
        reseal_vicar_windows(self.request.user.church)


class PriestDetailView(generics.RetrieveUpdateDestroyAPIView):

    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = PriestSerializer

    def get_queryset(self):
        return Priest.objects.filter(
            church=self.request.user.church
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.save()
        reseal_vicar_windows(self.request.user.church)

    @transaction.atomic
    def perform_destroy(self, instance):
        church = instance.church
        instance.delete()
        reseal_vicar_windows(church)
# ============================================================
# REGISTER SETTINGS
# ============================================================

class RegisterSettingCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request):
        church = request.user.church
        register_type = request.data.get("register_type")

        if not register_type:
            return Response(
                {"register_type": "This field is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if RegisterSetting.objects.filter(
            church=church, register_type=register_type
        ).exists():
            return Response(
                {"error": "Settings already exist for this register type."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = RegisterSettingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(church=church)

        return Response(
            {
                "message": "Register settings created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


class RegisterSettingListAPIView(ListAPIView):
    serializer_class = RegisterSettingSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        return (
            RegisterSetting.objects
            .filter(church=self.request.user.church)
            .select_related("church")            # avoids N+1 for church_code
            .order_by("register_type")           # deterministic order
        )


class RegisterSettingUpdateAPIView(UpdateAPIView):
    serializer_class = RegisterSettingSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]
    lookup_field = "register_type"
    http_method_names = ["patch", "options", "head"]   # PATCH only

    def get_queryset(self):
        return RegisterSetting.objects.filter(
            church=self.request.user.church
        )

    def get_serializer(self, *args, **kwargs):
        # Counters are owned by the numbering service. Never accept
        # them from this endpoint, so a stale tab cannot break saves.
        data = kwargs.get("data")
        if data is not None and hasattr(data, "copy"):
            data = data.copy()
            data.pop("next_register_number", None)
            data.pop("next_folio_number", None)
            kwargs["data"] = data
        return super().get_serializer(*args, **kwargs)


class RegisterSettingPreviewAPIView(APIView):
    """
    POST /api/registry/register-settings/preview/

    Builds an in-memory RegisterSetting from the draft, then runs
    _financial_year_label() + _assemble() â€” the exact functions the
    real numbering path uses. Returns the resulting string.

    Never writes to the DB.
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request):
        from .serializers import RegisterSettingPreviewSerializer
        from .services import _assemble, _financial_year_label

        serializer = RegisterSettingPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        church = request.user.church

        draft = RegisterSetting(
            church=church,
            register_type=data["register_type"],
            register_prefix=data.get("register_prefix") or "",
            register_suffix=data.get("register_suffix") or "",
            register_padding=data.get("register_padding") or 4,
            separator=(
                data.get("separator")
                if data.get("separator") is not None
                else "/"
            ),
            include_parish_code=data.get("include_parish_code", True),
            include_leading_zeros=data.get("include_leading_zeros", True),
            use_financial_year=data.get("use_financial_year", False),
            financial_year_start_month=data.get("financial_year_start_month"),
            financial_year_format=(
                data.get("financial_year_format") or "YYYY-YY"
            ),
        )

        parish_code = (
            (church.code or "") if draft.include_parish_code else ""
        )
        fy = _financial_year_label(draft)
        number = data.get("next_register_number") or 1

        preview = _assemble(
            prefix=draft.register_prefix,
            parish_code=parish_code,
            fy=fy,
            number=number,
            suffix=draft.register_suffix,
            separator=draft.separator,
            include_zeros=draft.include_leading_zeros,
            padding=draft.register_padding,
        )

        return Response({
            "preview": preview,
            "parts": {
                "prefix": draft.register_prefix or None,
                "parish_code": parish_code or None,
                "financial_year": fy or None,
                "sequence": (
                    str(number).zfill(draft.register_padding)
                    if draft.include_leading_zeros
                    else str(number)
                ),
                "suffix": draft.register_suffix or None,
            },
            "parish_code": church.code,
        })


#priest GET
from django.db import models
from django.db.models import Q, Case, When, Value, IntegerField, CharField
from datetime import date as date_cls
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
import logging

logger = logging.getLogger(__name__)

class PriestDropdownAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church
        today = date_cls.today()

        # Get all active priests (both current and upcoming)
        priests = Priest.objects.filter(
            church=church,
            is_active=True,
        ).filter(
            Q(date_to__isnull=True) | Q(date_to__gte=today)
        ).annotate(
            # Add a status field to identify current vs upcoming
            status=Case(
                When(
                    date_from__lte=today,
                    then=Value('CURRENT')
                ),
                When(
                    date_from__gt=today,
                    then=Value('UPCOMING')
                ),
                default=Value('CURRENT'),
                output_field=CharField()
            )
        ).order_by(
            # Order by status (CURRENT first), then designation (MAIN first)
            Case(
                When(status='CURRENT', then=0),
                When(status='UPCOMING', then=1),
                default=2,
                output_field=IntegerField()
            ),
            Case(
                When(designation="MAIN", then=0),
                When(designation="ASSISTANT", then=1),
                default=2,
                output_field=IntegerField()
            ),
            "date_from",  # Then by start date
            "name"  # Finally by name
        )

        data = [
            {
                "id": p.id,
                "name": p.name,
                "designation": p.designation,
                "date_from": p.date_from,
                "date_to": p.date_to,
                "status": p.status,  # 'CURRENT' or 'UPCOMING'
            }
            for p in priests
        ]

        return Response(data)

#death
class MarkMemberDeadAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):

        try:
            member = Member.objects.get(
                pk=pk,
                church=request.user.church
            )
        except Member.DoesNotExist:
            return Response(
                {"error": "Member not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        # ðŸ”¥ Prevent duplicate death marking
        if member.expired:
            return Response(
                {"error": "Member is already marked as deceased"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ðŸ”¥ Call service (no head assignment anymore)
        try:
            handle_member_death(member)
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ðŸ”¥ Create or get death register
        death, created = DeathRegister.objects.get_or_create(
            member=member,
            defaults={
                "church": member.church,
                "status": "PENDING"
            }
        )

        return Response(
            {
                "message": "Member marked as deceased",
                "death_register_id": death.id,
                "status": death.status
            },
            status=status.HTTP_200_OK
        )


from django.utils.dateparse import parse_date

class DeathRegisterCreateAPIView(APIView):
    """
    Create a new death registration.

    Date rules:
    - Only ONE rule applies: funeral_on must be >= died_on.
    - No upper bound on funeral date.
    - No future-date restriction (retroactive entry allowed).
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request):
        member_id = request.data.get("member")

        if not member_id:
            return Response(
                {"error": "member is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            member = Member.objects.get(
                pk=member_id,
                church=request.user.church,
            )
        except Member.DoesNotExist:
            return Response(
                {"error": "Member not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # ---------------------------------------------------------
        # Already deceased / already registered
        # ---------------------------------------------------------
        if member.expired:
            return Response(
                {"error": "Member is already marked as deceased."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if DeathRegister.objects.filter(member=member).exists():
            return Response(
                {"error": "Death record already exists for this member."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ---------------------------------------------------------
        # Required fields
        # ---------------------------------------------------------
        required_fields = [
            "died_on",
            "funeral_on",
            "tomb_fee",
            "reason_of_death",
        ]
        missing_fields = [
            field for field in required_fields
            if not request.data.get(field)
        ]

        if missing_fields:
            return Response(
                {
                    field: "This field is required."
                    for field in missing_fields
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ---------------------------------------------------------
        # Tomb fee belongs to this church
        # ---------------------------------------------------------
        try:
            tomb_fee = TombFee.objects.get(
                id=request.data.get("tomb_fee"),
                church=request.user.church,
            )
        except TombFee.DoesNotExist:
            return Response(
                {"error": "Selected tomb fee does not belong to this church."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            # Parse dates
            died_on = parse_date(request.data.get("died_on"))
            funeral_on = parse_date(request.data.get("funeral_on"))

            if not died_on or not funeral_on:
                return Response(
                    {"error": "Invalid date format. Use YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # ---------------------------------------------------------
            # SINGLE RULE: funeral cannot be before death.
            # No upper bound. No future-date restriction.
            # ---------------------------------------------------------
            if funeral_on < died_on:
                return Response(
                    {
                        "funeral_on": [
                            "Funeral date cannot be before the date of death."
                        ]
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # ---------------------------------------------------------
            # Create death record
            # ---------------------------------------------------------
            death = DeathRegister.objects.create(
                church=request.user.church,
                member=member,
                died_on=died_on,
                funeral_on=funeral_on,
                tomb_fee=tomb_fee,
                tomb_idn=request.data.get("tomb_idn", ""),
                reason_of_death=request.data.get("reason_of_death"),
                remarks=request.data.get("remarks", ""),
            )

            # Mark member as deceased
            member.expired = True
            member.is_active = False
            member.inactive_reason = "DECEASED"
            member.inactive_date = date.today()
            member.save()

            # Deactivate user if family head
            if member.is_family_head and hasattr(member, "user"):
                member.user.is_active = False
                member.user.save()

            # Update spouse status
            if member.spouse:
                member.spouse.marital_status = "WIDOWED"
                member.spouse.save()

        serializer = DeathRegisterSerializer(death)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
 

class HeadlessHousesGroupedAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church

        houses_with_head = set(
            Member.objects.filter(
                church=church, is_family_head=True, is_active=True, expired=False,
            ).values_list("family_id", "house_name", "house_sequence")
        )

        candidates = Member.objects.filter(
            church=church, is_active=True, expired=False,
        ).select_related("family")

        grouped = {}
        for m in candidates:
            key = (m.family_id, m.house_name, m.house_sequence)
            if key in houses_with_head:
                continue
            if key not in grouped:
                grouped[key] = {
                    "family_id": m.family_id,
                    "family_name": m.family.family_name,
                    "house_name": m.house_name,
                    "house_sequence": m.house_sequence,
                    "member_count": 0,
                }
            grouped[key]["member_count"] += 1

        return Response(list(grouped.values()))

class MembersByHouseAPIView(ListAPIView):
    serializer_class = MemberSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = self.request.user.church
        family_id = self.request.query_params.get("family")
        house_name = self.request.query_params.get("house_name")
        house_sequence = self.request.query_params.get("house_sequence")

        queryset = Member.objects.filter(
            church=church,
            family_id=family_id,
            house_name=house_name,
            is_active=True,
            expired=False,
        )

        if house_sequence is not None:
            queryset = queryset.filter(house_sequence=house_sequence)

        return queryset.select_related("relationship", "family", "ward", "grade")

#List All heads
class FamilyHeadListAPIView(ListAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        return Member.objects.filter(
            church=self.request.user.church,
            is_family_head=True,
            is_active=True
        ).select_related("family")

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        data = [
            {
                "id": m.id,
                "name": m.name,
                "family_name": m.family.family_name,
                "house_name": m.house_name
            }
            for m in queryset
        ]
        return Response(data)

class HeadlessHouseMembersAPIView(ListAPIView):
    serializer_class = MemberSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = self.request.user.church

        family_id = self.kwargs.get("family_id")
        house_name = self.kwargs.get("house_name")

        houses_with_head = set(
            Member.objects.filter(
                church=church,
                is_family_head=True,
                is_active=True,
                expired=False,
            ).values_list(
                "family_id",
                "house_name",
                "house_sequence",
            )
        )

        candidates = Member.objects.filter(
            church=church,
            family_id=family_id,
            house_name=house_name,
            is_active=True,
            expired=False,
            is_family_head=False,
        ).select_related(
            "family",
            "relationship",
            "ward",
            "grade",
        )

        eligible_ids = [
            m.id
            for m in candidates
            if (
                m.family_id,
                m.house_name,
                m.house_sequence,
            ) not in houses_with_head
        ]

        return Member.objects.filter(
            id__in=eligible_ids
        ).select_related(
            "family",
            "relationship",
            "ward",
            "grade",
        )


# views.py

class EventListCreateAPIView(ListCreateAPIView):
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        return Events.objects.filter(
            church=self.request.user.church
        )
    
    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)

class EventDetailAPIView(RetrieveUpdateDestroyAPIView):
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        return Events.objects.filter(
            church=self.request.user.church
        )



class MembersUnderHeadAPIView(ListAPIView):
    serializer_class = MemberSerializer
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get_queryset(self):
        church = self.request.user.church
        head_id = self.kwargs.get("pk")

        try:
            head = Member.objects.get(
                pk=head_id,
                church=church,
                is_family_head=True,
                # âœ… REMOVED: is_active=True, (so inactive heads don't throw 404)
                expired=False
            )
        except Member.DoesNotExist:
            raise NotFound("Family head not found.")

        return Member.objects.filter(
            church=church,
            family=head.family,
            house_name__iexact=head.house_name,
            house_sequence=head.house_sequence,
            expired=False
        ).exclude(
            pk=head.id
        ).select_related(
            "family", "relationship", "ward", "grade"
        ).order_by("name")

class OfferingListCreateView(generics.ListCreateAPIView):
    permission_classes = [
        IsAuthenticated,
        IsChurchUser
    ]

    serializer_class = OfferingSerializer

    def get_queryset(self):
        return (
            Offering.objects
            .filter(church=self.request.user.church)
            .select_related("event", "member")
            .order_by("-updated_at")
        )

    def perform_create(self, serializer):
        serializer.save(
            church=self.request.user.church
        )


class OfferingDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [
        IsAuthenticated,
        IsChurchUser
    ]

    serializer_class = OfferingSerializer

    def get_queryset(self):
        return (
            Offering.objects
            .filter(church=self.request.user.church)
            .select_related("event", "member")
        )

class VisitorMasterListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = VisitorMasterSerializer

    def get_queryset(self):
        return VisitorMaster.objects.filter(
            church=self.request.user.church
        ).order_by("-visitor_date")

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class VisitorMasterDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = VisitorMasterSerializer

    def get_queryset(self):
        return VisitorMaster.objects.filter(church=self.request.user.church)
    

class SubscriptionListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = SubscriptionSerializer

    def get_queryset(self):
        return Subscription.objects.filter(
            church=self.request.user.church
        ).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class SubscriptionDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = SubscriptionSerializer

    def get_queryset(self):
        return Subscription.objects.filter(church=self.request.user.church)
    
class AccountGroupMasterListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = AccountGroupMasterSerializer

    def get_queryset(self):
        return AccountGroupMaster.objects.filter(
            church=self.request.user.church
        ).order_by("group_name")

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class AccountGroupMasterDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = AccountGroupMasterSerializer

    def get_queryset(self):
        return AccountGroupMaster.objects.filter(church=self.request.user.church)
    

class AccountLedgerMasterListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = AccountLedgerMasterSerializer

    def get_queryset(self):
        return AccountLedgerMaster.objects.filter(
            church=self.request.user.church
        ).order_by("ledger_name")

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["church"] = self.request.user.church
        return ctx

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class AccountLedgerMasterDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = AccountLedgerMasterSerializer

    def get_queryset(self):
        return AccountLedgerMaster.objects.filter(church=self.request.user.church)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["church"] = self.request.user.church
        return ctx


from .models import BankAccount
from .serializers import BankAccountSerializer, PaymentCancelSerializer
# ============================================================
# BANK ACCOUNT VIEWS
# ============================================================

class BankAccountListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = BankAccountSerializer

    def get_queryset(self):
        return BankAccount.objects.filter(
            church=self.request.user.church
        ).order_by("bank_name")

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["church"] = self.request.user.church
        return ctx

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)

class BankAccountDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = BankAccountSerializer

    def get_queryset(self):
        return BankAccount.objects.filter(church=self.request.user.church)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["church"] = self.request.user.church
        return ctx

    def destroy(self, request, *args, **kwargs):
        """
        Handle ProtectedError gracefully.

        BankAccount has PROTECT foreign keys from:
          - ReceiptMaster.bank_account
          - PaymentMaster.bank_account
          - ContraMaster.from_bank_account
          - ContraMaster.to_bank_account

        If any of those reference this account, deletion is blocked
        at the database level. We catch that here and return a clean
        400 error instead of an unhandled 500.
        """
        from django.db.models import ProtectedError

        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError as e:
            # e.protected_objects is a dict-like of querysets
            protected_count = sum(
                qs.count() for qs in e.protected_objects
            )
            return Response(
                {
                    "detail": (
                        f"This bank account cannot be deleted because it is "
                        f"referenced by {protected_count} record(s) "
                        f"(receipts, payments, or contra vouchers). "
                        f"To keep the account but hide it from dropdowns, "
                        f"deactivate it instead by setting is_active=False."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

# ============================================================
# PAYMENT VIEWS
# ============================================================

class PaymentMasterListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = PaymentMasterSerializer

    def get_queryset(self):
        qs = (
            PaymentMaster.objects
            .filter(church=self.request.user.church)
            .select_related("account_ledger", "bank_account")
            .order_by("-payment_date", "-id")
        )

        payment_type = self.request.query_params.get("payment_type")
        if payment_type and payment_type != "ALL":
            qs = qs.filter(payment_type=payment_type)

        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(voucher_number__icontains=search) |
                Q(party_name__icontains=search)
            )

        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    @transaction.atomic
    def perform_create(self, serializer):
        payment = serializer.save(church=self.request.user.church)
        payment.post_to_ledger()



class PaymentMasterDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = PaymentMasterSerializer

    def get_queryset(self):
        return PaymentMaster.objects.filter(
            church=self.request.user.church
        ).select_related("account_ledger", "bank_account")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    @transaction.atomic
    def perform_update(self, serializer):
        payment = serializer.save()

        # If amount / ledger / date changed, reverse then re-post
        if any(k in serializer.validated_data for k in
               ("amount", "account_ledger", "payment_date", "payment_type")):
            payment.reverse_ledger_entry()
            payment.post_to_ledger()


class PaymentCancelAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):
        try:
            payment = PaymentMaster.objects.get(
                pk=pk,
                church=request.user.church
            )
        except PaymentMaster.DoesNotExist:
            return Response(
                {"detail": "Payment not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if payment.is_cancelled:
            return Response(
                {"detail": "This payment is already cancelled."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = PaymentCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            payment.is_cancelled = True
            payment.cancel_reason = serializer.validated_data["cancel_reason"]
            payment.cancel_remarks = serializer.validated_data["cancel_remarks"]
            payment.cancelled_at = timezone.now()
            payment.save(update_fields=[
                "is_cancelled",
                "cancel_reason",
                "cancel_remarks",
                "cancelled_at",
                "updated_at",
            ])

            # ðŸ”¥ Reverse the ledger entry
            payment.reverse_ledger_entry()

        return Response(
            {
                "detail": "Payment cancelled successfully.",
                "payment_id": payment.id,
                "voucher_number": payment.voucher_number,
            },
            status=status.HTTP_200_OK
        )

   

from django.db.models import Sum, Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import ListAPIView
from accounts.permissions import IsChurchUser
from .models import LedgerEntry, AccountLedgerMaster
from .serializers import LedgerEntrySerializer

class LedgerEntryListAPIView(ListAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = LedgerEntrySerializer

    # Auto-created "Opening Balance for ..." entries (no voucher attached).
    # The opening balance is already taken from BankAccount / ledger op_balance,
    # so these must not be counted again as movements.
    OPENING_ENTRY_Q = Q(
        receipt__isnull=True,
        payment__isnull=True,
        contra__isnull=True,
        narration__istartswith="Opening Balance",
    )

    def _get_selected_bank(self):
        bank_account_id = self.request.query_params.get("bank_account")
        if not bank_account_id:
            return None
        return (
            BankAccount.objects.filter(id=bank_account_id, church=self.request.user.church)
            .select_related("ledger")
            .first()
        )

    def get_queryset(self):
        church = self.request.user.church
        qs = LedgerEntry.objects.filter(church=church).select_related(
            "ledger", "ledger__account_group", "payment", "receipt", "contra"
        )

        ledger_id = self.request.query_params.get("ledger")
        bank_account_id = self.request.query_params.get("bank_account")

        if bank_account_id:
            bank = self._get_selected_bank()
            qs = qs.filter(ledger=bank.ledger) if bank and bank.ledger else qs.none()
        elif ledger_id:
            qs = qs.filter(ledger_id=ledger_id)
        else:
            book = (self.request.query_params.get("book") or "").lower().strip()
            if book == "cash":
                qs = qs.filter(ledger__ledger_name__in=["Cash in Hand"])
            elif book == "bank":
                target_names = [
                    "Balance in Savings Account",
                    "Balance in Deposit Account",
                    "Balance in Other Accounts",
                ]
                specific_banks = AccountLedgerMaster.objects.filter(
                    church=church, linked_bank_account__isnull=False
                ).values_list("ledger_name", flat=True)
                target_names.extend(list(specific_banks))
                qs = qs.filter(ledger__ledger_name__in=target_names)

        # âœ… hide the auto-created opening-balance entries
        qs = qs.exclude(self.OPENING_ENTRY_Q)

        date_from = self.request.query_params.get("from")
        if date_from:
            qs = qs.filter(entry_date__gte=date_from)

        date_to = self.request.query_params.get("to")
        if date_to:
            qs = qs.filter(entry_date__lte=date_to)

        include_cancelled = self.request.query_params.get("include_cancelled")
        if include_cancelled not in ("true", "1", "yes"):
            qs = qs.filter(is_cancelled=False, is_reversal=False)

        return qs.order_by("entry_date", "id")

    def list(self, request, *args, **kwargs):
        from django.utils.dateparse import parse_date

        queryset = self.get_queryset()
        running_map = self._compute_running_balances(queryset)

        ledger_id = self.request.query_params.get("ledger")
        date_from_str = self.request.query_params.get("from")
        book = (self.request.query_params.get("book") or "").lower().strip()
        selected_bank = self._get_selected_bank()

        date_from = parse_date(date_from_str) if date_from_str else None

        # 1. Target Cash & Bank Ledgers
        if selected_bank:
            target_ledgers = AccountLedgerMaster.objects.filter(
                id=selected_bank.ledger_id, church=request.user.church
            )
        elif ledger_id:
            target_ledgers = AccountLedgerMaster.objects.filter(
                id=ledger_id, church=request.user.church
            )
        elif book == "cash":
            target_ledgers = AccountLedgerMaster.objects.filter(
                church=request.user.church, ledger_name__iexact="Cash in Hand"
            )
        elif book == "bank":
            target_ledgers = AccountLedgerMaster.objects.filter(
                Q(ledger_name__in=[
                    "Balance in Savings Account",
                    "Balance in Deposit Account",
                    "Balance in Other Accounts",
                ]) | Q(linked_bank_account__isnull=False),
                church=request.user.church,
            )
        else:
            target_ledgers = AccountLedgerMaster.objects.filter(
                Q(ledger_name__iexact="Cash in Hand")
                | Q(ledger_name__in=[
                    "Balance in Savings Account",
                    "Balance in Deposit Account",
                    "Balance in Other Accounts",
                ])
                | Q(linked_bank_account__isnull=False),
                church=request.user.church,
            ).distinct()

        # 2. OPENING BALANCE
        opening = 0.0
        if book == "bank" and not ledger_id and not selected_bank:
            # ALL banks: sum of every active bank's opening balance
            bank_accounts = BankAccount.objects.filter(
                church=request.user.church, is_active=True
            )
            opening = sum(float(b.opening_balance or 0) for b in bank_accounts)
        else:
            # ONE bank / cash / single ledger
            for l in target_ledgers:
                bank_acc = getattr(l, "linked_bank_account", None)
                if bank_acc:
                    opening += float(bank_acc.opening_balance or 0)
                else:
                    opening += float(l.op_balance or 0)

        # âœ… movements before the From date (all banks AND single bank),
        #    excluding the auto "Opening Balance" entries
        if date_from:
            opening_qs = LedgerEntry.objects.filter(
                church=request.user.church,
                ledger__in=target_ledgers,
                is_cancelled=False,
                is_reversal=False,
                entry_date__lt=date_from,
            ).exclude(self.OPENING_ENTRY_Q)
            agg_open = opening_qs.aggregate(
                debits=Sum("amount", filter=Q(entry_type="DEBIT")),
                credits=Sum("amount", filter=Q(entry_type="CREDIT")),
            )
            opening += float(agg_open["debits"] or 0) - float(agg_open["credits"] or 0)

        # 3. Current period totals
        period_qs = queryset.filter(ledger__in=target_ledgers)
        agg = period_qs.aggregate(
            debits=Sum("amount", filter=Q(entry_type="DEBIT")),
            credits=Sum("amount", filter=Q(entry_type="CREDIT")),
        )
        total_debit = float(agg["debits"] or 0)
        total_credit = float(agg["credits"] or 0)

        # 4. Closing = Opening + Debits - Credits
        closing = opening + total_debit - total_credit

        serializer = self.get_serializer(
            queryset, many=True,
            context={**self.get_serializer_context(), "running_balance_context": running_map},
        )

        data = list(serializer.data)
        data.reverse()

        return Response({
            "count": len(data),
            "opening_balance": round(opening, 2),
            "total_debit": round(total_debit, 2),
            "total_credit": round(total_credit, 2),
            "closing_balance": round(closing, 2),
            "results": data,
        })

    def _compute_running_balances(self, queryset):
        from collections import defaultdict
        balances = defaultdict(lambda: None)
        ledger_ids = {e.ledger_id for e in queryset}
        ledgers = {l.id: l for l in AccountLedgerMaster.objects.filter(id__in=ledger_ids)}
        openings = {lid: float(l.op_balance or 0) for lid, l in ledgers.items()}

        result = {}
        for entry in queryset:
            lid = entry.ledger_id
            if balances[lid] is None:
                balances[lid] = openings.get(lid, 0.0)

            amt = float(entry.amount or 0)
            delta = amt if entry.entry_type == "DEBIT" else -amt
            balances[lid] += delta
            result[entry.id] = round(balances[lid], 2)
        return result


class LedgerBalanceAPIView(APIView):
    """
    Get current balance for a single ledger.
    GET /account-ledgers/<pk>/balance/
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request, pk):
        try:
            ledger = AccountLedgerMaster.objects.get(
                pk=pk, church=request.user.church
            )
        except AccountLedgerMaster.DoesNotExist:
            return Response(
                {"detail": "Ledger not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response({
            "id": ledger.id,
            "ledger_name": ledger.ledger_name,
            "ledger_nature": ledger.ledger_nature,
            "op_balance": float(ledger.op_balance or 0),
            "current_balance": round(ledger.get_current_balance(), 2),
        })
    
class QurbanaReceiptsListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = QurbanaReceiptsSerializer

    def get_queryset(self):
        return QurbanaReceipts.objects.filter(
            church=self.request.user.church
        ).order_by("-qurbana_date")

class QurbanaReceiptsListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = QurbanaReceiptsSerializer

    def get_queryset(self):
        return QurbanaReceipts.objects.filter(
            church=self.request.user.church
        ).order_by("-qurbana_date")

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church)


class QurbanaReceiptsDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = QurbanaReceiptsSerializer

    def get_queryset(self):
        return QurbanaReceipts.objects.filter(church=self.request.user.church)


class CommitteeMasterListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = CommitteeMasterSerializer

    def get_queryset(self):
        return CommitteeMaster.objects.filter(
            church=self.request.user.church
        ).order_by("-committee_from_date")

    def perform_create(self, serializer):
        serializer.save(church=self.request.user.church, user=self.request.user)


class CommitteeMasterDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = CommitteeMasterSerializer

    def get_queryset(self):
        return CommitteeMaster.objects.filter(church=self.request.user.church)



class QurbanaReceiptsDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = QurbanaReceiptsSerializer

    def get_queryset(self):
        return QurbanaReceipts.objects.filter(church=self.request.user.church)


class CommitteeMasterListCreateView(generics.ListCreateAPIView):
    permission_classes = [
        IsAuthenticated,
        IsChurchUser
    ]

    serializer_class = CommitteeMasterSerializer

    def get_queryset(self):
        return CommitteeMaster.objects.filter(
            church=self.request.user.church
        ).order_by("-committee_from_date")

    def perform_create(self, serializer):
        serializer.save(
            church=self.request.user.church
        )

class CommitteeMasterDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    permission_classes = [
        IsAuthenticated,
        IsChurchUser
    ]

    serializer_class = CommitteeMasterSerializer

    def get_queryset(self):
        return CommitteeMaster.objects.filter(
            church=self.request.user.church
        )

    
class MemberDirectoryAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church

        members = Member.objects.filter(
            church=church,
            is_active=True,
            expired=False,
        ).select_related("family", "ward", "grade", "relationship")

        # -------------------------
        # Filters
        # -------------------------
        name = request.query_params.get("name")
        if name:
            members = members.filter(name__icontains=name)

        house = request.query_params.get("house")
        if house:
            members = members.filter(house_name__icontains=house)

        family_name = request.query_params.get("family")
        if family_name:
            members = members.filter(family__family_name__icontains=family_name)

        phone = request.query_params.get("phone")
        if phone:
            members = members.filter(
                Q(mobile_no__icontains=phone) | Q(phone_no__icontains=phone)
            )

        age_min = request.query_params.get("age_min")
        if age_min:
            members = members.filter(age__gte=age_min)

        age_max = request.query_params.get("age_max")
        if age_max:
            members = members.filter(age__lte=age_max)

        # -------------------------
        # Order: family A-Z, house A-Z, sequence, name A-Z
        # -------------------------
        members = members.order_by(
            "family__family_name", "house_name", "house_sequence", "name"
        )

        # -------------------------
        # Group by (family_name, house_name, house_sequence)
        # -------------------------
        groups = {}
        for member in members:
            fam_name = member.family.family_name if member.family else "Unassigned"
            key = (fam_name, member.house_name, member.house_sequence)
            groups.setdefault(key, []).append(member)

        serialized_groups = []
        for (fam_name, house_name, house_sequence) in sorted(
            groups.keys(), key=lambda k: (k[0].lower(), k[1].lower(), k[2])
        ):
            member_list = groups[(fam_name, house_name, house_sequence)]
            serialized_groups.append({
                "family_name": fam_name,
                "house_name": house_name,
                "member_count": len(member_list),
                "members": MemberDirectorySerializer(
                    member_list, many=True
                ).data,
            })

        return Response({
            "total_members": members.count(),
            "total_households": len(groups),
            "households": serialized_groups,
        })
    
class MemberAgeWiseListAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church

        members = Member.objects.filter(
            church=church,
            is_active=True,
            expired=False,
        ).select_related("family", "ward", "grade", "relationship")

        # -------------------------
        # Filters
        # -------------------------
        name = request.query_params.get("name")
        if name:
            members = members.filter(name__icontains=name)

        house = request.query_params.get("house")
        if house:
            members = members.filter(house_name__icontains=house)

        family_name = request.query_params.get("family")
        if family_name:
            members = members.filter(family__family_name__icontains=family_name)

        phone = request.query_params.get("phone")
        if phone:
            members = members.filter(
                Q(mobile_no__icontains=phone) | Q(phone_no__icontains=phone)
            )

        age_min = request.query_params.get("age_min")
        if age_min:
            members = members.filter(age__gte=age_min)

        age_max = request.query_params.get("age_max")
        if age_max:
            members = members.filter(age__lte=age_max)

        # -------------------------
        # Sort: oldest first (age descending), nulls last
        # -------------------------
        order = request.query_params.get("order", "desc")
        if order == "asc":
            members = members.order_by(F("age").asc(nulls_last=True), "name")
        else:
            members = members.order_by(F("age").desc(nulls_last=True), "name")

        serializer = MemberDirectorySerializer(members, many=True)

        return Response({
            "total_members": members.count(),
            "members": serializer.data,
        })
    
class MemberPhoneDirectoryAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church

        members = Member.objects.filter(
            church=church,
            is_active=True,
            expired=False,
        ).select_related("family", "ward", "grade", "relationship")

        # -------------------------
        # Filters
        # -------------------------
        name = request.query_params.get("name")
        if name:
            members = members.filter(name__icontains=name)

        house = request.query_params.get("house")
        if house:
            members = members.filter(house_name__icontains=house)

        family_name = request.query_params.get("family")
        if family_name:
            members = members.filter(family__family_name__icontains=family_name)

        phone = request.query_params.get("phone")
        if phone:
            members = members.filter(
                Q(mobile_no__icontains=phone) | Q(phone_no__icontains=phone)
            )

        age_min = request.query_params.get("age_min")
        if age_min:
            members = members.filter(age__gte=age_min)

        age_max = request.query_params.get("age_max")
        if age_max:
            members = members.filter(age__lte=age_max)

        # -------------------------
        # Sort: alphabetical by name
        # -------------------------
        members = members.order_by("name")

        serializer = MemberDirectorySerializer(members, many=True)

        return Response({
            "total_members": members.count(),
            "members": serializer.data,
        })



# ============================================================
# MEMBER DETAIL VIEW - With nested relationships
# ============================================================

class MemberDetailView(APIView):
    """
    Get detailed member information with nested relationship objects.
    This resolves foreign keys to their display names.
    """
    permission_classes = [IsAuthenticated, IsChurchUser]
    
    def get(self, request, pk):
        try:
            member = Member.objects.select_related(
                'family', 'ward', 'grade', 'relationship'
            ).get(
                pk=pk,
                church=request.user.church
            )
        except Member.DoesNotExist:
            return Response(
                {"detail": "Member not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"detail": f"Error fetching member: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            serializer = MemberDetailSerializer(
                member, 
                context={'request': request}
            )
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error serializing member: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# ============================================================
# LEGACY BAPTISM VIEWS
# ============================================================

class LegacyBaptismListCreateAPIView(ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = LegacyBaptismSerializer

    def get_queryset(self):
        return (
            LegacyBaptism.objects
            .filter(church=self.request.user.church)
            .order_by("-date_of_baptism")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def list(self, request, *args, **kwargs):
        """Use lightweight serializer for list view."""
        queryset = self.get_queryset()

        # Optional filters
        name = request.query_params.get("name")
        if name:
            queryset = queryset.filter(name__icontains=name)

        year = request.query_params.get("year")
        if year:
            queryset = queryset.filter(date_of_baptism__year=year)

        serializer = LegacyBaptismListSerializer(
            queryset, many=True
        )
        return Response({
            "count": queryset.count(),
            "results": serializer.data
        })


class LegacyBaptismDetailAPIView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = LegacyBaptismSerializer

    def get_queryset(self):
        return LegacyBaptism.objects.filter(
            church=self.request.user.church
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context


# ============================================================
# LEGACY MARRIAGE VIEWS
# ============================================================

class LegacyMarriageListCreateAPIView(ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = LegacyMarriageSerializer

    def get_queryset(self):
        return (
            LegacyMarriage.objects
            .filter(church=self.request.user.church)
            .order_by("-date")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        name = request.query_params.get("name")
        if name:
            queryset = queryset.filter(
                Q(groom_name__icontains=name) |
                Q(bride_name__icontains=name)
            )

        year = request.query_params.get("year")
        if year:
            queryset = queryset.filter(date__year=year)

        serializer = LegacyMarriageListSerializer(
            queryset, many=True
        )
        return Response({
            "count": queryset.count(),
            "results": serializer.data
        })


class LegacyMarriageDetailAPIView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = LegacyMarriageSerializer

    def get_queryset(self):
        return LegacyMarriage.objects.filter(
            church=self.request.user.church
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context


# ============================================================
# LEGACY DEATH VIEWS
# ============================================================

class LegacyDeathListCreateAPIView(ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = LegacyDeathSerializer

    def get_queryset(self):
        return (
            LegacyDeath.objects
            .filter(church=self.request.user.church)
            .order_by("-died_on")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        name = request.query_params.get("name")
        if name:
            queryset = queryset.filter(name__icontains=name)

        year = request.query_params.get("year")
        if year:
            queryset = queryset.filter(died_on__year=year)

        serializer = LegacyDeathListSerializer(
            queryset, many=True
        )
        return Response({
            "count": queryset.count(),
            "results": serializer.data
        })


class LegacyDeathDetailAPIView(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = LegacyDeathSerializer

    def get_queryset(self):
        return LegacyDeath.objects.filter(
            church=self.request.user.church
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

# ============================================================
# RECEIPTS
# ============================================================


class ReceiptListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = ReceiptMasterSerializer

    def get_queryset(self):
        qs = (
            ReceiptMaster.objects
            .filter(church=self.request.user.church)
            .select_related("member", "bank_account")
            .prefetch_related("lines", "lines__ledger")
            .order_by("-receipt_date", "-id")
        )

        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(receipt_number__icontains=search) |
                Q(member__name__icontains=search) |
                Q(non_member_name__icontains=search)
            )

        date_from = self.request.query_params.get("from")
        if date_from:
            qs = qs.filter(receipt_date__gte=date_from)

        date_to = self.request.query_params.get("to")
        if date_to:
            qs = qs.filter(receipt_date__lte=date_to)

        payment_type = self.request.query_params.get("payment_type")
        if payment_type and payment_type != "ALL":
            qs = qs.filter(payment_type=payment_type)

        status_param = self.request.query_params.get("status")
        if status_param == "POSTED":
            qs = qs.filter(is_cancelled=False)
        elif status_param == "CANCELLED":
            qs = qs.filter(is_cancelled=True)

        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        serializer = ReceiptMasterListSerializer(
            queryset,
            many=True,
            context={"request": request}
        )

        return Response({
            "count": queryset.count(),
            "results": serializer.data,
        })


class ReceiptDetailAPIView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = ReceiptMasterSerializer

    def get_queryset(self):
        return (
            ReceiptMaster.objects
            .filter(church=self.request.user.church)
            .select_related("member", "bank_account")
            .prefetch_related("lines", "lines__ledger")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context


class ReceiptCancelAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):
        try:
            receipt = ReceiptMaster.objects.get(
                pk=pk,
                church=request.user.church
            )
        except ReceiptMaster.DoesNotExist:
            return Response(
                {"detail": "Receipt not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if receipt.is_cancelled:
            return Response(
                {"detail": "This receipt is already cancelled."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ReceiptCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            receipt.is_cancelled = True
            receipt.cancel_reason = serializer.validated_data["cancel_reason"]
            receipt.cancel_remarks = serializer.validated_data["cancel_remarks"]
            receipt.cancelled_at = timezone.now()

            receipt.save(update_fields=[
                "is_cancelled",
                "cancel_reason",
                "cancel_remarks",
                "cancelled_at",
                "updated_at",
            ])

            receipt.reverse_ledger_entry()

        return Response(
            {
                "detail": "Receipt cancelled successfully.",
                "receipt_id": receipt.id,
                "receipt_number": receipt.receipt_number,
            },
            status=status.HTTP_200_OK
        )



# ============================================================
# REPORTS â€” MEMBER LEDGER
# ============================================================

class MemberLedgerReportAPIView(APIView):
    """
    GET /api/registry/reports/member-ledger/?member=<id>&from=&to=
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        from decimal import Decimal
        from django.db.models import Sum

        church = request.user.church
        member_id = request.query_params.get("member")
        date_from = request.query_params.get("from")
        date_to = request.query_params.get("to")

        if not member_id:
            return Response({"detail": "member is required."}, status=400)

        try:
            member = Member.objects.get(id=member_id, church=church)
        except Member.DoesNotExist:
            return Response({"detail": "Member not found."}, status=404)

        # ----- Opening balance: all ReceiptLines for this member BEFORE date_from
        opening_qs = ReceiptLine.objects.filter(
            receipt__church=church,
            receipt__member=member,
            receipt__is_cancelled=False,
        )
        if date_from:
            opening_qs = opening_qs.filter(receipt__receipt_date__lt=date_from)

        # âœ… In a member account, payments (receipts) are CREDITS
        opening_credit = opening_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")

        # ----- Rows in range
        rows_qs = (
            ReceiptLine.objects
            .filter(
                receipt__church=church,
                receipt__member=member,
                receipt__is_cancelled=False,
            )
            .select_related("receipt", "receipt__bank_account", "ledger")
            .order_by("receipt__receipt_date", "receipt_id", "id")
        )
        if date_from:
            rows_qs = rows_qs.filter(receipt__receipt_date__gte=date_from)
        if date_to:
            rows_qs = rows_qs.filter(receipt__receipt_date__lte=date_to)

        rows = []
        total_credit = Decimal("0")
        total_debit = Decimal("0")

        for line in rows_qs:
            rcp = line.receipt
            amount = line.amount or Decimal("0")

            # âœ… Receipts are Credits to the member's account
            credit = amount
            debit = Decimal("0")
            total_credit += amount

            # Cash / Bank label
            if rcp.payment_type == "CASH":
                cash_bank = "Cash Account"
            elif rcp.bank_account:
                cash_bank = (
                    getattr(rcp.bank_account, "display_name", None)
                    or rcp.bank_account.bank_name
                )
            else:
                cash_bank = "Bank Account"

            rows.append({
                "id": line.id,
                "date": rcp.receipt_date.isoformat() if rcp.receipt_date else None,
                "voucher": rcp.receipt_number or "",
                "ledger_name": line.ledger.ledger_name,
                "cash_bank": cash_bank,
                "credit": float(credit),
                "debit": float(debit),
            })

        # Opening + Credits - Debits
        closing = opening_credit + total_credit - total_debit

        return Response({
            "member": {
                "id": member.id,
                "name": member.name,
                "family_name": member.family.family_name if member.family else "",
            },
            "from": date_from,
            "to": date_to,
            "opening_balance": float(opening_credit),
            "rows": rows,
            "totals": {
                "credit": float(total_credit),
                "debit": float(total_debit),
                "closing": float(closing),
            },
        })


# ============================================================
# REPORTS â€” INCOME & EXPENDITURE
# ============================================================
from .statutory_schedule import INCOME_SCHEDULE, EXPENDITURE_SCHEDULE
class IncomeExpenditureReportAPIView(APIView):
    """
    Legacy tree-based Income & Expenditure report.

    GET /api/registry/reports/income-expenditure/?from=&to=&mode=Summary|Detailed

    Kept for backward compatibility. New UI uses
    IncomeExpenditureStatutoryAPIView instead.
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    INCOME_ROOTS = ["II. Revenue Receipts", "III. Inter Church / Unit Accounts"]
    EXPENSE_ROOTS = ["V. Inter Church / Unit Payments", "VI. Revenue Payments"]

    # Statutory adjustment ledgers â€” handled at the report level,
    # never summed into the tree. Names must match DEFAULT_LEDGERS exactly.
    ADJUSTMENT_LEDGER_NAMES = (
        "Advance for next year",        # 2214 (LIABILITY)
        "Subscription Receivable",      # 2215 (ASSET)
    )

    def get(self, request):
        church = request.user.church
        date_from = request.query_params.get("from")
        date_to = request.query_params.get("to")
        mode = (request.query_params.get("mode") or "Summary").lower()
        is_detailed = mode == "detailed"

        income = self._build_tree(
            church, self.INCOME_ROOTS, date_from, date_to, is_detailed, "INCOME"
        )
        expenditure = self._build_tree(
            church, self.EXPENSE_ROOTS, date_from, date_to, is_detailed, "EXPENSE"
        )

        # Statutory adjustment for Members Subscriptions
        sub_adj = self._subscription_adjustment(church, date_from, date_to)
        if sub_adj is not None and abs(sub_adj["net_delta"]) > 0.004:
            self._apply_subscription_adjustment(income, sub_adj)

        total_income = round(sum(g["amount"] for g in income), 2)
        total_expenditure = round(sum(g["amount"] for g in expenditure), 2)
        net = round(total_income - total_expenditure, 2)

        return Response({
            "from": date_from,
            "to": date_to,
            "mode": "Detailed" if is_detailed else "Summary",
            "income": income,
            "expenditure": expenditure,
            "total_income": total_income,
            "total_expenditure": total_expenditure,
            "net_surplus": net,
            "is_surplus": net >= 0,
        })

    # =========================================================
    # SUBSCRIPTION ADJUSTMENT
    # =========================================================

    def _subscription_adjustment(self, church, date_from, date_to):
        from django.db.models import Sum, Q

        def _movement(ledger_name):
            qs = LedgerEntry.objects.filter(
                church=church,
                ledger__ledger_name=ledger_name,
                is_cancelled=False,
                is_reversal=False,
            )
            if date_from:
                qs = qs.filter(entry_date__gte=date_from)
            if date_to:
                qs = qs.filter(entry_date__lte=date_to)

            agg = qs.aggregate(
                debits=Sum("amount", filter=Q(entry_type="DEBIT")),
                credits=Sum("amount", filter=Q(entry_type="CREDIT")),
            )
            return float(agg["debits"] or 0), float(agg["credits"] or 0)

        d2214, c2214 = _movement("Advance for next year")
        d2215, c2215 = _movement("Subscription Receivable")

        adv_delta = d2214 - c2214
        rec_delta = d2215 - c2215

        net = adv_delta + rec_delta
        if abs(net) < 0.004:
            return None

        return {
            "advance_delta": round(adv_delta, 2),
            "receivable_delta": round(rec_delta, 2),
            "net_delta": round(net, 2),
        }

    def _apply_subscription_adjustment(self, income_tree, adj):
        def _walk(nodes):
            for node in nodes:
                if node.get("group_name") == "Members Subscriptions":
                    node["amount"] = round(node["amount"] + adj["net_delta"], 2)
                    node["subscription_adjustment"] = {
                        "advance_for_next_year": adj["advance_delta"],
                        "subscription_receivable": adj["receivable_delta"],
                        "net": adj["net_delta"],
                    }
                    return True
                if _walk(node.get("children", [])):
                    return True
            return False

        found = _walk(income_tree)

        if found:
            def _recompute(nodes):
                for node in nodes:
                    _recompute(node.get("children", []))
                    if node.get("children"):
                        node["amount"] = round(
                            sum(c["amount"] for c in node["children"]), 2
                        )
            _recompute(income_tree)

    # =========================================================
    # TREE BUILDERS
    # =========================================================

    def _build_tree(self, church, root_names, date_from, date_to, is_detailed, side):
        roots = AccountGroupMaster.objects.filter(
            church=church, group_name__in=root_names,
        ).order_by("group_name")

        result = []
        for root in roots:
            root_total = self._sum_group(church, root, date_from, date_to, side)
            result.append({
                "group_name": root.group_name,
                "amount": root_total,
                "children": self._build_children(
                    church, root, date_from, date_to, is_detailed, side
                ),
            })
        return result

    def _build_children(self, church, parent_group, date_from, date_to, is_detailed, side):
        children = AccountGroupMaster.objects.filter(
            church=church, under_group=parent_group,
        ).order_by("group_name")

        nodes = []
        for child in children:
            child_total = self._sum_group(church, child, date_from, date_to, side)
            node = {
                "group_name": child.group_name,
                "amount": child_total,
                "children": self._build_children(
                    church, child, date_from, date_to, is_detailed, side
                ),
            }
            if is_detailed and not node["children"]:
                node["ledgers"] = self._ledger_breakdown(
                    church, child, date_from, date_to, side
                )
            nodes.append(node)
        return nodes

    def _sum_group(self, church, group, date_from, date_to, side):
        from django.db.models import Sum, Q

        group_ids = [group.id]
        queue = [group]
        while queue:
            current = queue.pop()
            subs = AccountGroupMaster.objects.filter(
                church=church, under_group=current,
            ).values_list("id", flat=True)
            for sid in subs:
                group_ids.append(sid)
                queue.append(AccountGroupMaster.objects.get(id=sid))

        qs = LedgerEntry.objects.filter(
            church=church,
            ledger__account_group_id__in=group_ids,
            is_cancelled=False,
            is_reversal=False,
        )
        qs = qs.exclude(ledger__ledger_name__in=self.ADJUSTMENT_LEDGER_NAMES)
        if date_from:
            qs = qs.filter(entry_date__gte=date_from)
        if date_to:
            qs = qs.filter(entry_date__lte=date_to)

        agg = qs.aggregate(
            debits=Sum("amount", filter=Q(entry_type="DEBIT")),
            credits=Sum("amount", filter=Q(entry_type="CREDIT")),
        )
        debits = float(agg["debits"] or 0)
        credits = float(agg["credits"] or 0)

        if side == "INCOME":
            return round(credits - debits, 2)
        return round(debits - credits, 2)

    def _ledger_breakdown(self, church, group, date_from, date_to, side):
        from django.db.models import Sum, Q

        ledgers = AccountLedgerMaster.objects.filter(
            church=church, account_group=group, status=True,
        ).exclude(
            ledger_name__in=self.ADJUSTMENT_LEDGER_NAMES
        ).order_by("ledger_code")

        out = []
        for led in ledgers:
            qs = LedgerEntry.objects.filter(
                church=church, ledger=led,
                is_cancelled=False, is_reversal=False,
            )
            if date_from:
                qs = qs.filter(entry_date__gte=date_from)
            if date_to:
                qs = qs.filter(entry_date__lte=date_to)

            agg = qs.aggregate(
                debits=Sum("amount", filter=Q(entry_type="DEBIT")),
                credits=Sum("amount", filter=Q(entry_type="CREDIT")),
            )
            debits = float(agg["debits"] or 0)
            credits = float(agg["credits"] or 0)

            if side == "INCOME":
                amt = round(credits - debits, 2)
            else:
                amt = round(debits - credits, 2)

            out.append({
                "ledger_name": led.ledger_name,
                "amount": amt,
                "code": led.ledger_code or "",
            })

        return out

# ============================================================
# REPORTS â€” INCOME & EXPENDITURE (STATUTORY FIXED SCHEDULE)
# ============================================================


class IncomeExpenditureStatutoryAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church

        date_from = request.query_params.get("from")
        date_to = request.query_params.get("to")
        prev_from = request.query_params.get("prev_from")
        prev_to = request.query_params.get("prev_to")

        # --------------------------------------------------
        # BUILD SCHEDULES
        # --------------------------------------------------
        income_rows = self._build(
            church,
            INCOME_SCHEDULE,
            date_from,
            date_to,
            prev_from,
            prev_to,
            side="INCOME",
        )

        exp_rows = self._build(
            church,
            EXPENDITURE_SCHEDULE,
            date_from,
            date_to,
            prev_from,
            prev_to,
            side="EXPENSE",
        )

        # --------------------------------------------------
        # GET UNADJUSTED GRAND TOTALS
        # --------------------------------------------------
        def get_grand_total(rows):
            for row in rows:
                if row["row_type"] == "grand_total":
                    return (
                        round(row["current_year"], 2),
                        round(row["previous_year"], 2),
                    )
            return 0.0, 0.0

        total_income, prev_income = get_grand_total(income_rows)
        total_exp, prev_exp = get_grand_total(exp_rows)

        # --------------------------------------------------
        # SURPLUS / DEFICIT
        # --------------------------------------------------
        net = round(total_income - total_exp, 2)
        prev_net = round(prev_income - prev_exp, 2)

        is_surplus = net >= 0

        current_surplus = round(max(net, 0), 2)
        current_deficit = round(max(-net, 0), 2)

        previous_surplus = round(max(prev_net, 0), 2)
        previous_deficit = round(max(-prev_net, 0), 2)

        # --------------------------------------------------
        # INCOME: DEFICIT 2999 AND BALANCED TOTAL
        # --------------------------------------------------
        for row in income_rows:
            if row["code"] == "2999":
                row["current_year"] = current_deficit
                row["previous_year"] = previous_deficit

            elif row["row_type"] == "grand_total_balanced":
                row["current_year"] = round(
                    total_income + current_deficit, 2
                )
                row["previous_year"] = round(
                    prev_income + previous_deficit, 2
                )

        # --------------------------------------------------
        # EXPENDITURE: SURPLUS 4999 AND BALANCED TOTAL
        # --------------------------------------------------
        for row in exp_rows:
            if row["code"] == "4999":
                row["current_year"] = current_surplus
                row["previous_year"] = previous_surplus

            elif row["row_type"] == "grand_total_balanced":
                row["current_year"] = round(
                    total_exp + current_surplus, 2
                )
                row["previous_year"] = round(
                    prev_exp + previous_surplus, 2
                )

        # --------------------------------------------------
        # RESPONSE
        # --------------------------------------------------
        return Response({
            "from": date_from,
            "to": date_to,
            "prev_from": prev_from,
            "prev_to": prev_to,
            "income": income_rows,
            "expenditure": exp_rows,
            "total_income": round(total_income, 2),
            "total_expenditure": round(total_exp, 2),
            "net": net,
            "is_surplus": is_surplus,
            "current_surplus": current_surplus,
            "current_deficit": current_deficit,
            "previous_surplus": previous_surplus,
            "previous_deficit": previous_deficit,
        })

    
    
    # ======================================================
    # BUILD STATUTORY SCHEDULE
    # ======================================================
    def _build(
        self,
        church,
        schedule,
        date_from,
        date_to,
        prev_from,
        prev_to,
        side,
    ):
        from django.db.models import Sum, Q
        from .models import LedgerEntry

        # ==================================================
        # LEDGER MOVEMENT
        # ==================================================
        def movement(code, db_key, d1, d2, parent_group_code=None):

            try:
                code_int = int(code)
            except (ValueError, TypeError):
                code_int = None

            qs = LedgerEntry.objects.filter(
                church=church,
                is_cancelled=False,
                is_reversal=False,
                ledger__ledger_nature=side,
            )

            # ----------------------------------------------
            # MATCH LEDGER CODE
            # ----------------------------------------------
            if code_int is not None:

                if len(str(abs(code_int))) == 4:
                    qs = qs.filter(
                        Q(ledger__ledger_code=code_int)
                        | Q(ledger__ledger_code=code_int * 100)
                    )
                else:
                    qs = qs.filter(
                        ledger__ledger_code=code_int
                    )

            # ----------------------------------------------
            # MATCH LEDGER NAME AND PARENT GROUP
            # ----------------------------------------------
            elif db_key:

                qs = qs.filter(
                    ledger__ledger_name=db_key
                )

                if parent_group_code is not None:

                    try:
                        parent_code_int = int(parent_group_code)
                    except (ValueError, TypeError):
                        parent_code_int = None

                    if (
                        parent_code_int is not None
                        and len(str(abs(parent_code_int))) == 4
                    ):
                        qs = qs.filter(
                            Q(
                                ledger__account_group__account_code=parent_code_int
                            )
                            |
                            Q(
                                ledger__account_group__account_code=parent_code_int * 100
                            )
                        )
                    else:
                        qs = qs.filter(
                            ledger__account_group__account_code=parent_group_code
                        )

            else:
                return 0.0

            # ----------------------------------------------
            # DATE FILTERS
            # ----------------------------------------------
            if d1:
                qs = qs.filter(
                    entry_date__gte=d1
                )

            if d2:
                qs = qs.filter(
                    entry_date__lte=d2
                )

            # ----------------------------------------------
            # CALCULATE MOVEMENT
            # ----------------------------------------------
            agg = qs.aggregate(
                debits=Sum(
                    "amount",
                    filter=Q(entry_type="DEBIT"),
                ),
                credits=Sum(
                    "amount",
                    filter=Q(entry_type="CREDIT"),
                ),
            )

            debits = float(agg.get("debits") or 0)
            credits = float(agg.get("credits") or 0)

            if side == "INCOME":
                return round(credits - debits, 2)

            return round(debits - credits, 2)

        # ==================================================
        # GST SCHEDULE KEY MAPPING
        # ==================================================
        gst_schedule_keys = {
            "Parish Hall - GST Applicable Income",
            "Parish Hall - GST Not Applicable Income",
            "Commercial Building - GST Applicable Income",
            "Commercial Building - GST Not Applicable Income",
        }

        # ==================================================
        # PROCESS SCHEDULE
        # ==================================================
        rows = []

        section_cur = {}
        section_prev = {}

        group_cur = {}
        group_prev = {}

        active_groups = []
        previous_letter = None

        for letter, code, name, depth, rtype, key in schedule:

            # ----------------------------------------------
            # RESET GROUPS WHEN SECTION CHANGES
            # ----------------------------------------------
            if letter and letter != previous_letter:
                active_groups = []

            if letter:
                previous_letter = letter

            cur = 0.0
            prev = 0.0

            # ----------------------------------------------
            # GROUP
            # ----------------------------------------------
            if rtype == "group":

                active_groups = [
                    group
                    for group in active_groups
                    if group["depth"] < depth
                ]

                group_id = (
                    letter,
                    key or name,
                    code,
                )

                group_cur[group_id] = 0.0
                group_prev[group_id] = 0.0

                active_groups.append({
                    "id": group_id,
                    "code": code,
                    "name": key or name,
                    "depth": depth,
                })

            # ----------------------------------------------
            # LEDGER / ADJUSTMENT
            # ----------------------------------------------
            elif rtype in ("ledger", "adjustment"):

                if str(code) in ("2999", "4999"):

                    cur = 0.0
                    prev = 0.0

                else:

                    parent_group_code = (
                        active_groups[-1]["code"]
                        if active_groups
                        else None
                    )

                    # --------------------------------------
                    # RESOLVE DATABASE LEDGER NAME
                    # --------------------------------------
                    movement_key = key

                    if key in gst_schedule_keys:
                        movement_key = name

                    # --------------------------------------
                    # CURRENT YEAR MOVEMENT
                    # --------------------------------------
                    cur = movement(
                        code,
                        movement_key,
                        date_from,
                        date_to,
                        parent_group_code,
                    )

                    # --------------------------------------
                    # PREVIOUS YEAR MOVEMENT
                    # --------------------------------------
                    prev = (
                        movement(
                            code,
                            movement_key,
                            prev_from,
                            prev_to,
                            parent_group_code,
                        )
                        if (prev_from or prev_to)
                        else 0.0
                    )

                    cur = float(cur or 0)
                    prev = float(prev or 0)

                    # --------------------------------------
                    # SPECIAL ADJUSTMENT
                    # --------------------------------------
                    if str(code) == "2214":

                        cur = (
                            0.0
                            if round(cur, 2) == 0
                            else -cur
                        )

                        prev = (
                            0.0
                            if round(prev, 2) == 0
                            else -prev
                        )

                    # --------------------------------------
                    # ACCUMULATE GROUP TOTALS
                    # --------------------------------------
                    for group in active_groups:

                        group_id = group["id"]

                        group_cur[group_id] = (
                            float(
                                group_cur.get(group_id, 0.0) or 0
                            )
                            + cur
                        )

                        group_prev[group_id] = (
                            float(
                                group_prev.get(group_id, 0.0) or 0
                            )
                            + prev
                        )

                    # --------------------------------------
                    # ACCUMULATE SECTION TOTALS
                    # --------------------------------------
                    if letter:

                        section_cur[letter] = (
                            float(
                                section_cur.get(letter, 0.0) or 0
                            )
                            + cur
                        )

                        section_prev[letter] = (
                            float(
                                section_prev.get(letter, 0.0) or 0
                            )
                            + prev
                        )

            # ----------------------------------------------
            # SUBTOTAL
            # ----------------------------------------------
            elif rtype == "subtotal":

                matching_group = next(
                    (
                        group
                        for group in reversed(active_groups)
                        if group["name"] == key
                    ),
                    None,
                )

                if matching_group:

                    group_id = matching_group["id"]

                    cur = float(
                        group_cur.get(group_id, 0.0) or 0
                    )

                    prev = float(
                        group_prev.get(group_id, 0.0) or 0
                    )

                    closing_depth = matching_group["depth"]

                    active_groups = [
                        group
                        for group in active_groups
                        if group["depth"] < closing_depth
                    ]

                else:

                    cur = float(
                        section_cur.get(letter, 0.0) or 0
                    )

                    prev = float(
                        section_prev.get(letter, 0.0) or 0
                    )

            # ----------------------------------------------
            # TOTAL
            # ----------------------------------------------
            elif rtype == "total":

                matching_group = None

                # ------------------------------------------
                # TOTAL_GROUP_XXXX KEY
                # ------------------------------------------
                if key and str(key).startswith("TOTAL_GROUP_"):

                    target_code = str(key).replace(
                        "TOTAL_GROUP_", "",
                        1,
                    )

                    matching_group = next(
                        (
                            group
                            for group in reversed(active_groups)
                            if str(group["code"]) == target_code
                        ),
                        None,
                    )

                # ------------------------------------------
                # NAME-BASED GROUP MATCH
                # ------------------------------------------
                if matching_group is None:

                    matching_group = next(
                        (
                            group
                            for group in reversed(active_groups)
                            if group["name"] == key
                        ),
                        None,
                    )

                # ------------------------------------------
                # GROUP TOTAL OR SECTION TOTAL
                # ------------------------------------------
                if matching_group:

                    group_id = matching_group["id"]

                    cur = float(
                        group_cur.get(group_id, 0.0) or 0
                    )

                    prev = float(
                        group_prev.get(group_id, 0.0) or 0
                    )

                else:

                    cur = float(
                        section_cur.get(letter, 0.0) or 0
                    )

                    prev = float(
                        section_prev.get(letter, 0.0) or 0
                    )

            # ----------------------------------------------
            # GRAND TOTAL
            # ----------------------------------------------
            elif rtype == "grand_total":

                cur = round(
                    sum(
                        float(value or 0)
                        for value in section_cur.values()
                    ),
                    2,
                )

                prev = round(
                    sum(
                        float(value or 0)
                        for value in section_prev.values()
                    ),
                    2,
                )

            # ----------------------------------------------
            # BALANCED GRAND TOTAL
            # ----------------------------------------------
            elif rtype == "grand_total_balanced":

                cur = 0.0
                prev = 0.0

            # ----------------------------------------------
            # OTHER ROW TYPES
            # ----------------------------------------------
            else:

                cur = 0.0
                prev = 0.0

            # ----------------------------------------------
            # APPEND ROW
            # ----------------------------------------------
            rows.append({
                "section": letter or "",
                "code": code,
                "name": name,
                "depth": depth,
                "row_type": rtype,
                "current_year": round(
                    float(cur or 0),
                    2,
                ),
                "previous_year": round(
                    float(prev or 0),
                    2,
                ),
            })

        return rows

# ============================================================
# REPORTS â€” DONATION REGISTER
# ============================================================

class DonationRegisterReportAPIView(APIView):
    """
    GET /api/registry/reports/donation-register/?from=&to=&member_id=&ledger_id=&mode=&sort=
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church

        date_from = request.query_params.get("from")
        date_to = request.query_params.get("to")
        member_id = request.query_params.get("member_id")
        ledger_id = request.query_params.get("ledger_id")
        mode = request.query_params.get("mode")
        sort = request.query_params.get("sort") or "Newest First"

        # ------ find donation group IDs (recursively) ------
        # Dynamically find groups with "Donation" or "Offering" in the name
        donation_root_ids = list(
            AccountGroupMaster.objects.filter(
                church=church,
                group_name__icontains="donation",
            ).values_list("id", flat=True)
        ) + list(
            AccountGroupMaster.objects.filter(
                church=church,
                group_name__icontains="offering",
            ).values_list("id", flat=True)
        )

        if not donation_root_ids:
            return Response({
                "from": date_from,
                "to": date_to,
                "rows": [],
                "total": 0,
            })

        all_group_ids = list(set(donation_root_ids))
        queue = list(set(donation_root_ids))

        while queue:
            gid = queue.pop()
            subs = AccountGroupMaster.objects.filter(
                church=church, under_group_id=gid
            ).values_list("id", flat=True)
            for s in subs:
                if s not in all_group_ids:
                    all_group_ids.append(s)
                    queue.append(s)

        # ------ query ReceiptLines ------
        qs = (
            ReceiptLine.objects
            .filter(
                receipt__church=church,
                receipt__is_cancelled=False,
                ledger__account_group_id__in=all_group_ids,
            )
            .select_related(
                "receipt",
                "receipt__member",
                "receipt__member__family",
                "receipt__bank_account",
                "ledger",
            )
        )

        if date_from:
            qs = qs.filter(receipt__receipt_date__gte=date_from)
        if date_to:
            qs = qs.filter(receipt__receipt_date__lte=date_to)
        if member_id:
            qs = qs.filter(receipt__member_id=member_id)
        if ledger_id:
            qs = qs.filter(ledger_id=ledger_id)
            
        # âœ… Correct mode filtering (Cash vs Bank)
        if mode:
            if mode == "CASH":
                qs = qs.filter(receipt__payment_type="CASH")
            else:
                qs = qs.filter(receipt__transaction_type=mode)

        # sort
        if sort == "Oldest First":
            qs = qs.order_by("receipt__receipt_date", "id")
        elif sort == "Amount (High to Low)":
            qs = qs.order_by("-amount")
        elif sort == "Amount (Low to High)":
            qs = qs.order_by("amount")
        else:  # Newest First
            qs = qs.order_by("-receipt__receipt_date", "-id")

        rows = []
        total = 0.0

        for line in qs:
            rcp = line.receipt

            # payment mode label
            if rcp.payment_type == "CASH":
                payment_mode = "Cash"
            else:
                payment_mode = (
                    rcp.get_transaction_type_display()
                    if rcp.transaction_type
                    else "Bank Transfer"
                )

            amount = float(line.amount or 0)
            total += amount

            rows.append({
                "id": line.id,
                "date": rcp.receipt_date.isoformat() if rcp.receipt_date else None,
                "receipt_number": rcp.receipt_number or "",
                "donor_name": rcp.member.name if rcp.member else "Anonymous",
                "family_name": (
                    rcp.member.family.family_name
                    if rcp.member and rcp.member.family
                    else "â€”"
                ),
                "donation_type": line.ledger.ledger_name,
                "payment_mode": payment_mode,
                "reference_number": rcp.ref_no or "â€”",
                "amount": amount,
            })

        return Response({
            "from": date_from,
            "to": date_to,
            "rows": rows,
            "total": total,
        })


# ============================================================
# SUBSCRIPTION HELPERS
# ============================================================

def _month_range(date_from_str, date_to_str):
    """Return (month_start, month_end) as date objects."""
    from datetime import date as _date

    def parse(s, default):
        if not s:
            return default
        try:
            y, m, d = map(int, s.split("-"))
            return _date(y, m, d)
        except Exception:
            return default

    today = _date.today()
    month_start = parse(date_from_str, today.replace(day=1))
    month_end = parse(date_to_str, today)

    return month_start, month_end


# ============================================================
# SUBSCRIPTION HELPERS (Replace existing with this)
# ============================================================
def _subscriptions_by_grade(church):
    """Return {grade_id: [Subscription, ...]} for the church."""
    subs = Subscription.objects.filter(
        church=church, is_cancelled=False
    ).select_related("grade", "ledger")

    out = {}
    for s in subs:
        out.setdefault(s.grade_id, []).append(s)
    return out

def _get_paid_amount(church, member, ledger, month_start, month_end):
    """Sum of all receipt line amounts for this member + ledger in range."""
    from django.db.models import Sum

    qs = ReceiptLine.objects.filter(
        receipt__church=church,
        receipt__member=member,
        receipt__is_cancelled=False,
        ledger=ledger,
        receipt__receipt_date__gte=month_start,
        receipt__receipt_date__lte=month_end,
    )
    return qs.aggregate(t=Sum("amount"))["t"] or 0

# ============================================================
# REPORTS â€” SUBSCRIPTION DUE LIST
# ============================================================

class SubscriptionDueListAPIView(APIView):
    """
    Ward-grouped list of members whose subscription is not fully paid
    for the requested month, pivoted dynamically by Ledger.
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        from decimal import Decimal

        church = request.user.church
        date_from = request.query_params.get("from")
        date_to = request.query_params.get("to")
        ward_id = request.query_params.get("ward_id")
        member_id = request.query_params.get("member_id")

        month_start, month_end = _month_range(date_from, date_to)
        subs_by_grade = _subscriptions_by_grade(church)

        members = Member.objects.filter(
            church=church, is_active=True, expired=False
        ).select_related("ward", "family", "grade")

        if ward_id:
            members = members.filter(ward_id=ward_id)
        if member_id:
            members = members.filter(id=member_id)

        wards_map = {}
        all_ledgers = set()

        for member in members:
            subs = subs_by_grade.get(member.grade_id, [])
            if not subs:
                continue

            member_ledgers = {}
            total_due = Decimal("0")

            for s in subs:
                if not s.ledger:
                    continue

                # ðŸ›¡ï¸ FIX: Skip if the subscription hasn't started yet
                if s.start_date and s.start_date > month_end:
                    continue
                # ðŸ›¡ï¸ FIX: Skip if the subscription ended before this month
                if s.end_date and s.end_date < month_start:
                    continue

                # Prorate yearly subscriptions
                base_amount = Decimal(str(s.amount or 0))
                if s.billing_cycle == "YEARLY":
                    expected = base_amount / Decimal("12")
                else:
                    expected = base_amount

                paid = Decimal(str(
                    _get_paid_amount(
                        church, member, s.ledger, month_start, month_end
                    )
                ))
                
                # ðŸ›¡ï¸ If they paid more than expected, they have 0 due.
                remaining = max(Decimal("0"), expected - paid)

                # If they have 0 due, don't add this ledger to their list
                if remaining <= 0:
                    continue

                actual_ledger_name = s.ledger.ledger_name
                all_ledgers.add(actual_ledger_name)

                # Add to member's dynamic ledger dict
                member_ledgers[actual_ledger_name] = member_ledgers.get(actual_ledger_name, Decimal("0")) + remaining
                total_due += remaining

            # If they owe nothing across ALL subscriptions, skip them
            if total_due <= 0:
                continue

            ward_name = member.ward.ward_name if member.ward else "Unassigned"
            family_name = member.family.family_name if member.family else ""

            bucket = wards_map.setdefault(ward_name, {
                "ward": ward_name, "members": [], "_total": Decimal("0"),
            })

            first_sub = subs[0] if subs else None
            billing_cycle = first_sub.billing_cycle if first_sub else "MONTHLY"

            bucket["members"].append({
                "member_id": member.id,
                "name": member.name,
                "family_name": family_name,
                "house_name": member.house_name,
                "ledgers": {k: float(v) for k, v in member_ledgers.items()},
                "total_due": float(total_due),
                "billing_cycle": billing_cycle,
            })
            bucket["_total"] += total_due

        wards = []
        grand_total = Decimal("0")
        for wname in sorted(wards_map.keys()):
            b = wards_map[wname]
            wards.append({
                "ward": b["ward"],
                "member_count": len(b["members"]),
                "ward_total": float(b["_total"]),
                "members": b["members"],
            })
            grand_total += b["_total"]

        return Response({
            "from": month_start.isoformat(),
            "to": month_end.isoformat(),
            "wards": wards,
            "grand_total": float(grand_total),
            "ledgers": sorted(list(all_ledgers)),
        })
# ============================================================
# REPORTS â€” SUBSCRIPTION PAID LIST
# ============================================================

class SubscriptionPaidListAPIView(APIView):
    """
    Ward-grouped list of members who paid for subscriptions,
    charity, or diocese during the requested month.
    Pivots by Ledger Name.
    """
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        from decimal import Decimal

        church = request.user.church
        date_from = request.query_params.get("from")
        date_to = request.query_params.get("to")
        ward_id = request.query_params.get("ward_id")
        member_id = request.query_params.get("member_id")

        month_start, month_end = _month_range(date_from, date_to)

        lines = ReceiptLine.objects.filter(
            receipt__church=church,
            receipt__is_cancelled=False,
            receipt__receipt_date__gte=month_start,
            receipt__receipt_date__lte=month_end,
        ).select_related(
            "receipt", "receipt__member", "receipt__member__ward",
            "receipt__member__family", "ledger",
        )

        if ward_id:
            lines = lines.filter(receipt__member__ward_id=ward_id)
        if member_id:
            lines = lines.filter(receipt__member_id=member_id)

        wards_map = {}
        all_ledgers = set()

        for line in lines:
            member = line.receipt.member
            if not member:
                continue

            ledger_name = line.ledger.ledger_name
            all_ledgers.add(ledger_name)

            ward_name = member.ward.ward_name if member.ward else "Unassigned"
            family_name = member.family.family_name if member.family else ""

            bucket = wards_map.setdefault(ward_name, {
                "ward": ward_name, "by_member": {}, "_total": Decimal("0"),
            })

            mkey = member.id
            if mkey not in bucket["by_member"]:
                bucket["by_member"][mkey] = {
                    "member_id": member.id,
                    "name": member.name,
                    "family_name": family_name,
                    "house_name": member.house_name,
                    "ledgers": {},  # Dynamic dictionary for columns
                    "total_paid": Decimal("0"),
                }

            m = bucket["by_member"][mkey]
            amt = Decimal(str(line.amount or 0))
            
            # Add amount to the specific ledger name for this member
            m["ledgers"][ledger_name] = m["ledgers"].get(ledger_name, Decimal("0")) + amt
            m["total_paid"] += amt
            bucket["_total"] += amt

        wards = []
        grand_total = Decimal("0")
        
        for wname in sorted(wards_map.keys()):
            b = wards_map[wname]
            members = []
            for m in b["by_member"].values():
                ledgers_dict = {k: float(v) for k, v in m["ledgers"].items()}
                
                members.append({
                    "member_id": m["member_id"],
                    "name": m["name"],
                    "family_name": m["family_name"],
                    "house_name": m["house_name"],
                    "ledgers": ledgers_dict,
                    "total_paid": float(m["total_paid"]),
                })
            wards.append({
                "ward": b["ward"],
                "member_count": len(members),
                "ward_total": float(b["_total"]),
                "members": members,
            })
            grand_total += b["_total"]

        return Response({
            "from": month_start.isoformat(),
            "to": month_end.isoformat(),
            "wards": wards,
            "grand_total": float(grand_total),
            "ledgers": sorted(list(all_ledgers)), 
        })
    
# registry/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsChurchUser
from datetime import date
from .models import ReceiptLine, PaymentMaster

class ReceiptPaymentCombinedAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    CASH_LEDGERS = ["Cash in Hand"]
    BANK_LEDGERS = [
        "Balance in Savings Account",
        "Balance in Deposit Account",
        "Balance in Other Accounts",
    ]
    CASH_BANK_GROUP = "I. Opening Balances"

    def get(self, request):
        church = request.user.church
        date_from = self._parse_date(request.query_params.get("from"))
        date_to = self._parse_date(request.query_params.get("to"))

        if not date_from:
            date_from = date.today().replace(day=1)
        if not date_to:
            date_to = date.today()

        if date_to < date_from:
            return Response({"detail": "`to` cannot be earlier than `from`."}, status=400)

        opening_cash = self._side_balance(church, self.CASH_LEDGERS, date_from, inclusive=False)
        opening_bank = self._side_balance(church, self.BANK_LEDGERS, date_from, inclusive=False)
        closing_cash = self._side_balance(church, self.CASH_LEDGERS, date_to, inclusive=True)
        closing_bank = self._side_balance(church, self.BANK_LEDGERS, date_to, inclusive=True)

        opening_balance = round(opening_cash + opening_bank, 2)
        closing_balance = round(closing_cash + closing_bank, 2)

        receipts_data, total_income = self._build_receipt_tree(church, date_from, date_to)
        payments_data, total_expense = self._build_payment_tree(church, date_from, date_to)

        cash_dr, cash_cr = self._ledger_movement(church, self.CASH_LEDGERS, date_from, date_to)
        bank_dr, bank_cr = self._ledger_movement(church, self.BANK_LEDGERS, date_from, date_to)

        cash_receipts, bank_receipts = self._receipt_side_totals(church, date_from, date_to)
        cash_payments, bank_payments = self._payment_side_totals(church, date_from, date_to)
        cash_contra_net, bank_contra_net = self._contra_side_deltas(church, date_from, date_to)

        expected_closing = round(opening_balance + (cash_dr + bank_dr) - (cash_cr + bank_cr), 2)
        is_balanced = abs(expected_closing - closing_balance) < 0.01

        return Response({
            "from": date_from.isoformat(),
            "to": date_to.isoformat(),
            "receipts": receipts_data,
            "payments": payments_data,
            "summary": {
                "opening_balance": opening_balance,
                "opening_cash": opening_cash,
                "opening_bank": opening_bank,
                "total_income": total_income,
                "total_receipts": round(opening_balance + total_income, 2),
                "total_expense": total_expense,
                "closing_balance": closing_balance,
                "closing_cash": closing_cash,
                "closing_bank": closing_bank,
                "total_payments": round(total_expense + closing_balance, 2),
                "is_balanced": is_balanced,
                "cash_flow": {
                    "opening": opening_cash,
                    "receipts": cash_receipts,
                    "payments": cash_payments,
                    "contra_net": cash_contra_net,
                    "ledger_debits": round(cash_dr, 2),
                    "ledger_credits": round(cash_cr, 2),
                    "closing": closing_cash,
                },
                "bank_flow": {
                    "opening": opening_bank,
                    "receipts": bank_receipts,
                    "payments": bank_payments,
                    "contra_net": bank_contra_net,
                    "ledger_debits": round(bank_dr, 2),
                    "ledger_credits": round(bank_cr, 2),
                    "closing": closing_bank,
                },
                "expected_closing": expected_closing,
                "reconciliation_gap": round(closing_balance - expected_closing, 2),
            },
        })

    def _side_balance(self, church, target_ledgers, as_of_date, inclusive):
        ledgers = AccountLedgerMaster.objects.filter(
            church=church, ledger_name__in=target_ledgers, account_group__group_name=self.CASH_BANK_GROUP,
        )
        total = 0.0
        for ledger in ledgers:
            nature = (ledger.ledger_nature or "ASSET").upper()
            agg = ledger.entries.filter(
                is_cancelled=False, is_reversal=False,
            ).filter(
                Q(entry_date__lte=as_of_date) if inclusive else Q(entry_date__lt=as_of_date)
            ).aggregate(
                debits=Sum("amount", filter=Q(entry_type="DEBIT")),
                credits=Sum("amount", filter=Q(entry_type="CREDIT")),
            )
            dr, cr = float(agg["debits"] or 0), float(agg["credits"] or 0)
            op = float(ledger.op_balance or 0)
            total += (op + dr - cr) if nature in ("ASSET", "EXPENSE") else (op + cr - dr)
        return round(total, 2)

    def _ledger_movement(self, church, target_ledgers, date_from, date_to):
        qs = LedgerEntry.objects.filter(
            church=church, ledger__ledger_name__in=target_ledgers,
            ledger__account_group__group_name=self.CASH_BANK_GROUP,
            entry_date__gte=date_from, entry_date__lte=date_to,
            is_cancelled=False, is_reversal=False,
        )
        agg = qs.aggregate(
            debits=Sum("amount", filter=Q(entry_type="DEBIT")),
            credits=Sum("amount", filter=Q(entry_type="CREDIT")),
        )
        return float(agg["debits"] or 0), float(agg["credits"] or 0)

    def _receipt_side_totals(self, church, date_from, date_to):
        qs = ReceiptLine.objects.filter(
            receipt__church=church, receipt__is_cancelled=False,
            receipt__receipt_date__gte=date_from, receipt__receipt_date__lte=date_to,
            ledger__ledger_nature="INCOME",
        )
        cash = qs.filter(receipt__payment_type="CASH").aggregate(t=Sum("amount"))["t"] or 0
        bank = qs.exclude(receipt__payment_type="CASH").aggregate(t=Sum("amount"))["t"] or 0
        return float(cash), float(bank)

    def _payment_side_totals(self, church, date_from, date_to):
        qs = PaymentMaster.objects.filter(
            church=church, is_cancelled=False,
            payment_date__gte=date_from, payment_date__lte=date_to,
            account_ledger__ledger_nature__in=("EXPENSE", "ASSET", "LIABILITY"),
        )
        cash = qs.filter(payment_type="CASH").aggregate(t=Sum("amount"))["t"] or 0
        bank = qs.filter(payment_type="BANK").aggregate(t=Sum("amount"))["t"] or 0
        return float(cash), float(bank)

    def _contra_side_deltas(self, church, date_from, date_to):
        qs = ContraMaster.objects.filter(
            church=church, is_cancelled=False,
            contra_date__gte=date_from, contra_date__lte=date_to,
        ).prefetch_related("from_ledger", "to_ledger")
        cash, bank = 0.0, 0.0
        for c in qs:
            amt = float(c.amount or 0)
            if c.to_ledger and c.to_ledger.ledger_name in self.CASH_LEDGERS: cash += amt
            if c.to_ledger and c.to_ledger.ledger_name in self.BANK_LEDGERS: bank += amt
            if c.from_ledger and c.from_ledger.ledger_name in self.CASH_LEDGERS: cash -= amt
            if c.from_ledger and c.from_ledger.ledger_name in self.BANK_LEDGERS: bank -= amt
        return round(cash, 2), round(bank, 2)

    def _build_receipt_tree(self, church, date_from, date_to):
        # 1. Fetch all income roots (II and III)
        roots = AccountGroupMaster.objects.filter(
            church=church, group_name__in=["II. Revenue Receipts", "III. Inter Church / Unit Accounts"]
        ).order_by("account_code")

        groups = []
        total = 0.0
        for root in roots:
            root_node, root_amt = self._build_group_node(church, root, "INCOME", date_from, date_to)
            groups.append(root_node)
            total += root_amt

        return groups, round(total, 2)

    def _build_payment_tree(self, church, date_from, date_to):
        # 1. Fetch all payment roots (V, VI, VII)
        roots = AccountGroupMaster.objects.filter(
            church=church, group_name__in=["V. Inter Church / Unit Payments", "VI. Revenue Payments", "VII. Capital Payments"]
        ).order_by("account_code")

        groups = []
        total = 0.0
        for root in roots:
            root_node, root_amt = self._build_group_node(church, root, "EXPENSE", date_from, date_to)
            groups.append(root_node)
            total += root_amt

        return groups, round(total, 2)

    def _build_group_node(self, church, group, side, date_from, date_to):
        # Recursively build subgroups
        children = []
        group_total = 0.0
        
        sub_groups = AccountGroupMaster.objects.filter(
            church=church, under_group=group
        ).order_by("account_code")
        
        for sg in sub_groups:
            child_node, child_amt = self._build_group_node(church, sg, side, date_from, date_to)
            children.append(child_node)
            group_total += child_amt

        # Fetch ledgers for this specific group
        ledgers = []
        ledger_qs = AccountLedgerMaster.objects.filter(
            church=church, account_group=group, status=True
        ).order_by("ledger_code")
        
        for led in ledger_qs:
            qs = LedgerEntry.objects.filter(
                church=church, ledger=led, is_cancelled=False, is_reversal=False,
            )
            if date_from: qs = qs.filter(entry_date__gte=date_from)
            if date_to: qs = qs.filter(entry_date__lte=date_to)

            agg = qs.aggregate(
                debits=Sum("amount", filter=Q(entry_type="DEBIT")),
                credits=Sum("amount", filter=Q(entry_type="CREDIT")),
            )
            dr, cr = float(agg["debits"] or 0), float(agg["credits"] or 0)
            amt = (cr - dr) if side == "INCOME" else (dr - cr)
            
            if abs(amt) > 0.005 or True: # Keep true to show all 0.00
                ledgers.append({
                    "name": led.ledger_name,
                    "code": led.ledger_code,
                    "amount": round(amt, 2)
                })
                group_total += amt

        return {
            "name": group.group_name,
            "code": group.account_code,
            "amount": round(group_total, 2),
            "children": children,
            "ledgers": ledgers,
        }, group_total

    @staticmethod
    def _parse_date(value):
        if not value: return None
        if isinstance(value, date): return value
        try: return datetime.strptime(str(value), "%Y-%m-%d").date()
        except (ValueError, TypeError): return None




# ============================================================
# REPORTS â€” RECEIPTS & PAYMENTS (STATUTORY)
# ============================================================
from .statutory_schedule import RECEIPTS_SCHEDULE_RP, PAYMENTS_SCHEDULE_RP
from django.db.models import Sum, Q
from .models import LedgerEntry, BankAccount, AccountLedgerMaster

class ReceiptPaymentStatutoryAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    OPENING_CODES = {"1000", "1100", "1200", "1300"}
    CLOSING_CODES = {"6100", "6200", "6300", "6400"}

    def get(self, request):
        church = request.user.church

        date_from = request.query_params.get("from")
        date_to = request.query_params.get("to")
        prev_from = request.query_params.get("prev_from")
        prev_to = request.query_params.get("prev_to")

        receipts_rows = self._build_side(
            church,
            RECEIPTS_SCHEDULE_RP,
            date_from,
            date_to,
            prev_from,
            prev_to,
            side="INCOME",
        )

        payments_rows = self._build_side(
            church,
            PAYMENTS_SCHEDULE_RP,
            date_from,
            date_to,
            prev_from,
            prev_to,
            side="EXPENSE",
        )
        # -----------------------------------------
# PREVIOUS YEAR NOT APPLICABLE
# Church started using the system this year.
# Keep the column, but show zero in every row.
# -----------------------------------------
        for row in receipts_rows:
            row["previous_year"] = 0.0

        for row in payments_rows:
            row["previous_year"] = 0.0

        def _sum_by_codes(rows, code_set, include=True):
            return round(
                sum(
                    (r["current_year"] or 0.0)
                    for r in rows
                    if r["row_type"] == "ledger"
                    and ((r["code"] in code_set) == include)
                ),
                2,
            )

        def _sum_by_codes_prev(rows, code_set, include=True):
            return round(
                sum(
                    (r["previous_year"] or 0.0)
                    for r in rows
                    if r["row_type"] == "ledger"
                    and ((r["code"] in code_set) == include)
                ),
                2,
            )

        # -----------------------------------------
        # OPENING BALANCES
        # -----------------------------------------
        opening_current = _sum_by_codes(
            receipts_rows,
            self.OPENING_CODES,
            include=True,
        )

        opening_prev = _sum_by_codes_prev(
            receipts_rows,
            self.OPENING_CODES,
            include=True,
        )

        # -----------------------------------------
        # REVENUE AND CAPITAL RECEIPTS
        # -----------------------------------------
        receipts_current = _sum_by_codes(
            receipts_rows,
            self.OPENING_CODES,
            include=False,
        )

        receipts_prev = _sum_by_codes_prev(
            receipts_rows,
            self.OPENING_CODES,
            include=False,
        )

        # -----------------------------------------
        # REVENUE AND CAPITAL PAYMENTS
        # -----------------------------------------
        payments_current = _sum_by_codes(
            payments_rows,
            self.CLOSING_CODES,
            include=False,
        )

        payments_prev = _sum_by_codes_prev(
            payments_rows,
            self.CLOSING_CODES,
            include=False,
        )

        # -----------------------------------------
        # CLOSING BALANCES
        # -----------------------------------------
        closing_current = _sum_by_codes(
            payments_rows,
            self.CLOSING_CODES,
            include=True,
        )

        closing_prev = _sum_by_codes_prev(
            payments_rows,
            self.CLOSING_CODES,
            include=True,
        )

        # -----------------------------------------
        # TOTAL RECEIPTS
        # Opening + Revenue/Capital Receipts
        # -----------------------------------------
        lhs_current = round(
            opening_current + receipts_current,
            2,
        )

        lhs_prev = round(
            opening_prev + receipts_prev,
            2,
        )

        # -----------------------------------------
        # TOTAL PAYMENTS
        # Revenue/Capital Payments + Closing
        # -----------------------------------------
        rhs_current = round(
            payments_current + closing_current,
            2,
        )

        rhs_prev = round(
            payments_prev + closing_prev,
            2,
        )

        is_balanced = abs(lhs_current - rhs_current) < 0.01

        receipts_rows.append({
            "section": "",
            "code": "",
            "name": "TOTAL RECEIPTS (I+II+III+IV)",
            "depth": 0,
            "row_type": "grand_total",
            "current_year": lhs_current,
            "previous_year": lhs_prev,
        })

        payments_rows.append({
            "section": "",
            "code": "",
            "name": "TOTAL PAYMENTS (V+VI+VII+VIII)",
            "depth": 0,
            "row_type": "grand_total",
            "current_year": rhs_current,
            "previous_year": rhs_prev,
        })

        return Response({
            "from": date_from,
            "to": date_to,
            "receipts": receipts_rows,
            "payments": payments_rows,
            "total_receipts": receipts_current,
            "total_payments": payments_current,
            "opening_balance": opening_current,
            "closing_balance": closing_current,
            "is_balanced": is_balanced,
            "difference": {
                "current_year": round(
                    lhs_current - rhs_current,
                    2,
                ),
                "previous_year": round(
                    lhs_prev - rhs_prev,
                    2,
                ),
            },
            "summary": self._summary(
                church,
                date_from,
                date_to,
            ),
        })

    # =================================================
    # BUILD RECEIPTS / PAYMENTS SIDE
    # =================================================
    def _build_side(
        self,
        church,
        schedule,
        date_from,
        date_to,
        prev_from,
        prev_to,
        side,
    ):
        rows = []

        active_banks = (
            BankAccount.objects
            .filter(
                church=church,
                is_active=True,
            )
            .select_related("ledger")
        )

        # All active bank accounts must be classified
        # under Savings Account in the statutory report.
        banks_by_type = {
            "1000": [],
            "1100": [],
            "1200": [],
        }

        for bank in active_banks:
            if bank.ledger:
                banks_by_type["1000"].append(bank)

        section_totals = {}
        group_totals = {}
        current_section = None

        active_groups = []

        # Prevent the same database ledger from being
        # counted under multiple report rows.
        used_ledger_ids = set()

        group_total_names = {
            "Total of Church Receipts": "2000",
            "Total Donation Receipts": "2300",
            "Total of Interest and Income from Investments": "2400",
            "Total of Income from Church Commercial Buildings": "2500",
            "Total of Corpus Donations": "3000",
            "Total of Borrowings": "3100",
            "Total of Advances": "3200",
            "Total of Liabilities and Advances": "3300",
            "Total of Security Deposits Returned": "3350",
            "Total of Taxes and Refund": "3650",
            "Total Inter Accounts Payments": "4030",
            "Total of Religious Payments": "4200",
            "Total Charity Payments": "4300",
            "Total Taxes and Penalties": "4340",
            "Total of Finance Charges": "4500",
            "Total of Administrative Expenses": "4550",
            "Total of Fixed Assets Addition": "4600",
            "Total of Investments": "4700",
            "Total of Loans and Advances": "4750",
            "Total of Security Deposits": "4800",
            "Total of Repayment of Loans": "4850",
            "Total of Taxes and Penalty": "4900",
        }

        section_total_names = {
            "Total of Opening Balances": "I",
            "Total of Revenue Receipts (A+B+C+D+E+F+G)": "II",
            "Total of Inter Church Receipts": "III",
            "Total of Capital Receipts (A+B+C+D+E+F+G+H+I)": "IV",
            "Total of Inter Church Payments": "V",
            "Total of Revenue Payments (A+B+C+D+E+F+G+H)": "VI",
            "Total of Capital Payments (A+B+C+D+E+F+G+H+I)": "VII",
            "Total of Closing Balances": "VIII",
        }

        for code, name, depth, db_key, is_group in schedule:
            cur = 0.0
            prev = 0.0

            is_section_row = code in (
                "I",
                "II",
                "III",
                "IV",
                "V",
                "VI",
                "VII",
                "VIII",
            )

            is_bank_row = bool(
                db_key and db_key.startswith("BANK")
            )

            is_subtotal_row = name == "Sub Total"
            is_total_row = name.startswith("Total")

            # -----------------------------------------
            # SECTION ROW
            # -----------------------------------------
            if is_section_row:
                current_section = code

                section_totals.setdefault(
                    code,
                    [0.0, 0.0],
                )

                active_groups = []

            # -----------------------------------------
            # GROUP ROW
            # -----------------------------------------
            elif is_group:
                active_groups = [
                    group
                    for group in active_groups
                    if group["depth"] < depth
                ]

                group = {
                    "code": code,
                    "name": name,
                    "depth": depth,
                    "current": 0.0,
                    "previous": 0.0,
                }

                active_groups.append(group)

                if code:
                    group_totals.setdefault(
                        code,
                        [0.0, 0.0],
                    )

            bank_group_sum_cur = 0.0
            bank_group_sum_prev = 0.0

            bank_child_rows = []

            # -----------------------------------------
            # BANK ACCOUNT ROWS
            # -----------------------------------------
            if is_bank_row:
                is_closing = db_key.startswith(
                    "BANK_CLOSE"
                )

                b_type = (
                    "1000" if db_key.endswith("_1")
                    else "1100" if db_key.endswith("_2")
                    else "1200"
                )

                for bank in banks_by_type[b_type]:
                    if not bank.ledger:
                        continue

                    if is_closing:
                        # Closing balance up to report end date.
                        b_cur = self._running_balance(
                            church,
                            bank.ledger,
                            date_to,
                            inclusive=True,
                        )

                        b_prev = (
                            self._running_balance(
                                church,
                                bank.ledger,
                                prev_to,
                                inclusive=True,
                            )
                            if prev_to
                            else 0.0
                        )

                    else:
                        # Opening balance, including the fallback
                        # for banks without opening ledger entries.
                        b_cur = self._bank_opening_balance(
                            church,
                            bank,
                            date_from,
                            date_to,
                        )

                        b_prev = (
                            self._bank_opening_balance(
                                church,
                                bank,
                                prev_from,
                                prev_to,
                            )
                            if prev_from
                            else 0.0
                        )

                    bank_group_sum_cur += b_cur
                    bank_group_sum_prev += b_prev

                    bank_child_rows.append({
                        "section": "",
                        "code": "",
                        "name": bank.bank_name,
                        "depth": depth + 1,
                        "row_type": "ledger_child",
                        "current_year": round(b_cur, 2),
                        "previous_year": round(b_prev, 2),
                    })

                # Include standalone Savings Account ledgers that
                # are not linked to a BankAccount record.
                # These are asset balances, not additional receipts.
                if b_type == "1000":
                    linked_bank_ledger_ids = [
                        bank.ledger_id
                        for bank in active_banks
                        if bank.ledger_id
                    ]

                    other_savings_ledgers = (
                        AccountLedgerMaster.objects
                        .filter(
                            church=church,
                            ledger_code="1000",
                            ledger_nature="ASSET",
                        )
                        .exclude(
                            id__in=linked_bank_ledger_ids
                        )
                    )

                    for savings_ledger in other_savings_ledgers:
                        if is_closing:
                            savings_cur = self._running_balance(
                                church,
                                savings_ledger,
                                date_to,
                                inclusive=True,
                            )

                            savings_prev = (
                                self._running_balance(
                                    church,
                                    savings_ledger,
                                    prev_to,
                                    inclusive=True,
                                )
                                if prev_to
                                else 0.0
                            )

                        else:
                            savings_cur = (
                                self._running_balance(
                                    church,
                                    savings_ledger,
                                    date_from,
                                    inclusive=False,
                                )
                                if date_from
                                else 0.0
                            )

                            savings_prev = (
                                self._running_balance(
                                    church,
                                    savings_ledger,
                                    prev_from,
                                    inclusive=False,
                                )
                                if prev_from
                                else 0.0
                            )

                        bank_group_sum_cur += savings_cur
                        bank_group_sum_prev += savings_prev

                        # Display standalone savings ledger only
                        # when it has a non-zero balance.
                        if (
                            abs(savings_cur) > 0.005
                            or abs(savings_prev) > 0.005
                        ):
                            bank_child_rows.append({
                                "section": "",
                                "code": "",
                                "name": savings_ledger.ledger_name,
                                "depth": depth + 1,
                                "row_type": "ledger_child",
                                "current_year": round(savings_cur, 2),
                                "previous_year": round(savings_prev, 2),
                            })

                cur = bank_group_sum_cur
                prev = bank_group_sum_prev

            # -----------------------------------------
            # NORMAL LEDGER ROWS
            # -----------------------------------------
            elif db_key and not is_group:

                ledger_queryset = AccountLedgerMaster.objects.filter(
                    church=church,
                )

                # -----------------------------------------
                # MATCH SCHEDULE LEDGER
                # -----------------------------------------
                try:
                    schedule_ledger_code = int(code)
                except (TypeError, ValueError):
                    schedule_ledger_code = None

                if schedule_ledger_code is not None:

                    # -----------------------------------------
                    # PAYMENT SCHEDULE TO SOURCE LEDGER MAPPING
                    # -----------------------------------------
                    # Loan from Church Members:
                    # Receipt schedule 3103 uses ledger 3103 CREDIT.
                    # Payment schedule 4857 uses ledger 3103 DEBIT.
                    ledger_code_to_match = schedule_ledger_code

                    if side == "EXPENSE":
                        payment_ledger_code_map = {
                            4851: 3101,  # Loan from Banks
                            4852: 3102,  # Loan from Others
                            4857: 3103,  # Loan from Church Members
                            6400: 1300,  # Cash in Hand closing balance
                        }

                        ledger_code_to_match = (
                            payment_ledger_code_map.get(
                                schedule_ledger_code,
                                schedule_ledger_code,
                            )
                        )

                    # Match exact 4-digit or 6-digit ledger code.
                    ledgers = ledger_queryset.filter(
                        ledger_code__in=[
                            ledger_code_to_match,
                            ledger_code_to_match * 100,
                        ]
                    ).exclude(
                        id__in=used_ledger_ids
                    )

                else:

                    # Blank-code rows, such as GST entries,
                    # must match both ledger name and the
                    # currently active statutory parent group.
                    # The schedule db_key can be a descriptive label
                    # such as "Parish Hall - GST Applicable Income".
                    # The actual database ledger uses the row name.
                    # The active parent group distinguishes identical
                    # ledger names belonging to different schedules.
                    ledgers = ledger_queryset.filter(
                        ledger_name__iexact=name
                    ).exclude(
                        id__in=used_ledger_ids
                    )

                    if active_groups:
                        parent_code = active_groups[-1]["code"]

                        try:
                            parent_code = int(parent_code)
                        except (TypeError, ValueError):
                            parent_code = None

                        if parent_code is not None:

                            matching_ledger_ids = []

                            for candidate in ledgers:
                                try:
                                    candidate_code = int(
                                        candidate.ledger_code
                                    )
                                except (TypeError, ValueError):
                                    continue

                                # A six-digit ledger code belongs
                                # to its first four-digit schedule
                                # group. A four-digit code is already
                                # in schedule format.
                                normalized_code = (
                                    candidate_code // 100
                                    if candidate_code >= 100000
                                    else candidate_code
                                )

                                if normalized_code == parent_code:
                                    matching_ledger_ids.append(
                                        candidate.id
                                    )

                            ledgers = ledgers.filter(
                                id__in=matching_ledger_ids
                            )

                    else:
                        # Do not guess when a blank-code row has
                        # no active parent group.
                        ledgers = ledgers.none()

                for ledger in ledgers:

                    # Do not count one ledger twice.
                    if ledger.id in used_ledger_ids:
                        continue

                    used_ledger_ids.add(ledger.id)

                    is_closing = code in self.CLOSING_CODES
                    is_opening = code in self.OPENING_CODES

                    if is_closing:
                        cur += self._running_balance(
                            church,
                            ledger,
                            date_to,
                            inclusive=True,
                        )

                        prev += (
                            self._running_balance(
                                church,
                                ledger,
                                prev_to,
                                inclusive=True,
                            )
                            if prev_to
                            else 0.0
                        )

                    elif is_opening:
                        # Opening cash and other opening ledgers.
                        cur += self._running_balance(
                            church,
                            ledger,
                            date_from,
                            inclusive=False,
                        )

                        prev += (
                            self._running_balance(
                                church,
                                ledger,
                                prev_from,
                                inclusive=False,
                            )
                            if prev_from
                            else 0.0
                        )

                    else:
                        cur += self._ledger_amount(
                            church,
                            ledger,
                            date_from,
                            date_to,
                            side,
                        )

                        prev += (
                            self._ledger_amount(
                                church,
                                ledger,
                                prev_from,
                                prev_to,
                                side,
                            )
                            if (prev_from or prev_to)
                            else 0.0
                        )

            # -----------------------------------------
            # SUBTOTAL CALCULATION
            # -----------------------------------------
            if is_subtotal_row:
                matching_groups = [
                    group
                    for group in active_groups
                    if group["depth"] == depth
                ]

                if not matching_groups:
                    matching_groups = [
                        group
                        for group in active_groups
                        if group["depth"] <= depth
                    ]

                if matching_groups:
                    subtotal_group = matching_groups[-1]

                    cur = subtotal_group["current"]
                    prev = subtotal_group["previous"]

            # -----------------------------------------
            # CUSTOM GROUP TOTALS
            # -----------------------------------------
            elif name in group_total_names:
                totals = group_totals.get(
                    group_total_names[name],
                    [0.0, 0.0],
                )

                cur = totals[0]
                prev = totals[1]

            elif name in section_total_names:
                totals = section_totals.get(
                    section_total_names[name],
                    [0.0, 0.0],
                )

                cur = totals[0]
                prev = totals[1]

            elif name == "Total Religious Receipts (A+B)":
                a = group_totals.get(
                    "2000",
                    [0.0, 0.0],
                )

                b = group_totals.get(
                    "2300",
                    [0.0, 0.0],
                )

                cur = a[0] + b[0]
                prev = a[1] + b[1]

            elif name == "Total of Inter Church Receipts":
                totals = section_totals.get(
                    "III",
                    [0.0, 0.0],
                )

                cur = totals[0]
                prev = totals[1]

            # -----------------------------------------
            # ROW TYPE
            # -----------------------------------------
            if is_section_row:
                row_type = "section"

            elif is_group:
                row_type = "group"

            elif is_subtotal_row:
                row_type = "subtotal"

            elif is_total_row:
                row_type = (
                    "total" if "A+B" in name
                    else "subtotal"
                )

            else:
                row_type = "ledger"

            rows.append({
                "section": "",
                "code": code or "",
                "name": name,
                "depth": depth,
                "row_type": row_type,
                "hide_amount": str(code).strip() in ("1000", "6100"),
                "current_year": (
                    round(cur, 2)
                    if cur is not None
                    else None
                ),
                "previous_year": (
                    round(prev, 2)
                    if prev is not None
                    else None
                ),
            })

            # Display bank details underneath their schedule row.
            if is_bank_row:
                rows.extend(bank_child_rows)

            # -----------------------------------------
            # ACCUMULATE LEDGER TOTALS
            # -----------------------------------------
            if (
                not is_section_row
                and not is_group
                and not is_subtotal_row
                and not is_total_row
            ):
                calc_cur = (
                    cur if cur is not None else 0.0
                )

                calc_prev = (
                    prev if prev is not None else 0.0
                )

                if current_section:
                    section_totals.setdefault(
                        current_section,
                        [0.0, 0.0],
                    )

                    section_totals[current_section][0] += calc_cur
                    section_totals[current_section][1] += calc_prev

                # Add each ledger amount to all active parent groups.
                for group in active_groups:
                    group["current"] += calc_cur
                    group["previous"] += calc_prev

                    if group["code"]:
                        group_totals.setdefault(
                            group["code"],
                            [0.0, 0.0],
                        )

                        group_totals[group["code"]][0] += calc_cur
                        group_totals[group["code"]][1] += calc_prev

            # -----------------------------------------
            # CLOSE COMPLETED GROUP AFTER SUBTOTAL
            # -----------------------------------------
            if is_subtotal_row:
                active_groups = [
                    group
                    for group in active_groups
                    if group["depth"] < depth
                ]

        return rows

    # =================================================
    # BANK OPENING BALANCE
    # =================================================
    def _bank_opening_balance(
        self,
        church,
        bank,
        date_from,
        date_to,
    ):
        from django.utils.dateparse import parse_date
        from django.utils import timezone

        ledger = bank.ledger

        if not ledger:
            return 0.0

        date_to_obj = (
            parse_date(date_to)
            if date_to
            else None
        )

        # 1. Normal ledger balance before the reporting period.
        balance = (
            self._running_balance(
                church,
                ledger,
                date_from,
                inclusive=False,
            )
            if date_from
            else 0.0
        )

        # 2. Find valid opening entries up to the report end date.
        opening_entries = LedgerEntry.objects.filter(
            church=church,
            ledger=ledger,
            entry_type="DEBIT",
            is_cancelled=False,
            is_reversal=False,
            narration__startswith="Opening Balance for ",
        )

        if date_to:
            opening_entries = opening_entries.filter(
                entry_date__lte=date_to
            )

        has_opening_entry = opening_entries.exists()

        # 3. Preserve existing treatment of opening entries
        #    posted during the selected reporting period.
        period_opening_entries = opening_entries

        if date_from:
            period_opening_entries = period_opening_entries.filter(
                entry_date__gte=date_from
            )

        opening_total = (
            period_opening_entries.aggregate(
                total=Sum("amount")
            )["total"] or 0
        )

        balance += float(opening_total)

        # 4. Fallback for bank records without opening ledger entries.
        if (
            not has_opening_entry
            and not ledger.op_balance
            and bank.opening_balance
            and bank.created_at
        ):
            bank_created_date = timezone.localtime(
                bank.created_at
            ).date()

            # Do not include the bank opening balance in a
            # reporting period ending before bank creation.
            if (
                not date_to
                or (
                    date_to_obj is not None
                    and bank_created_date <= date_to_obj
                )
            ):
                balance += float(bank.opening_balance)

        return balance


    # =================================================
    # RECEIPT / PAYMENT LEDGER AMOUNTS
    # =================================================
    def _ledger_amount(
        self,
        church,
        ledger,
        date_from,
        date_to,
        side,
    ):
        qs = LedgerEntry.objects.filter(
            church=church,
            ledger=ledger,
            is_cancelled=False,
            is_reversal=False,
        )

        if date_from:
            qs = qs.filter(
                entry_date__gte=date_from
            )

        if date_to:
            qs = qs.filter(
                entry_date__lte=date_to
            )

        # Bank opening balances are shown in Opening Balances,
        # not again as current-period capital receipts.
        qs = qs.filter(
            Q(narration__isnull=True)
            | ~Q(narration__startswith="Opening Balance for ")
        )

        if side == "INCOME":
            qs = qs.filter(
                entry_type="CREDIT"
            )
        else:
            qs = qs.filter(
                entry_type="DEBIT"
            )

        total = qs.aggregate(
            total=Sum("amount")
        )["total"] or 0

        return float(total)

    # =================================================
    # RUNNING LEDGER BALANCE
    # =================================================
    def _running_balance(
        self,
        church,
        ledger,
        as_of_date,
        inclusive=False,
    ):
        qs = ledger.entries.filter(
            is_cancelled=False,
            is_reversal=False,
        )

        if as_of_date:
            if inclusive:
                qs = qs.filter(
                    entry_date__lte=as_of_date
                )
            else:
                qs = qs.filter(
                    entry_date__lt=as_of_date
                )

        agg = qs.aggregate(
            debits=Sum(
                "amount",
                filter=Q(entry_type="DEBIT"),
            ),
            credits=Sum(
                "amount",
                filter=Q(entry_type="CREDIT"),
            ),
        )

        debits = float(agg["debits"] or 0)
        credits = float(agg["credits"] or 0)

        opening = float(ledger.op_balance or 0)

        nature = (
            ledger.ledger_nature or "ASSET"
        ).upper()

        if nature in ("ASSET", "EXPENSE"):
            return opening + debits - credits

        return opening + credits - debits

    # =================================================
    # REPORT SUMMARY
    # =================================================
    def _summary(
        self,
        church,
        date_from,
        date_to,
    ):
        from .models import ReceiptMaster, PaymentMaster

        rcp_qs = ReceiptMaster.objects.filter(
            church=church,
            is_cancelled=False,
        )

        pay_qs = PaymentMaster.objects.filter(
            church=church,
            is_cancelled=False,
        )

        if date_from:
            rcp_qs = rcp_qs.filter(
                receipt_date__gte=date_from
            )

            pay_qs = pay_qs.filter(
                payment_date__gte=date_from
            )

        if date_to:
            rcp_qs = rcp_qs.filter(
                receipt_date__lte=date_to
            )

            pay_qs = pay_qs.filter(
                payment_date__lte=date_to
            )

        return {
            "receipt_count": rcp_qs.count(),
            "payment_count": pay_qs.count(),
            "total_receipts": float(
                rcp_qs.aggregate(
                    s=Sum("grand_total")
                )["s"] or 0
            ),
            "total_payments": float(
                pay_qs.aggregate(
                    s=Sum("amount")
                )["s"] or 0
            ),
        }

# --------------------------------------------------Dash Board------------------------------------------------
# registry/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsChurchUser
from django.utils import timezone
from datetime import date, timedelta
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate
# Import all required models
from .models import (
    Member, ReceiptMaster, PaymentMaster, Baptism, Marriage, 
    DeathRegister, QurbanaReceipts, Events
)

class ChurchDashboardMetricsAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church
        today = date.today()
        
        # Calculate dates for comparisons
        first_day_this_month = today.replace(day=1)
        first_day_last_month = (first_day_this_month - timedelta(days=1)).replace(day=1)
        first_day_this_year = today.replace(month=1, day=1)
        first_day_last_year = today.replace(year=today.year - 1, month=1, day=1)

        # ---------------------------------------------------------
        # 1. MEMBER STATS & GROWTH
        # ---------------------------------------------------------
        total_members = Member.objects.filter(church=church, is_active=True, expired=False).count()
        
        # Real Member Growth Percentage calculation
        this_month_members = Member.objects.filter(church=church, is_active=True, expired=False, created_at__date__gte=first_day_this_month).count()
        last_month_members = Member.objects.filter(church=church, is_active=True, expired=False, created_at__date__gte=first_day_last_month, created_at__date__lt=first_day_this_month).count()
        
        if last_month_members > 0:
            member_growth_pct = round(((this_month_members - last_month_members) / last_month_members) * 100, 1)
        else:
            member_growth_pct = 100.0 if this_month_members > 0 else 0.0

        # ---------------------------------------------------------
        # 2. FINANCIAL STATS (Receipts & Payments)
        # ---------------------------------------------------------
        monthly_receipts = ReceiptMaster.objects.filter(church=church, is_cancelled=False, receipt_date__gte=first_day_this_month).aggregate(t=Sum('grand_total'))['t'] or 0
        yearly_receipts = ReceiptMaster.objects.filter(church=church, is_cancelled=False, receipt_date__gte=first_day_this_year).aggregate(t=Sum('grand_total'))['t'] or 0
        
        monthly_payments = PaymentMaster.objects.filter(church=church, is_cancelled=False, payment_date__gte=first_day_this_month).aggregate(t=Sum('amount'))['t'] or 0
        yearly_payments = PaymentMaster.objects.filter(church=church, is_cancelled=False, payment_date__gte=first_day_this_year).aggregate(t=Sum('amount'))['t'] or 0

        # ---------------------------------------------------------
        # 3. SACRAMENTS (Baptism, Qurbana, Marriage, Death)
        # ---------------------------------------------------------
        baptisms = Baptism.objects.filter(church=church).count()
        qurbana = QurbanaReceipts.objects.filter(church=church).count() # Fixed: Using actual QurbanaReceipts model
        marriages = Marriage.objects.filter(church=church).count()
        deaths = DeathRegister.objects.filter(church=church).count()
        total_sacraments = baptisms + qurbana + marriages + deaths

        # ---------------------------------------------------------
        # 4. RECENT ACTIVITIES
        # ---------------------------------------------------------
        recent_receipts = ReceiptMaster.objects.filter(church=church, is_cancelled=False).order_by('-created_at')[:3]
        recent_payments = PaymentMaster.objects.filter(church=church, is_cancelled=False).order_by('-created_at')[:2]
        
        activities = []
        for r in recent_receipts:
            activities.append({
                "id": f"rec-{r.id}",
                "type": "RECEIPT",
                "title": "Donation received",
                "description": f"â‚¹{r.grand_total} from {r.member.name if r.member else 'Anonymous'}",
                "time": r.created_at.strftime("%b %d, %I:%M %p")
            })
        for p in recent_payments:
            activities.append({
                "id": f"pay-{p.id}",
                "type": "PAYMENT",
                "title": "Payment made",
                "description": f"â‚¹{p.amount} to {p.party_name}",
                "time": p.created_at.strftime("%b %d, %I:%M %p")
            })
        
        # Sort combined activities by date
        activities = sorted(activities, key=lambda x: x['time'], reverse=True)[:5]

        # ---------------------------------------------------------
        # 5. CHART DATA (Member Growth & Weekly Receipts)
        # ---------------------------------------------------------
        # Member Growth Chart (Last 30 Days)
        thirty_days_ago = today - timedelta(days=30)
        members_by_date = Member.objects.filter(
            church=church, 
            is_active=True, 
            expired=False,
            created_at__date__gte=thirty_days_ago
        ).annotate(date=TruncDate('created_at')).values('date').annotate(count=Count('id')).order_by('date')
        
        member_chart_data = [
            {"name": m['date'].strftime("%b %d"), "members": m['count']} 
            for m in members_by_date
        ]

        # Financial Chart (Last 4 Weeks of Receipts)
        financial_chart_data = []
        for i in range(4):
            week_start = today - timedelta(days=(7 * (4 - i)))
            week_end = week_start + timedelta(days=6)
            
            week_receipts = ReceiptMaster.objects.filter(
                church=church, is_cancelled=False, 
                receipt_date__range=[week_start, week_end]
            ).aggregate(t=Sum('grand_total'))['t'] or 0
            
            financial_chart_data.append({
                "name": f"Week {i+1}",
                "amount": float(week_receipts)
            })

        chart_data = {
            "member_chart": member_chart_data,
            "financial_chart": financial_chart_data
        }

        # ---------------------------------------------------------
        # 6. UPCOMING EVENTS
        # ---------------------------------------------------------
        # Fetch real events from the database instead of mocked data
        upcoming_events_qs = Events.objects.filter(church=church).order_by('-created_at')[:4]
        events = []
        for ev in upcoming_events_qs:
            events.append({
                "id": ev.id,
                "day": ev.created_at.strftime("%d"),
                "month": ev.created_at.strftime("%b").upper(),
                "title": ev.name,
                "location": "Church", # If you add a location field to Events model, replace this
                "time": ev.created_at.strftime("%I:%M %p")
            })

        return Response({
            "metrics": {
                "total_members": total_members,
                "member_growth_pct": member_growth_pct,
                "monthly_receipts": monthly_receipts,
                "yearly_receipts": yearly_receipts,
                "monthly_payments": monthly_payments,
                "yearly_payments": yearly_payments,
                "net_balance": monthly_receipts - monthly_payments,
                "pending_receipts": 0, # Replace with real logic if you have a pending Receipts concept
            },
            "sacraments": {
                "total": total_sacraments,
                "baptism": baptisms,
                "qurbana": qurbana,
                "marriage": marriages,
                "death": deaths,
            },
            "activities": activities,
            "chart_data": chart_data,
            "events": events,
        })

# ----------------------------------------------------Contra--------------------------------------------------------------------


class ContraMasterListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = ContraMasterSerializer

    def get_queryset(self):
        qs = (
            ContraMaster.objects
            .filter(church=self.request.user.church)
            .select_related("from_ledger", "to_ledger", "from_bank_account", "to_bank_account")
            .order_by("-contra_date", "-id")
        )

        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(voucher_number__icontains=search) |
                Q(narration__icontains=search)
            )

        date_from = self.request.query_params.get("from")
        if date_from:
            qs = qs.filter(contra_date__gte=date_from)

        date_to = self.request.query_params.get("to")
        if date_to:
            qs = qs.filter(contra_date__lte=date_to)

        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["church"] = self.request.user.church
        return ctx

    @transaction.atomic
    def perform_create(self, serializer):
        contra = serializer.save(church=self.request.user.church)
        contra.post_to_ledger()



class ContraMasterDetailView(generics.RetrieveUpdateDestroyAPIView):

    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = ContraMasterSerializer

    # DELETE is intentionally disabled.
    http_method_names = [
        "get",
        "put",
        "patch",
        "head",
        "options",
    ]

    def get_queryset(self):

        return ContraMaster.objects.filter(
            church=self.request.user.church
        ).select_related(
            "from_ledger",
            "to_ledger",
            "from_bank_account",
            "to_bank_account",
        )

    def get_serializer_context(self):

        ctx = super().get_serializer_context()
        ctx["church"] = self.request.user.church

        return ctx

    @transaction.atomic
    def perform_update(self, serializer):

        from rest_framework.exceptions import ValidationError

        # Lock the voucher while updating it.
        contra = ContraMaster.objects.select_for_update().get(
            pk=serializer.instance.pk,
            church=self.request.user.church,
        )

        if contra.is_cancelled:
            raise ValidationError(
                "Cancelled contra vouchers cannot be edited."
            )

        # Use the locked database instance.
        serializer.instance = contra

        posting_fields = {
            "amount",
            "contra_type",
            "from_ledger",
            "to_ledger",
            "from_bank_account",
            "to_bank_account",
            "contra_date",
            "narration",
        }

        requires_reposting = any(
            field in serializer.validated_data
            for field in posting_fields
        )

        # Reverse the OLD posting before saving new voucher values.
        if requires_reposting:
            contra.reverse_ledger_entry()

        # Save updated voucher details.
        updated_contra = serializer.save()

        # Post the updated accounting entries.
        if requires_reposting:
            updated_contra.post_to_ledger()



class ContraCancelAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):
        try:
            contra = ContraMaster.objects.get(pk=pk, church=request.user.church)
        except ContraMaster.DoesNotExist:
            return Response({"detail": "Contra voucher not found."},
                            status=status.HTTP_404_NOT_FOUND)

        if contra.is_cancelled:
            return Response({"detail": "Already cancelled."},
                            status=status.HTTP_400_BAD_REQUEST)

        serializer = ContraCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            contra.is_cancelled = True
            contra.cancel_reason = serializer.validated_data["cancel_reason"]
            contra.cancel_remarks = serializer.validated_data["cancel_remarks"]
            contra.cancelled_at = timezone.now()
            contra.save(update_fields=[
                "is_cancelled", "cancel_reason", "cancel_remarks",
                "cancelled_at", "updated_at",
            ])
            contra.reverse_ledger_entry()

        return Response({
            "detail": "Contra cancelled successfully.",
            "contra_id": contra.id,
            "voucher_number": contra.voucher_number,
        })

# --------------------------------------Balance sheet-------------------------------------------------
class BalanceSheetAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def get(self, request):
        church = request.user.church
        date_to = request.query_params.get("to")
        prev_to = request.query_params.get("prev_to")

        liabilities = self._build_liabilities(church, date_to, prev_to)
        assets = self._build_assets(church, date_to, prev_to)

        total_liab = next((r["current_year"] for r in liabilities if r["row_type"] == "grand_total"), 0.0)
        total_assets = next((r["current_year"] for r in assets if r["row_type"] == "grand_total"), 0.0)

        return Response({
            "to": date_to,
            "liabilities": liabilities,
            "assets": assets,
            "total_liabilities": total_liab,
            "total_assets": total_assets,
            "difference": round(total_assets - total_liab, 2),
        })

    def _get_balance(self, church, ledger_names, date_to, prev_to, side="CREDIT"):
        from django.db.models import Sum, Q
        from .models import AccountLedgerMaster
        
        qs = AccountLedgerMaster.objects.filter(church=church, ledger_name__in=ledger_names)
        
        cur_total = 0.0
        prev_total = 0.0

        for led in qs:
            q = led.entries.filter(is_cancelled=False, is_reversal=False)
            if date_to: q = q.filter(entry_date__lte=date_to)
            agg = q.aggregate(d=Sum("amount", filter=Q(entry_type="DEBIT")), c=Sum("amount", filter=Q(entry_type="CREDIT")))
            dr, cr = float(agg["d"] or 0), float(agg["c"] or 0)
            op = float(led.op_balance or 0)
            
            if side == "CREDIT":
                cur_total += op + cr - dr
            else:
                cur_total += op + dr - cr

            if prev_to:
                q2 = led.entries.filter(is_cancelled=False, is_reversal=False).filter(entry_date__lte=prev_to)
                agg2 = q2.aggregate(d=Sum("amount", filter=Q(entry_type="DEBIT")), c=Sum("amount", filter=Q(entry_type="CREDIT")))
                dr2, cr2 = float(agg2["d"] or 0), float(agg2["c"] or 0)
                if side == "CREDIT":
                    prev_total += op + cr2 - dr2
                else:
                    prev_total += op + dr2 - cr2
                    
        return round(cur_total, 2), round(prev_total, 2)

    def _get_surplus(self, church, date_to, prev_to):
        from django.db.models import Sum, Q
        from .models import AccountLedgerMaster
        
        inc_ledgers = AccountLedgerMaster.objects.filter(church=church, ledger_nature="INCOME")
        exp_ledgers = AccountLedgerMaster.objects.filter(church=church, ledger_nature="EXPENSE")
        
        def calc(ledgers, is_income, upto):
            tot = 0.0
            for l in ledgers:
                q = l.entries.filter(is_cancelled=False, is_reversal=False)
                if upto: q = q.filter(entry_date__lte=upto)
                agg = q.aggregate(d=Sum("amount", filter=Q(entry_type="DEBIT")), c=Sum("amount", filter=Q(entry_type="CREDIT")))
                dr, cr = float(agg["d"] or 0), float(agg["c"] or 0)
                op = float(l.op_balance or 0)
                tot += (op + cr - dr) if is_income else (op + dr - cr)
            return tot

        cur_inc = calc(inc_ledgers, True, date_to)
        cur_exp = calc(exp_ledgers, False, date_to)
        cur_surplus = cur_inc - cur_exp

        prev_surplus = 0.0
        if prev_to:
            prev_inc = calc(inc_ledgers, True, prev_to)
            prev_exp = calc(exp_ledgers, False, prev_to)
            prev_surplus = prev_inc - prev_exp

        return round(cur_surplus, 2), round(prev_surplus, 2)

    def _build_liabilities(self, church, date_to, prev_to):
        rows = []

        def add(code, sch, name, depth, rtype, ledgers=None, side="CREDIT", c_val=None, p_val=None):
            if rtype in ("ledger", "group"):
                cur, prev = self._get_balance(church, ledgers, date_to, prev_to, side) if ledgers else (0,0)
                rows.append({"code": code, "sch": sch, "name": name, "depth": depth, "row_type": rtype, "current_year": cur, "previous_year": prev})
            elif rtype == "value":
                rows.append({"code": code, "sch": sch, "name": name, "depth": depth, "row_type": "ledger", "current_year": c_val or 0, "previous_year": p_val or 0})
            else:
                rows.append({"code": code, "sch": sch, "name": name, "depth": depth, "row_type": rtype, "current_year": 0, "previous_year": 0})

        # A. Capital Fund
        add("5000", "", "Capital Fund", 0, "section")
        add("5001", "", "Balance as per last Balance Sheet", 1, "ledger", ["Balance as per last Balance Sheet"])
        add("3550", "", "Add: General Capital fund Additions", 1, "ledger", ["Add: General Capital fund Additions"])
        add("", "", "Total", 1, "subtotal")

        # B. Corpus Donations
        add("5100", "", "Corpus Donations", 0, "section")
        add("5101", "", "Balance as per last Balance sheet", 1, "ledger", ["Balance as per last Balance sheet"])
        add("3000", "", "Add: Donations for capital expenditure", 1, "ledger", ["Add: Donations for capital expenditure"])
        add("", "", "Total", 1, "subtotal")

        # C. Reserve Fund
        add("5150", "", "Reserve Fund", 0, "section")
        add("5151", "", "General Reserve", 1, "ledger", ["General Reserve"])
        add("5152", "", "Other Reserves", 1, "ledger", ["Other Reserves"])
        add("", "", "Income & Expenditure Account", 1, "group")
        add("", "", "As per Last Balance Sheet", 2, "ledger", ["Income & Expenditure Account"])
        
        cur_sur, prev_sur = self._get_surplus(church, date_to, prev_to)
        if cur_sur >= 0:
            add("4999", "", "Add: Surplus of the year", 2, "value", c_val=cur_sur, p_val=prev_sur)
            add("2999", "", "Less: Deficit of the year", 2, "ledger", None)
        else:
            add("4999", "", "Add: Surplus of the year", 2, "ledger", None)
            add("2999", "", "Less: Deficit of the year", 2, "value", c_val=abs(cur_sur), p_val=abs(prev_sur))
            
        add("", "", "Total", 1, "subtotal")

        # D. Endowment Fund
        add("5200", "", "Endowment Fund", 0, "section")
        add("", "", "Endowment Fund", 1, "ledger", ["Endowment Fund"]) 

        # E. Borrowings, Loans and Advances
        add("5300", "", "Borrowings, Loans and Advances", 0, "section")
        add("5301", "9A", "Loan from Banks", 1, "ledger", ["Loan from Banks (BS)"])
        add("5302", "9B", "Loan from Others(Other than Church Members)", 1, "ledger", ["Loan from Others (Other than Church Members) (BS)"])
        add("5303", "9C", "Loans From Church Members", 1, "ledger", ["Loans From Church Members (BS)"])
        add("", "III", "Advances", 1, "group")
        add("5305", "", "Advances from MOSC Institutions", 2, "ledger", ["Advances from MOSC Institutions"])
        add("5306", "9D", "Advances from Others", 2, "ledger", ["Advances from Others (BS)"])
        add("5307", "", "Catholicate Day Collection Advances", 2, "ledger", ["Catholicate Day Collection Advances"])
        add("2214", "", "Subscription Received in Advance", 2, "ledger", ["Advance for next year"])
        add("4564", "", "Rent Deposits", 2, "ledger", ["Rent Deposits (BS)"])
        add("", "", "Total", 1, "subtotal")

        # F. Interest Payable
        add("5400", "", "Interest Payable on Borrowings and Loans", 0, "section")
        add("", "", "Interest Payable on Borrowings and Loans", 1, "ledger", ["Interest Payable on Borrowings and Loans (BS)"])

        # G. Creditors
        add("5420", "", "Creditors and Expenses Payable", 0, "section")
        add("4552", "", "Auditors Remunaration Payable", 1, "ledger", ["Auditors Remunaration Payable"])
        add("4553", "10", "Sundry Creditors", 1, "ledger", ["Sundry Creditors"])
        add("4562", "", "Other Expenses Payable", 1, "ledger", ["Other Expenses Payable"])
        add("", "", "Total", 1, "subtotal")

        # H. Sundries Payable
        add("5450", "", "Sundries Payable", 0, "section")
        add("5451", "13A", "GST Payable", 1, "ledger", ["GST Payable"])
        add("5452", "14", "TDS Payable", 1, "ledger", ["TDS Payable"])
        add("", "", "Special Collection Payable", 1, "group")
        add("5461", "18A", "Against Malankara Metropolitan Payments", 2, "ledger", ["Against Malankara Metropolitan Payments"])
        add("5462", "18B", "Against Diocession Office Payments", 2, "ledger", ["Against Diocession Office Payments"])
        add("5463", "18C", "Against Other MOSC Office Payments", 2, "ledger", ["Against Other MOSC Office Payments"])
        add("", "", "Total", 1, "subtotal")

        add("", "", "TOTAL (A+B+C+D+E+F+G+H)", 0, "grand_total")
        
        self._calculate_totals(rows)
        return rows

    def _build_assets(self, church, date_to, prev_to):
        rows = []

        def add(code, sch, name, depth, rtype, ledgers=None, side="DEBIT"):
            if rtype in ("ledger", "group"):
                cur, prev = self._get_balance(church, ledgers, date_to, prev_to, side) if ledgers else (0,0)
                rows.append({"code": code, "sch": sch, "name": name, "depth": depth, "row_type": rtype, "current_year": cur, "previous_year": prev})
            else:
                rows.append({"code": code, "sch": sch, "name": name, "depth": depth, "row_type": rtype, "current_year": 0, "previous_year": 0})

        # I. Fixed Assets
        add("5600", "", "Fixed Assets (Schedule A)", 0, "ledger", ["Fixed Assets (Schedule A)"], side="DEBIT")

        # J. Investments
        add("5700", "", "Investments", 0, "section")
        add("5701", "", "Bonds/ Mutual Funds", 1, "ledger", ["Bonds/ Mutual Funds"])
        add("5702", "", "Other investments", 1, "ledger", ["Other investments"])
        add("", "", "Total", 1, "subtotal")

        # K. Loans and Advances
        add("5750", "", "Loans and Advances", 0, "section")
        add("5751", "", "Advance to Spiritual Organisations", 1, "ledger", ["Advance to Spiritual Organisations"])
        add("5752", "", "Advance for Land", 1, "ledger", ["Advance for Land"])
        add("5753", "", "Advances to MOSC Institutions", 1, "ledger", ["Advances to MOSC Institutions"])
        add("5754", "", "Advance to Contractors", 1, "ledger", ["Advance to Contractors"])
        add("5755", "", "Other Advances", 1, "ledger", ["Other Advances"])
        add("", "", "Total", 1, "subtotal")

        # L. Security Deposits
        add("5800", "", "Security Deposits", 0, "section")
        add("5801", "", "Rent Deposits", 1, "ledger", ["Rent Deposits"])
        add("5802", "", "Electricity Deposit", 1, "ledger", ["Electricity Deposit"])
        add("5803", "", "Telephone Deposit", 1, "ledger", ["Telephone Deposit"])
        add("5804", "", "LPG cylinder Deposit", 1, "ledger", ["LPG cylinder Deposit"])
        add("5805", "", "Other Security Deposits", 1, "ledger", ["Other Security Deposits"])
        add("", "", "Total", 1, "subtotal")

        # M. Income Accrued
        add("5820", "", "Income Accrued on Investments and Deposits", 0, "section")
        add("5821", "", "Income receivable on investments", 1, "ledger", ["Income receivable on investments"])
        add("5822", "", "Interest receivable on advances", 1, "ledger", ["Interest receivable on advances"])
        add("5823", "", "Interest receivable on deposits", 1, "ledger", ["Interest receivable on deposits"])
        add("", "", "Total", 1, "subtotal")

        # N. Receivables
        add("5900", "", "Receivables", 0, "section")
        add("5901", "", "Refund of Taxes", 1, "ledger", ["Refund of Taxes"])
        add("5902", "", "TDS/TCS For 2024-25", 1, "ledger", ["TDS/TCS For 2024-25"])
        add("", "12", "TDS/TCS of Previous Years", 1, "ledger", ["TDS/TCS of Previous Years"])
        add("2215", "", "Monthly Subscription Receivable", 1, "ledger", ["Subscription Receivable"])
        add("5903", "11", "Sundry Receivables", 1, "ledger", ["Sundry Receivables"])
        add("5904", "", "Cover Collections Receivable", 1, "ledger", ["Cover Collections Receivable"])
        add("", "", "Total", 1, "subtotal")

        # O. Stock
        add("", "", "Stock", 0, "ledger", ["Stock"])

        # P. Cash and Bank
        add("6000", "", "Cash and Bank Balances", 0, "section")
        add("6100", "5", "Balance in Savings Account", 1, "ledger", ["Balance in Savings Account"])
        add("6200", "6", "Balance in Deposit Account", 1, "ledger", ["Balance in Deposit Account"])
        add("6300", "7", "Balance in other Accounts", 1, "ledger", ["Balance in Other Accounts"])
        add("6400", "8", "Cash in Hand", 1, "ledger", ["Cash in Hand"])
        add("", "", "Total", 1, "subtotal")

        add("", "", "TOTAL (I+J+K+L+M+N+O+P)", 0, "grand_total")
        
        self._calculate_totals(rows)
        return rows

    def _calculate_totals(self, rows):
        for i, r in enumerate(rows):
            if r["row_type"] == "subtotal":
                cur, prev = 0.0, 0.0
                j = i - 1
                while j >= 0 and rows[j]["row_type"] not in ("section", "subtotal", "grand_total"):
                    cur += rows[j]["current_year"]
                    prev += rows[j]["previous_year"]
                    j -= 1
                r["current_year"] = round(cur, 2)
                r["previous_year"] = round(prev, 2)

        cur, prev = 0.0, 0.0
        for r in rows:
            if r["row_type"] == "subtotal":
                cur += r["current_year"]
                prev += r["previous_year"]
                
        for r in rows:
            if r["row_type"] == "grand_total":
                r["current_year"] = round(cur, 2)
                r["previous_year"] = round(prev, 2)



class FinancialYearListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = FinancialYearSerializer

    def get_queryset(self):
        return FinancialYear.objects.filter(church=self.request.user.church).order_by('-start_date')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def perform_create(self, serializer):
        # Automatically set the "Set By" field to the current user's name/email
        user_name = self.request.user.get_full_name() or self.request.user.email
        serializer.save(church=self.request.user.church, set_by=user_name)


class FinancialYearDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsChurchUser]
    serializer_class = FinancialYearSerializer

    def get_queryset(self):
        return FinancialYear.objects.filter(church=self.request.user.church)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["church"] = self.request.user.church
        return context

    def perform_update(self, serializer):
        instance = self.get_object()
        if instance.is_closed and not serializer.validated_data.get("is_closed", True):
            raise ValidationError("A closed financial year cannot be reopened.")
        serializer.save()


class FinancialYearCloseAPIView(APIView):
    permission_classes = [IsAuthenticated, IsChurchUser]

    def post(self, request, pk):
        try:
            year = FinancialYear.objects.get(pk=pk, church=request.user.church)
        except FinancialYear.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        if year.is_closed:
            return Response({"detail": "Already closed."}, status=status.HTTP_400_BAD_REQUEST)

        year.is_closed = True
        year.is_current = False
        year.closed_on = timezone.now()
        year.closed_by = request.user.get_full_name() or request.user.email
        year.save()

        return Response({"message": f"Financial Year {year.name} closed successfully."})
