# backend/registry/services.py

from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Member, Package
from dateutil.relativedelta import relativedelta


# =====================================================
# CONSTANTS
# =====================================================

MONTHLY = "MONTHLY"
YEARLY = "YEARLY"


# =====================================================
# HELPERS
# =====================================================

def get_cycle_months(billing_cycle: str) -> int:
    """
    MONTHLY  → 1 month
    YEARLY   → 12 months
    """
    return 1 if billing_cycle == MONTHLY else 12


def get_rate(package, billing_cycle, *, upgrade=False):
    """Rate per member for the given billing cycle. `upgrade` is ignored."""
    if billing_cycle == MONTHLY:
        return Decimal(package.rate_per_member_monthly)
    return Decimal(package.rate_per_member_yearly)


def get_capacity(obj, custom_capacity=None):
    """
    Resolve member capacity. Works for both Package and ChurchSubscription.
    """
    from .models import Package, ChurchSubscription

    if isinstance(obj, Package):
        if custom_capacity:
            return Decimal(custom_capacity)
        return Decimal(obj.member_limit or 0)

    if isinstance(obj, ChurchSubscription):
        if obj.custom_capacity:
            return Decimal(obj.custom_capacity)
        if obj.locked_capacity is not None:
            return Decimal(obj.locked_capacity)
        return Decimal(obj.package.member_limit or 0)

    raise TypeError(f"get_capacity: unsupported type {type(obj)}")


# =====================================================
# NEW / RENEW BILL
# =====================================================

def calculate_new_bill_amount(package, billing_cycle, capacity):
    """Used for NEW or RENEW bills only."""
    months = get_cycle_months(billing_cycle)
    rate = get_rate(package, billing_cycle)
    return rate * Decimal(capacity) * Decimal(months)


# =====================================================
# PRORATED UPGRADE
# =====================================================


