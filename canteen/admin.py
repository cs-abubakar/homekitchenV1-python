"""
Django Admin customization for Home Kitchen models.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import Student, Subscription, Payment, ExtraOrder
from .services import renew_subscription


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    """Admin interface for Student model."""

    list_display = ['username', 'full_name', 'phone', 'is_active', 'has_subscription', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['username', 'full_name', 'phone']
    readonly_fields = ['id', 'created_at']
    list_per_page = 25

    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'username', 'full_name', 'phone')
        }),
        ('Status', {
            'fields': ('is_active', 'created_at')
        }),
    )

    def has_subscription(self, obj):
        """Display if student has an active subscription."""
        has_active = obj.has_active_subscription()
        if has_active:
            return format_html('<span style="color: green;">✓ Active</span>')
        return format_html('<span style="color: red;">✗ None</span>')
    has_subscription.short_description = 'Subscription Status'

    actions = ['activate_students', 'deactivate_students']

    def activate_students(self, request, queryset):
        """Bulk action to activate students."""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} student(s) activated.')
    activate_students.short_description = 'Activate selected students'

    def deactivate_students(self, request, queryset):
        """Bulk action to deactivate students."""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} student(s) deactivated.')
    deactivate_students.short_description = 'Deactivate selected students'


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """Admin interface for Subscription model."""

    list_display = ['student_name', 'package_type', 'price_display', 'start_date', 'end_date', 'days_left', 'status_badge', 'created_at']
    list_filter = ['status', 'package_type', 'start_date', 'end_date']
    search_fields = ['student__username', 'student__full_name']
    readonly_fields = ['id', 'status', 'created_at', 'updated_at']
    date_hierarchy = 'start_date'
    list_per_page = 25

    fieldsets = (
        ('Student Information', {
            'fields': ('student',)
        }),
        ('Package Details', {
            'fields': ('package_type', 'price', 'start_date', 'end_date')
        }),
        ('Status', {
            'fields': ('status', 'notes')
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def student_name(self, obj):
        """Display student full name."""
        return obj.student.full_name
    student_name.short_description = 'Student'
    student_name.admin_order_field = 'student__full_name'

    def price_display(self, obj):
        """Display price with currency symbol."""
        return f'¥{obj.price}'
    price_display.short_description = 'Price'
    price_display.admin_order_field = 'price'

    def days_left(self, obj):
        """Display days remaining."""
        days = obj.days_until_expiry()
        if days > 7:
            color = 'green'
        elif days > 0:
            color = 'orange'
        else:
            color = 'red'
        return format_html(f'<span style="color: {color};">{days} days</span>')
    days_left.short_description = 'Days Left'

    def status_badge(self, obj):
        """Display status with color badge."""
        colors = {
            'ACTIVE': 'green',
            'EXPIRING_SOON': 'orange',
            'EXPIRED': 'red',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    status_badge.admin_order_field = 'status'

    actions = ['renew_subscriptions']

    def renew_subscriptions(self, request, queryset):
        """Bulk action to renew selected subscriptions."""
        count = 0
        for subscription in queryset:
            renew_subscription(subscription)
            count += 1
        self.message_user(request, f'{count} subscription(s) renewed.')
    renew_subscriptions.short_description = 'Renew selected subscriptions'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Admin interface for Payment model."""

    list_display = ['student_name', 'amount_display', 'method', 'reference_no', 'subscription_link', 'paid_at', 'created_at']
    list_filter = ['method', 'paid_at', 'created_at']
    search_fields = ['student__username', 'student__full_name', 'reference_no']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'paid_at'
    list_per_page = 25

    fieldsets = (
        ('Payment Information', {
            'fields': ('student', 'subscription', 'amount', 'method', 'reference_no')
        }),
        ('Timing', {
            'fields': ('paid_at',)
        }),
        ('Additional Details', {
            'fields': ('note',)
        }),
        ('Metadata', {
            'fields': ('id', 'created_at'),
            'classes': ('collapse',)
        }),
    )

    def student_name(self, obj):
        """Display student full name."""
        return obj.student.full_name
    student_name.short_description = 'Student'
    student_name.admin_order_field = 'student__full_name'

    def amount_display(self, obj):
        """Display amount with currency symbol."""
        return f'¥{obj.amount}'
    amount_display.short_description = 'Amount'
    amount_display.admin_order_field = 'amount'

    def subscription_link(self, obj):
        """Display link to related subscription."""
        if obj.subscription:
            url = reverse('admin:canteen_subscription_change', args=[obj.subscription.id])
            return format_html('<a href="{}">View Subscription</a>', url)
        return '-'
    subscription_link.short_description = 'Subscription'


@admin.register(ExtraOrder)
class ExtraOrderAdmin(admin.ModelAdmin):
    """Admin interface for ExtraOrder model."""

    list_display = ['student_name', 'item_name', 'price_display', 'created_at']
    list_filter = ['created_at']
    search_fields = ['student__username', 'student__full_name', 'item_name']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'created_at'
    list_per_page = 25

    fieldsets = (
        ('Order Information', {
            'fields': ('student', 'item_name', 'price')
        }),
        ('Additional Details', {
            'fields': ('note',)
        }),
        ('Metadata', {
            'fields': ('id', 'created_at'),
            'classes': ('collapse',)
        }),
    )

    def student_name(self, obj):
        """Display student full name."""
        return obj.student.full_name
    student_name.short_description = 'Student'
    student_name.admin_order_field = 'student__full_name'

    def price_display(self, obj):
        """Display price with currency symbol."""
        return f'¥{obj.price}'
    price_display.short_description = 'Price'
    price_display.admin_order_field = 'price'
