"""
Business logic services for Home Kitchen.
Contains constants, helper functions for status computation, and report generation.
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
from django.db.models import Sum, Count, Q
from django.utils import timezone


# Business Constants
DEFAULT_ONE_TIME_PRICE = Decimal('500.00')  # ¥500 for ONE_TIME package
DEFAULT_TWO_TIME_PRICE = Decimal('280.00')  # ¥280 for TWO_TIME package
DEFAULT_SUBSCRIPTION_DAYS = 30  # Default subscription duration


def get_default_price(package_type):
    """Get the default price for a package type."""
    if package_type == 'ONE_TIME':
        return DEFAULT_ONE_TIME_PRICE
    elif package_type == 'TWO_TIME':
        return DEFAULT_TWO_TIME_PRICE
    return Decimal('0.00')


def calculate_end_date(start_date, days=DEFAULT_SUBSCRIPTION_DAYS):
    """Calculate subscription end date from start date."""
    return start_date + timedelta(days=days)


def update_all_subscription_statuses():
    """
    Update status for all subscriptions based on current date.
    Used by the daily management command.
    """
    from canteen.models import Subscription

    subscriptions = Subscription.objects.all()
    updated_count = 0

    for subscription in subscriptions:
        old_status = subscription.status
        subscription.update_status()
        if old_status != subscription.status:
            subscription.save()
            updated_count += 1

    return updated_count


def get_dashboard_kpis():
    """
    Calculate KPIs for the dashboard.
    Returns a dictionary with all key metrics.
    """
    from canteen.models import Subscription, Payment, ExtraOrder

    today = date.today()
    first_day_of_month = today.replace(day=1)

    # Subscription counts by status
    active_count = Subscription.objects.filter(status='ACTIVE').count()
    expiring_soon_count = Subscription.objects.filter(status='EXPIRING_SOON').count()
    expired_count = Subscription.objects.filter(status='EXPIRED').count()

    # Revenue this month from payments
    revenue_this_month = Payment.objects.filter(
        paid_at__gte=first_day_of_month
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    # Extra orders revenue this month
    extra_orders_revenue = ExtraOrder.objects.filter(
        created_at__gte=first_day_of_month
    ).aggregate(total=Sum('price'))['total'] or Decimal('0.00')

    return {
        'active_packages': active_count,
        'expiring_soon': expiring_soon_count,
        'expired': expired_count,
        'revenue_month': revenue_this_month,
        'extra_orders_month': extra_orders_revenue,
        'total_revenue_month': revenue_this_month + extra_orders_revenue,
    }


def get_expiring_soon_subscriptions(days=7):
    """Get subscriptions expiring within specified days."""
    from canteen.models import Subscription

    return Subscription.objects.filter(
        status='EXPIRING_SOON'
    ).select_related('student').order_by('end_date')


def get_recent_payments(limit=10):
    """Get most recent payments."""
    from canteen.models import Payment

    return Payment.objects.select_related('student', 'subscription').order_by('-paid_at')[:limit]


def get_daily_revenue(days=30):
    """
    Get daily revenue breakdown for the last N days.
    Returns list of dicts with date, payments, and extra_orders totals.
    """
    from canteen.models import Payment, ExtraOrder

    today = date.today()
    start_date = today - timedelta(days=days)

    # Get payments grouped by date
    payments_by_date = Payment.objects.filter(
        paid_at__gte=start_date
    ).extra(
        select={'date': 'DATE(paid_at)'}
    ).values('date').annotate(
        total=Sum('amount')
    ).order_by('date')

    # Get extra orders grouped by date
    extra_orders_by_date = ExtraOrder.objects.filter(
        created_at__gte=start_date
    ).extra(
        select={'date': 'DATE(created_at)'}
    ).values('date').annotate(
        total=Sum('price')
    ).order_by('date')

    # Combine data
    revenue_dict = {}

    for payment in payments_by_date:
        date_str = str(payment['date'])
        if date_str not in revenue_dict:
            revenue_dict[date_str] = {'date': date_str, 'payments': Decimal('0.00'), 'extra_orders': Decimal('0.00')}
        revenue_dict[date_str]['payments'] = payment['total']

    for order in extra_orders_by_date:
        date_str = str(order['date'])
        if date_str not in revenue_dict:
            revenue_dict[date_str] = {'date': date_str, 'payments': Decimal('0.00'), 'extra_orders': Decimal('0.00')}
        revenue_dict[date_str]['extra_orders'] = order['total']

    # Convert to list and sort
    revenue_list = sorted(revenue_dict.values(), key=lambda x: x['date'])

    return revenue_list


def get_package_distribution():
    """Get distribution of active packages by type."""
    from canteen.models import Subscription

    distribution = Subscription.objects.filter(
        status__in=['ACTIVE', 'EXPIRING_SOON']
    ).values('package_type').annotate(count=Count('id'))

    result = {
        'one_time_count': 0,
        'two_time_count': 0,
    }

    for item in distribution:
        if item['package_type'] == 'ONE_TIME':
            result['one_time_count'] = item['count']
        elif item['package_type'] == 'TWO_TIME':
            result['two_time_count'] = item['count']

    return result


def renew_subscription(subscription, new_start_date=None, new_duration=DEFAULT_SUBSCRIPTION_DAYS):
    """
    Renew a subscription by creating a new one and expiring the old one.
    Returns the new subscription.
    """
    from canteen.models import Subscription

    # Mark old subscription as expired by setting end_date to yesterday
    # This ensures the auto-status computation marks it as EXPIRED
    yesterday = date.today() - timedelta(days=1)
    subscription.end_date = yesterday
    subscription.save()  # This will auto-set status to EXPIRED via update_status()

    # Create new subscription
    if new_start_date is None:
        new_start_date = date.today()

    new_end_date = calculate_end_date(new_start_date, new_duration)

    new_subscription = Subscription.objects.create(
        student=subscription.student,
        package_type=subscription.package_type,
        price=subscription.price,
        start_date=new_start_date,
        end_date=new_end_date,
        notes=f"Renewed from subscription {subscription.id}"
    )

    return new_subscription


def create_subscription(student, package_type, start_date=None, duration=DEFAULT_SUBSCRIPTION_DAYS, custom_price=None):
    """
    Create a new subscription for a student.
    Automatically closes any existing active subscription.
    """
    from canteen.models import Subscription

    # Close any existing active subscriptions by setting their end_date to yesterday
    # This ensures the auto-status computation marks them as EXPIRED
    yesterday = date.today() - timedelta(days=1)
    active_subs = student.subscriptions.filter(status__in=['ACTIVE', 'EXPIRING_SOON'])
    for sub in active_subs:
        sub.end_date = yesterday
        sub.save()  # This will auto-set status to EXPIRED via update_status()

    # Set defaults
    if start_date is None:
        start_date = date.today()

    if custom_price is None:
        price = get_default_price(package_type)
    else:
        price = custom_price

    end_date = calculate_end_date(start_date, duration)

    # Create new subscription
    new_subscription = Subscription.objects.create(
        student=student,
        package_type=package_type,
        price=price,
        start_date=start_date,
        end_date=end_date
    )

    return new_subscription