def calculate_prorated_upgrade_amount(
    subscription,
    target_package,
    target_billing_cycle,
    target_capacity=None,
    as_of_date=None,
):
    """
    Calculate an upgrade amount before tax.

    Rules:
    - MONTHLY -> MONTHLY: charge the prorated difference
      for the remaining days of the current monthly period.
    - MONTHLY -> YEARLY: charge the annual target value
      less the unused value of the current monthly subscription.
    - YEARLY -> YEARLY: compare remaining values using
      elapsed months rounded UP.
    - YEARLY -> MONTHLY: blocked while the yearly
      subscription is still active.

    Existing subscription pricing snapshots are respected.
    """

    ZERO = Decimal("0.00")
    CENT = Decimal("0.01")

    def money(value):
        return Decimal(str(value)).quantize(CENT)

    if not subscription or not subscription.start_date:
        raise ValueError("A valid existing subscription is required.")

    if target_billing_cycle not in (MONTHLY, YEARLY):
        raise ValueError("Invalid target billing cycle.")

    today = as_of_date or timezone.localdate()

    start_date = subscription.start_date
    end_date = subscription.end_date

    if not end_date:
        duration = subscription.duration_months or get_cycle_months(
            subscription.billing_cycle
        )
        end_date = start_date + relativedelta(months=duration)

    remaining_days = max((end_date - today).days, 0)
    total_days = max((end_date - start_date).days, 0)

    old_cycle = subscription.billing_cycle
    total_months = (
        subscription.duration_months
        or get_cycle_months(old_cycle)
    )

    old_rate = Decimal(str(subscription.get_rate()))
    old_capacity = Decimal(str(subscription.get_capacity()))

    new_rate = Decimal(str(get_rate(
        target_package,
        target_billing_cycle,
    )))
    new_capacity = Decimal(str(get_capacity(
        target_package,
        target_capacity,
    )))

    amount_to_pay = ZERO
    credit = ZERO
    old_remaining_value = ZERO
    new_remaining_value = ZERO

    months_used = 0
    remaining_months = 0

    # --------------------------------------------------
    # YEARLY -> MONTHLY
    # --------------------------------------------------
    if old_cycle == YEARLY and target_billing_cycle == MONTHLY:

        if remaining_days > 0:
            raise ValueError(
                "You cannot change from a yearly subscription "
                "to a monthly subscription before the yearly "
                "subscription expires."
            )

        # The yearly term has ended. Start a fresh monthly term.
        new_remaining_value = money(
            new_rate * new_capacity
        )
        amount_to_pay = new_remaining_value

    # --------------------------------------------------
    # MONTHLY -> MONTHLY
    # --------------------------------------------------
    elif old_cycle == MONTHLY and target_billing_cycle == MONTHLY:

        if total_days <= 0 or remaining_days <= 0:
            new_remaining_value = money(
                new_rate * new_capacity
            )
            amount_to_pay = new_remaining_value

        else:
            remaining_fraction = (
                Decimal(remaining_days) / Decimal(total_days)
            )

            old_remaining_value = money(
                old_rate * old_capacity * remaining_fraction
            )

            new_remaining_value = money(
                new_rate * new_capacity * remaining_fraction
            )

            credit = old_remaining_value

            amount_to_pay = max(
                ZERO,
                money(new_remaining_value - old_remaining_value),
            )

    # --------------------------------------------------
    # MONTHLY -> YEARLY
    # --------------------------------------------------
    elif old_cycle == MONTHLY and target_billing_cycle == YEARLY:

        if total_days > 0 and remaining_days > 0:
            remaining_fraction = (
                Decimal(remaining_days) / Decimal(total_days)
            )

            old_remaining_value = money(
                old_rate * old_capacity * remaining_fraction
            )

        new_remaining_value = money(
            new_rate * Decimal(12) * new_capacity
        )

        credit = old_remaining_value

        amount_to_pay = max(
            ZERO,
            money(new_remaining_value - old_remaining_value),
        )

    # --------------------------------------------------
    # YEARLY -> YEARLY
    # --------------------------------------------------
    elif old_cycle == YEARLY and target_billing_cycle == YEARLY:

        if today > start_date:
            elapsed = relativedelta(today, start_date)

            completed_months = (
                elapsed.years * 12 + elapsed.months
            )

            if elapsed.days > 0:
                completed_months += 1

            months_used = min(
                completed_months,
                total_months,
            )

        remaining_months = max(
            total_months - months_used,
            0,
        )

        old_monthly_rate = old_rate / Decimal(12)
        new_monthly_rate = new_rate / Decimal(12)

        old_remaining_value = money(
            old_monthly_rate
            * old_capacity
            * Decimal(remaining_months)
        )

        new_remaining_value = money(
            new_monthly_rate
            * new_capacity
            * Decimal(remaining_months)
        )

        credit = old_remaining_value

        amount_to_pay = max(
            ZERO,
            money(new_remaining_value - old_remaining_value),
        )

    # --------------------------------------------------
    # RESULT
    # --------------------------------------------------
    return {
        "amount": amount_to_pay,
        "credit": credit,
        "breakdown": {
            "type": "UPGRADE",
            "mode": "PRORATED_DIFFERENCE",
            "old_billing_cycle": old_cycle,
            "new_billing_cycle": target_billing_cycle,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "remaining_days": remaining_days,
            "total_days": total_days,
            "months_used": months_used,
            "remaining_months": remaining_months,
            "old_rate": float(old_rate),
            "old_capacity": int(old_capacity),
            "old_remaining_value": float(old_remaining_value),
            "new_rate": float(new_rate),
            "new_capacity": int(new_capacity),
            "new_remaining_value": float(new_remaining_value),
            "credit": float(credit),
            "amount_to_pay": float(amount_to_pay),
        },
    }



