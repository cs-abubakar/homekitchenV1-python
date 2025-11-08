"""
Models for Home Kitchen canteen management system.
"""
import uuid
from datetime import date, timedelta
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


class Student(models.Model):
    """
    Student entity - represents a student who can subscribe to meal packages.
    Username can be Student ID or WeChat ID.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=100, unique=True, db_index=True,
                                help_text="Student ID or WeChat ID")
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True, null=True)
    is_active = models.BooleanField(default=True, help_text="Is this student account active?")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Student'
        verbose_name_plural = 'Students'
        indexes = [
            models.Index(fields=['username']),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.username})"

    def get_active_subscription(self):
        """Get the current active subscription for this student."""
        return self.subscriptions.filter(
            status__in=['ACTIVE', 'EXPIRING_SOON']
        ).first()

    def has_active_subscription(self):
        """Check if student has an active subscription."""
        return self.get_active_subscription() is not None


class Subscription(models.Model):
    """
    Subscription entity - represents a meal package subscription for a student.
    """
    PACKAGE_CHOICES = [
        ('ONE_TIME', 'One-Time (Brunch)'),
        ('TWO_TIME', 'Two-Time (Brunch + Dinner)'),
    ]

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('EXPIRING_SOON', 'Expiring Soon'),
        ('EXPIRED', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='subscriptions')
    package_type = models.CharField(max_length=20, choices=PACKAGE_CHOICES, db_index=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    start_date = models.DateField(default=date.today)
    end_date = models.DateField(db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE', db_index=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date']
        verbose_name = 'Subscription'
        verbose_name_plural = 'Subscriptions'
        indexes = [
            models.Index(fields=['end_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.get_package_type_display()} ({self.status})"

    def save(self, *args, **kwargs):
        """Override save to auto-compute status before saving."""
        self.update_status()
        super().save(*args, **kwargs)

    def update_status(self):
        """Compute and update the subscription status based on dates."""
        today = date.today()

        if today > self.end_date:
            self.status = 'EXPIRED'
        elif (self.end_date - today).days <= 7:
            self.status = 'EXPIRING_SOON'
        else:
            self.status = 'ACTIVE'

    def days_until_expiry(self):
        """Calculate days remaining until expiry."""
        today = date.today()
        if today > self.end_date:
            return 0
        return (self.end_date - today).days


class Payment(models.Model):
    """
    Payment entity - records all payment transactions.
    """
    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Cash'),
        ('WECHAT_PAY', 'WeChat Pay'),
        ('ALIPAY', 'Alipay'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payments')
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='payments',
                                    help_text="Link to subscription if this payment is for a package")
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, db_index=True)
    reference_no = models.CharField(max_length=100, blank=True, null=True,
                                   help_text="Transaction reference number")
    paid_at = models.DateTimeField(default=timezone.now, db_index=True)
    note = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-paid_at']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
        indexes = [
            models.Index(fields=['paid_at']),
            models.Index(fields=['method']),
        ]

    def __str__(self):
        return f"{self.student.full_name} - ¥{self.amount} ({self.get_method_display()})"


class ExtraOrder(models.Model):
    """
    ExtraOrder entity - represents items ordered outside of the subscription package.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='extra_orders')
    item_name = models.CharField(max_length=200, help_text="Name of the item (e.g., tea, snacks)")
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    note = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Extra Order'
        verbose_name_plural = 'Extra Orders'
        indexes = [
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.student.full_name} - {self.item_name} (¥{self.price})"
