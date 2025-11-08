"""
Views for Home Kitchen canteen management system.
"""
import csv
from datetime import date, datetime, timedelta
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.contrib import messages
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Student, Subscription, Payment, ExtraOrder
from .serializers import StudentSerializer, SubscriptionSerializer, PaymentSerializer, ExtraOrderSerializer
from .services import (
    get_dashboard_kpis, get_expiring_soon_subscriptions,
    get_recent_payments, get_daily_revenue, get_package_distribution,
    create_subscription, get_default_price
)


# ============================================================================
# Dashboard View
# ============================================================================

@login_required
def dashboard(request):
    """
    Main dashboard view showing KPIs, expiring subscriptions, and recent payments.
    """
    kpis = get_dashboard_kpis()
    expiring_soon = get_expiring_soon_subscriptions()[:10]
    recent_payments = get_recent_payments(10)

    context = {
        'kpis': kpis,
        'expiring_soon': expiring_soon,
        'recent_payments': recent_payments,
        'page_title': 'Dashboard',
    }

    return render(request, 'dashboard.html', context)


# ============================================================================
# Students Views
# ============================================================================

@login_required
def students_list(request):
    """
    List all students with search and pagination.
    """
    search_query = request.GET.get('search', '')

    students = Student.objects.all()

    if search_query:
        students = students.filter(
            Q(username__icontains=search_query) |
            Q(full_name__icontains=search_query) |
            Q(phone__icontains=search_query)
        )

    students = students.order_by('-created_at')

    # Pagination
    paginator = Paginator(students, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'page_title': 'Students',
    }

    return render(request, 'students_list.html', context)


@login_required
def student_detail(request, student_id):
    """
    Detailed view of a single student with subscriptions, payments, and extra orders.
    """
    student = get_object_or_404(Student, id=student_id)

    # Get active subscription
    active_subscription = student.get_active_subscription()

    # Get all subscriptions
    subscriptions = student.subscriptions.all().order_by('-start_date')

    # Get all payments
    payments = student.payments.all().order_by('-paid_at')

    # Get all extra orders
    extra_orders = student.extra_orders.all().order_by('-created_at')

    context = {
        'student': student,
        'active_subscription': active_subscription,
        'subscriptions': subscriptions,
        'payments': payments,
        'extra_orders': extra_orders,
        'page_title': f'Student: {student.full_name}',
    }

    return render(request, 'student_detail.html', context)


# ============================================================================
# Reports Views
# ============================================================================

@login_required
def reports(request):
    """
    Reports page with filters and export options.
    """
    context = {
        'page_title': 'Reports',
    }
    return render(request, 'reports.html', context)