def apply_paid_upgrade(
    subscription,
    apply_block,
    breakdown=None,
    paid_at=None,
    bill_amount=None,
):
    """
    Apply a paid upgrade only after validating its original bill
    against a fresh quote calculated on the actual payment date.

    Same-cycle upgrades retain their original subscription term.
    Cycle changes start a new term on the payment date.

    Prorated credit is stored in pro_rata_credit only.
    It is never added to credit_balance.
    """
    from datetime import datetime
    from django.utils import timezone
    from .models import ChurchSubscription, Package

    CENT = Decimal("0.01")

    def money(value):
        return Decimal(str(value)).quantize(CENT)

    if not subscription or not subscription.pk:
        raise ValueError("A valid existing subscription is required.")

    if not isinstance(apply_block, dict):
        raise ValueError("Upgrade application details are missing.")

    package_id = apply_block.get("package_id")
    target_cycle = apply_block.get("billing_cycle")

    if not package_id:
        raise ValueError("Target package ID is required.")

    if target_cycle not in (MONTHLY, YEARLY):
        raise ValueError("Invalid target billing cycle.")

    if bill_amount is None:
        raise ValueError("The original upgrade bill amount is required.")

    try:
        original_bill_amount = money(bill_amount)
    except Exception:
        raise ValueError("The original upgrade bill amount is invalid.")

    if original_bill_amount < 0:
        raise ValueError("The original upgrade bill amount cannot be negative.")

    if paid_at is None:
        paid_date = timezone.localdate()
    elif isinstance(paid_at, datetime):
        paid_date = (
            timezone.localtime(paid_at).date()
            if timezone.is_aware(paid_at)
            else paid_at.date()
        )
    elif isinstance(paid_at, date):
        paid_date = paid_at
    else:
        raise ValueError("Invalid payment date.")

    stored_breakdown = breakdown or {}

    if not isinstance(stored_breakdown, dict):
        raise ValueError("The stored upgrade bill details are invalid.")

    with transaction.atomic():

        # Lock the subscription before recalculating the quote.
        current = (
            ChurchSubscription.objects
            .select_for_update()
            .select_related("package")
            .get(pk=subscription.pk)
        )

        try:
            target_package = Package.objects.get(pk=package_id)
        except Package.DoesNotExist:
            raise ValueError("The target package no longer exists.")

        old_cycle = current.billing_cycle
        old_package = current.package

        if old_cycle not in (MONTHLY, YEARLY):
            raise ValueError(
                "The existing subscription has an invalid billing cycle."
            )

        # --------------------------------------------------
        # VALIDATE TARGET PACKAGE AND UPGRADE CAPACITY
        # --------------------------------------------------

        if not target_package.is_active:
            raise ValueError(
                "The selected target package is inactive."
            )

        if not target_package.member_limit:
            raise ValueError(
                "The target package has no valid member limit."
            )

        # Existing package capacity baseline.
        # Preserve the same rule used by upgrade request endpoints.
        baseline_capacity = max(
            current.locked_capacity or 0,
            current.custom_capacity or 0,
            (
                current.package.member_limit
                if current.package
                else 0
            ),
            current.get_capacity() or 0,
        )

        # Target package must have a higher member limit.
        if target_package.member_limit <= baseline_capacity:
            raise ValueError(
                "The target package must have a higher member "
                "capacity than the current subscription."
            )

        # Resolve requested custom capacity.
        custom_capacity = apply_block.get("custom_capacity")

        if custom_capacity in ("", 0, "0"):
            custom_capacity = None

        if custom_capacity is not None:
            try:
                custom_capacity = int(custom_capacity)
            except (TypeError, ValueError):
                raise ValueError("Invalid custom member capacity.")

            if custom_capacity <= baseline_capacity:
                raise ValueError(
                    "Requested capacity must be greater than "
                    "the current subscription capacity."
                )

            if custom_capacity > target_package.member_limit:
                raise ValueError(
                    "Requested capacity cannot exceed the target "
                    "package member limit."
                )

        # --------------------------------------------------
        # VALIDATE EXISTING SUBSCRIPTION EXPIRY
        # --------------------------------------------------

        # No upgrade type can be applied after the current
        # subscription expiry, regardless of the target cycle.
        if (
            current.end_date
            and paid_date > current.end_date
        ):
            raise ValueError(
                "The existing subscription has expired. "
                "Please renew instead of upgrading."
            )

        # A yearly subscription cannot be changed to monthly
        # before the existing yearly subscription expires.
        if (
            old_cycle == YEARLY
            and target_cycle == MONTHLY
            and current.end_date
            and paid_date < current.end_date
        ):
            raise ValueError(
                "You cannot change from a yearly subscription "
                "to a monthly subscription before the yearly "
                "subscription expires."
            )

        # --------------------------------------------------
        # RECALCULATE USING ACTUAL PAYMENT DATE
        # --------------------------------------------------

        fresh_quote = calculate_prorated_upgrade_amount(
            subscription=current,
            target_package=target_package,
            target_billing_cycle=target_cycle,
            target_capacity=custom_capacity,
            as_of_date=paid_date,
        )

        expected_amount = money(fresh_quote["amount"])
        expected_credit = money(fresh_quote["credit"])

        # The bill's pre-tax amount must match the fresh quote.
        if original_bill_amount != expected_amount:
            raise ValueError(
                "The upgrade bill amount is outdated or does not match "
                "the current subscription. No changes were applied. "
                "Please generate a new upgrade bill."
            )

        # Support both modern nested quotes and legacy bill breakdowns.
        stored_quote = stored_breakdown.get("quote", {})

        if not isinstance(stored_quote, dict):
            stored_quote = {}

        stored_quote_amount = stored_quote.get("amount")

        if stored_quote_amount is not None:
            if money(stored_quote_amount) != expected_amount:
                raise ValueError(
                    "The stored upgrade quote amount does not match "
                    "the current subscription. Please generate a new bill."
                )

        # Read the stored credit from supported bill formats.
        credit_value = stored_breakdown.get(
            "credit_generated",
            stored_breakdown.get("credit"),
        )

        if credit_value is None:
            quote_breakdown = stored_quote.get("breakdown", {})

            if isinstance(quote_breakdown, dict):
                credit_value = quote_breakdown.get("credit")

        if credit_value is None:
            nested_breakdown = stored_breakdown.get("breakdown", {})

            if isinstance(nested_breakdown, dict):
                credit_value = nested_breakdown.get("credit")

        if credit_value is None:
            raise ValueError(
                "The upgrade bill is missing its prorated credit record."
            )

        try:
            stored_credit = money(credit_value)
        except Exception:
            raise ValueError("The stored prorated credit is invalid.")

        if stored_credit != expected_credit:
            raise ValueError(
                "The stored prorated credit does not match the current "
                "subscription. Please generate a new upgrade bill."
            )

        # Validate nested quote credit when present.
        stored_quote_credit = stored_quote.get("credit")

        if stored_quote_credit is not None:
            if money(stored_quote_credit) != expected_credit:
                raise ValueError(
                    "The stored quote credit does not match the "
                    "current subscription."
                )

        # --------------------------------------------------
        # DETERMINE SUBSCRIPTION TERM
        # --------------------------------------------------

        if old_cycle == target_cycle:

            # Same-cycle upgrade retains the existing term.
            start_date = current.start_date
            end_date = current.end_date
            duration_months = current.duration_months

            if not start_date:
                raise ValueError(
                    "The existing subscription has no start date."
                )

            if not end_date:
                duration_months = (
                    duration_months or get_cycle_months(old_cycle)
                )
                end_date = start_date + relativedelta(
                    months=duration_months
                )

        else:
            # A billing-cycle change starts a fresh term.
            duration_months = get_cycle_months(target_cycle)
            start_date = paid_date
            end_date = start_date + relativedelta(
                months=duration_months
            )

        # --------------------------------------------------
        # APPLY THE VALIDATED UPGRADE
        # --------------------------------------------------

        current.package = target_package
        current.billing_cycle = target_cycle
        current.custom_capacity = custom_capacity

        current.start_date = start_date
        current.end_date = end_date
        current.duration_months = duration_months

        if target_cycle == MONTHLY:
            current.locked_rate = target_package.rate_per_member_monthly
        else:
            current.locked_rate = target_package.rate_per_member_yearly

        current.locked_capacity = target_package.member_limit
        current.locked_package_name = target_package.name

        current.pricing_origin = "UPGRADE"
        current.upgrade_date = paid_date
        current.upgrade_from_package = old_package

        # Record the freshly validated credit, not an untrusted bill value.
        current.pro_rata_credit = expected_credit

        current.payment_status = "PAID"
        current.is_active = True

        current.save(update_fields=[
            "package",
            "billing_cycle",
            "custom_capacity",
            "start_date",
            "end_date",
            "duration_months",
            "locked_rate",
            "locked_capacity",
            "locked_package_name",
            "pricing_origin",
            "upgrade_date",
            "upgrade_from_package",
            "pro_rata_credit",
            "payment_status",
            "is_active",
            "updated_at",
        ])

        return current


