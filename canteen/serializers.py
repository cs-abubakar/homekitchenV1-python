"""
DRF Serializers for Home Kitchen API endpoints.
"""
from rest_framework import serializers
from .models import Student, Subscription, Payment, ExtraOrder


class StudentSerializer(serializers.ModelSerializer):
    """Serializer for Student model."""

    has_active_subscription = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = ['id', 'username', 'full_name', 'phone', 'is_active', 'has_active_subscription', 'created_at']

    def get_has_active_subscription(self, obj):
        """Check if student has an active subscription."""
        return obj.has_active_subscription()


class SubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for Subscription model."""

    student_name = serializers.CharField(source='student.full_name', read_only=True)
    days_left = serializers.SerializerMethodField()
    package_type_display = serializers.CharField(source='get_package_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Subscription
        fields = ['id', 'student', 'student_name', 'package_type', 'package_type_display',
                 'price', 'start_date', 'end_date', 'status', 'status_display', 'days_left', 'notes']

    def get_days_left(self, obj):
        """Get days until expiry."""
        return obj.days_until_expiry()


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payment model."""

    student_name = serializers.CharField(source='student.full_name', read_only=True)
    method_display = serializers.CharField(source='get_method_display', read_only=True)

    class Meta:
        model = Payment
        fields = ['id', 'student', 'student_name', 'subscription', 'amount',
                 'method', 'method_display', 'reference_no', 'paid_at', 'note']


class ExtraOrderSerializer(serializers.ModelSerializer):
    """Serializer for ExtraOrder model."""

    student_name = serializers.CharField(source='student.full_name', read_only=True)

    class Meta:
        model = ExtraOrder
        fields = ['id', 'student', 'student_name', 'item_name', 'price', 'created_at', 'note']