@login_required
def export_students_csv(request):
    """Export students list as CSV."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID', 'Username', 'Full Name', 'Phone', 'Is Active', 'Created At'])

    students = Student.objects.all().order_by('-created_at')

    for student in students:
        writer.writerow([
            str(student.id),
            student.username,
            student.full_name,
            student.phone or '',
            'Yes' if student.is_active else 'No',
            student.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        ])

    return response


@login_required
def export_subscriptions_csv(request):
    """Export subscriptions list as CSV with filters."""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    package_filter = request.GET.get('package', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="subscriptions.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID', 'Student Username', 'Student Name', 'Package Type', 'Price', 'Start Date', 'End Date', 'Status', 'Days Left'])

    subscriptions = Subscription.objects.select_related('student').all()

    # Apply filters
    if status_filter:
        subscriptions = subscriptions.filter(status=status_filter)
    if package_filter:
        subscriptions = subscriptions.filter(package_type=package_filter)
    if start_date:
        subscriptions = subscriptions.filter(start_date__gte=start_date)
    if end_date:
        subscriptions = subscriptions.filter(end_date__lte=end_date)

    subscriptions = subscriptions.order_by('-start_date')

    for sub in subscriptions:
        writer.writerow([
            str(sub.id),
            sub.student.username,
            sub.student.full_name,
            sub.get_package_type_display(),
            f'{sub.price}',
            sub.start_date.strftime('%Y-%m-%d'),
            sub.end_date.strftime('%Y-%m-%d'),
            sub.get_status_display(),
            sub.days_until_expiry(),
        ])

    return response


@login_required
def export_payments_csv(request):
    """Export payments list as CSV with filters."""
    # Get filter parameters
    method_filter = request.GET.get('method', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="payments.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID', 'Student Username', 'Student Name', 'Amount', 'Method', 'Reference No', 'Paid At', 'Note'])

    payments = Payment.objects.select_related('student').all()

    # Apply filters
    if method_filter:
        payments = payments.filter(method=method_filter)
    if start_date:
        payments = payments.filter(paid_at__gte=start_date)
    if end_date:
        payments = payments.filter(paid_at__lte=end_date)

    payments = payments.order_by('-paid_at')

    for payment in payments:
        writer.writerow([
            str(payment.id),
            payment.student.username,
            payment.student.full_name,
            f'{payment.amount}',
            payment.get_method_display(),
            payment.reference_no or '',
            payment.paid_at.strftime('%Y-%m-%d %H:%M:%S'),
            payment.note or '',
        ])

    return response


@login_required
def export_extra_orders_csv(request):
    """Export extra orders list as CSV with filters."""
    # Get filter parameters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="extra_orders.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID', 'Student Username', 'Student Name', 'Item Name', 'Price', 'Created At', 'Note'])

    extra_orders = ExtraOrder.objects.select_related('student').all()

    # Apply filters
    if start_date:
        extra_orders = extra_orders.filter(created_at__gte=start_date)
    if end_date:
        extra_orders = extra_orders.filter(created_at__lte=end_date)

    extra_orders = extra_orders.order_by('-created_at')

    for order in extra_orders:
        writer.writerow([
            str(order.id),
            order.student.username,
            order.student.full_name,
            order.item_name,
            f'{order.price}',
            order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            order.note or '',
        ])

    return response


@login_required
def export_revenue_summary_csv(request):
    """Export revenue summary as CSV."""
    # Get filter parameters
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="revenue_summary.csv"'

    writer = csv.writer(response)
    writer.writerow(['Category', 'Amount'])

    # Build queries
    payments_query = Payment.objects.all()
    extra_orders_query = ExtraOrder.objects.all()

    if start_date:
        payments_query = payments_query.filter(paid_at__gte=start_date)
        extra_orders_query = extra_orders_query.filter(created_at__gte=start_date)
    if end_date:
        payments_query = payments_query.filter(paid_at__lte=end_date)
        extra_orders_query = extra_orders_query.filter(created_at__lte=end_date)

    # Calculate totals
    payments_total = payments_query.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    extra_orders_total = extra_orders_query.aggregate(total=Sum('price'))['total'] or Decimal('0.00')
    total_revenue = payments_total + extra_orders_total

    writer.writerow(['Payments Revenue', f'¥{payments_total}'])
    writer.writerow(['Extra Orders Revenue', f'¥{extra_orders_total}'])
    writer.writerow(['Total Revenue', f'¥{total_revenue}'])

    return response


# ============================================================================
# API Endpoints
# ============================================================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_kpis(request):
    """API endpoint for dashboard KPIs."""
    kpis = get_dashboard_kpis()
    return Response(kpis)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_revenue_daily(request):
    """API endpoint for daily revenue data."""
    days = int(request.GET.get('days', 30))
    revenue_data = get_daily_revenue(days)
    return Response(revenue_data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_packages_distribution(request):
    """API endpoint for package distribution data."""
    distribution = get_package_distribution()
    return Response(distribution)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_expiring_soon(request):
    """API endpoint for expiring soon subscriptions."""
    days = int(request.GET.get('days', 7))
    subscriptions = get_expiring_soon_subscriptions(days)
    serializer = SubscriptionSerializer(subscriptions, many=True)
    return Response(serializer.data)