def calculate_package_pricing(package, billing_cycle):
    """Display only — used by pricing preview endpoints."""
    months = get_cycle_months(billing_cycle)
    rate = get_rate(package, billing_cycle)
    capacity = package.member_limit or 1
    monthly_amount = rate * Decimal(capacity)
    return {
        "billing_cycle": billing_cycle,
        "months": months,
        "rate": float(rate),
        "capacity": capacity,
        "monthly": float(monthly_amount),
        "total": float(monthly_amount * Decimal(months)),
    }


# =====================================================
# SUBSCRIPTION CHECKS
# =====================================================

def can_add_member(church):
    """
    Check whether a new FAMILY HEAD can be added.

    Returns
    -------
    (allowed: bool, message: str | None, info: dict)
    """
    subscription = getattr(church, "subscription", None)

    if not subscription or not subscription.is_active:
        return (
            False,
            "No active subscription.",
            {"current": 0, "limit": 0, "remaining": 0},
        )

    if subscription.is_expired():
        return (
            False,
            "Subscription has expired. Please renew to add more members.",
            {"current": 0, "limit": 0, "remaining": 0},
        )

    package = subscription.package

    # --------------------------------------------------
    # Resolve limit — prefer snapshot, fall back to live package
    # --------------------------------------------------
    if subscription.custom_capacity:
        limit = subscription.custom_capacity
    elif subscription.locked_capacity is not None:
        limit = subscription.locked_capacity
    else:
        limit = package.member_limit or 0

    # --------------------------------------------------
    # Count only ACTIVE FAMILY HEADS
    # --------------------------------------------------
    current_count = church.members.filter(
        is_family_head=True,
        is_active=True,
        expired=False,
    ).count()

    remaining = max(0, limit - current_count)

    if current_count >= limit:
        return (
            False,
            f"Member limit reached ({current_count}/{limit}). "
            f"Please upgrade your package to add more family heads.",
            {"current": current_count, "limit": limit, "remaining": 0},
        )

    return (
        True,
        None,
        {"current": current_count, "limit": limit, "remaining": remaining},
    )


# =====================================================
# UPGRADE SUGGESTIONS
# =====================================================

def get_next_subscription_action(church):
    subscription = getattr(church, "subscription", None)

    if not subscription or not subscription.is_active:
        return None

    package = subscription.package

    members = church.members.filter(
        is_family_head=True,
        is_active=True,
        expired=False,
    ).count()

    if members <= package.member_limit:
        return None

    next_package = (
        Package.objects
        .filter(is_active=True, member_limit__gt=package.member_limit)
        .order_by("member_limit")
        .first()
    )

    if not next_package:
        return None

    return {
        "type": "UPGRADE_REQUIRED",
        "current_package": package,
        "current_members": members,
        "suggested_package": next_package,
    }


# =====================================================
# DEATH
# =====================================================

@transaction.atomic
def handle_member_death(member):
    if member.expired:
        return

    if member.is_family_head:
        member.is_family_head = False

        if hasattr(member, "user"):
            member.user.is_active = False
            member.user.save(update_fields=["is_active"])

    spouse = Member.objects.filter(
        Q(spouse=member) | Q(pk=member.spouse_id)
    ).first()

    member.expired = True
    member.is_active = False
    member.inactive_reason = "DECEASED"
    member.inactive_date = date.today()
    member.save()

    if spouse:
        spouse.marital_status = "WIDOWED"
        spouse.spouse = None
        spouse.save(update_fields=["marital_status", "spouse"])

        member.spouse = None
        member.save(update_fields=["spouse"])


# =====================================================
# REGISTER / FOLIO NUMBERING
# =====================================================

# Default prefix / padding per register type, used when
# get_or_create has to create a RegisterSetting from scratch.
DEFAULT_REGISTER_FORMATS = {
    "HEAD":        {"prefix": "FH-",  "padding": 4},
    "BAPTISM":     {"prefix": "BAP-", "padding": 4},
    "MARRIAGE":    {"prefix": "MAR-", "padding": 4},
    "DEATH":       {"prefix": "DEA-", "padding": 4},
    "CERTIFICATE": {"prefix": "CERT-", "padding": 4},
}


def _financial_year_label(setting, today=None):
    """
    Return the FY label for the given date using the setting's
    start_month / format. Empty string if FY is off.
    """
    if not setting.use_financial_year:
        return ""

    today = today or date.today()
    start_month = setting.financial_year_start_month or 4

    year = today.year if today.month >= start_month else today.year - 1
    end_year = year + 1

    fmt = setting.financial_year_format or "YYYY-YY"
    if fmt == "YYYY-YY":
        return f"{year}-{str(end_year)[-2:].zfill(2)}"
    if fmt == "YYYY-YYYY":
        return f"{year}-{end_year}"
    if fmt == "YYYY":
        return str(year)
    if fmt == "YY":
        return str(year)[-2:].zfill(2)
    return f"{year}-{str(end_year)[-2:].zfill(2)}"


def _maybe_rollover_fy(setting, today=None):
    """
    If FY is enabled and the current FY label differs from the label
    stored on the setting, reset both counters. Must be called inside
    a select_for_update() block so the reset is race-safe.
    """
    if not setting.use_financial_year:
        return

    new_label = _financial_year_label(setting, today)

    # First time with FY on — record the label, don't reset
    if not setting.current_financial_year_label:
        setting.current_financial_year_label = new_label
        return

    if setting.current_financial_year_label != new_label:
        setting.next_register_number = 1
        setting.next_folio_number = 1
        setting.current_financial_year_label = new_label


def _assemble(prefix, parish_code, fy, number, suffix,
              separator, include_zeros, padding):
    if include_zeros:
        padded = str(number).zfill(padding)
    else:
        padded = str(number)

    parts = [prefix or "", parish_code or "", fy or "", padded, suffix or ""]
    return separator.join([p for p in parts if p])


def generate_register_number(church, register_type):
    from .models import RegisterSetting

    defaults = DEFAULT_REGISTER_FORMATS.get(
        register_type, {"prefix": "", "padding": 4},
    )

    with transaction.atomic():
        setting, _created = (
            RegisterSetting.objects
            .select_for_update()
            .get_or_create(
                church=church,
                register_type=register_type,
                defaults={
                    "register_prefix": defaults["prefix"],
                    "register_padding": defaults["padding"],
                    "next_register_number": 1,
                },
            )
        )

        _maybe_rollover_fy(setting)

        number = setting.next_register_number or 1
        prefix = setting.register_prefix or ""
        suffix = setting.register_suffix or ""
        separator = setting.separator or ""
        padding = setting.register_padding or 4

        parish_code = (
            (church.code or "") if setting.include_parish_code else ""
        )
        fy = _financial_year_label(setting)

        reg_no = _assemble(
            prefix=prefix,
            parish_code=parish_code,
            fy=fy,
            number=number,
            suffix=suffix,
            separator=separator,
            include_zeros=setting.include_leading_zeros,
            padding=padding,
        )

        setting.next_register_number = number + 1
        setting.save(update_fields=[
            "next_register_number",
            "next_folio_number",              # persist FY rollover of folio counter
            "current_financial_year_label",
        ])

        return reg_no


def generate_folio_number(church):
    from .models import RegisterSetting

    with transaction.atomic():
        setting, _created = (
            RegisterSetting.objects
            .select_for_update()
            .get_or_create(
                church=church,
                register_type="HEAD",
                defaults={
                    "register_prefix": "FH-",
                    "register_padding": 4,
                    "folio_prefix": "FO-",
                    "folio_padding": 4,
                    "next_register_number": 1,
                    "next_folio_number": 1,
                },
            )
        )

        _maybe_rollover_fy(setting)

        number = setting.next_folio_number or 1
        prefix = setting.folio_prefix or ""
        suffix = setting.folio_suffix or ""
        separator = setting.separator or ""
        padding = setting.folio_padding or 4

        parish_code = (
            (church.code or "") if setting.include_parish_code else ""
        )
        fy = _financial_year_label(setting)

        folio_no = _assemble(
            prefix=prefix,
            parish_code=parish_code,
            fy=fy,
            number=number,
            suffix=suffix,
            separator=separator,
            include_zeros=setting.include_leading_zeros,
            padding=padding,
        )

        setting.next_folio_number = number + 1
        setting.save(update_fields=[
            "next_register_number",           # persist FY rollover of register counter
            "next_folio_number",
            "current_financial_year_label",
        ])

        return folio_no


def reseal_vicar_windows(church):
    from .models import Priest
    from datetime import timedelta

    mains = list(
        Priest.objects.filter(
            church=church,
            designation="MAIN",
            date_from__isnull=False,
        ).order_by("date_from", "id")
    )

    if not mains:
        return

    updates = []

    for i in range(len(mains) - 1):
        current = mains[i]
        next_vicar = mains[i + 1]

        if current.date_to is not None:
            continue

        desired_end = next_vicar.date_from - timedelta(days=1)

        if current.date_from and desired_end < current.date_from:
            desired_end = current.date_from

        current.date_to = desired_end
        current.is_active = False
        updates.append(current)

    if updates:
        Priest.objects.bulk_update(updates, ["date_to", "is_active"])