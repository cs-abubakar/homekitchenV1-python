"""
Tests for Home Kitchen canteen app.
"""
from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Student, Subscription, Payment, ExtraOrder
from .services import (
    create_subscription, renew_subscription, get_dashboard_kpis,
    DEFAULT_ONE_TIME_PRICE, DEFAULT_TWO_TIME_PRICE
)


class StudentModelTest(TestCase):
    """Test Student model."""

    def setUp(self):
        self.student = Student.objects.create(
            username='S2024001',
            full_name='Test Student',
            phone='13800138000',
            is_active=True
        )

    def test_student_creation(self):
        """Test student is created correctly."""
        self.assertEqual(self.student.username, 'S2024001')
        self.assertEqual(self.student.full_name, 'Test Student')
        self.assertTrue(self.student.is_active)

    def test_student_str(self):
        """Test student string representation."""
        self.assertEqual(str(self.student), 'Test Student (S2024001)')

    def test_has_active_subscription(self):
        """Test checking for active subscription."""
        self.assertFalse(self.student.has_active_subscription())

        # Create active subscription
        create_subscription(self.student, 'ONE_TIME')
        self.assertTrue(self.student.has_active_subscription())


class SubscriptionModelTest(TestCase):
    """Test Subscription model."""

    def setUp(self):
        self.student = Student.objects.create(
            username='S2024001',
            full_name='Test Student'
        )

    def test_subscription_status_computation(self):
        """Test subscription status is computed correctly."""
        today = date.today()

        # Active subscription
        sub = Subscription.objects.create(
            student=self.student,
            package_type='ONE_TIME',
            price=DEFAULT_ONE_TIME_PRICE,
            start_date=today,
            end_date=today + timedelta(days=20)
        )
        self.assertEqual(sub.status, 'ACTIVE')

        # Expiring soon subscription
        sub.end_date = today + timedelta(days=5)
        sub.save()
        self.assertEqual(sub.status, 'EXPIRING_SOON')

        # Expired subscription
        sub.end_date = today - timedelta(days=1)
        sub.save()
        self.assertEqual(sub.status, 'EXPIRED')

    def test_days_until_expiry(self):
        """Test days until expiry calculation."""
        today = date.today()
        sub = Subscription.objects.create(
            student=self.student,
            package_type='ONE_TIME',
            price=DEFAULT_ONE_TIME_PRICE,
            start_date=today,
            end_date=today + timedelta(days=10)
        )
        self.assertEqual(sub.days_until_expiry(), 10)

        # Expired subscription returns 0
        sub.end_date = today - timedelta(days=5)
        sub.save()
        self.assertEqual(sub.days_until_expiry(), 0)


class ServicesTest(TestCase):
    """Test business logic services."""

    def setUp(self):
        self.student = Student.objects.create(
            username='S2024001',
            full_name='Test Student'
        )

    def test_create_subscription(self):
        """Test creating a new subscription."""
        sub = create_subscription(
            student=self.student,
            package_type='ONE_TIME'
        )
        self.assertEqual(sub.package_type, 'ONE_TIME')
        self.assertEqual(sub.price, DEFAULT_ONE_TIME_PRICE)
        self.assertEqual(sub.student, self.student)

    def test_create_subscription_closes_existing(self):
        """Test creating new subscription closes existing active ones."""
        # Create first subscription
        sub1 = create_subscription(self.student, 'ONE_TIME')
        self.assertEqual(sub1.status, 'ACTIVE')

        # Create second subscription
        sub2 = create_subscription(self.student, 'TWO_TIME')

        # First subscription should be expired
        sub1.refresh_from_db()
        self.assertEqual(sub1.status, 'EXPIRED')
        self.assertEqual(sub2.status, 'ACTIVE')

    def test_renew_subscription(self):
        """Test renewing a subscription."""
        old_sub = create_subscription(self.student, 'ONE_TIME')
        old_sub_id = old_sub.id

        new_sub = renew_subscription(old_sub)

        # Old subscription should be expired
        old_sub.refresh_from_db()
        self.assertEqual(old_sub.status, 'EXPIRED')

        # New subscription should be active
        self.assertEqual(new_sub.status, 'ACTIVE')
        self.assertEqual(new_sub.package_type, old_sub.package_type)
        self.assertNotEqual(new_sub.id, old_sub_id)

    def test_get_dashboard_kpis(self):
        """Test dashboard KPIs calculation."""
        # Create some test data
        today = date.today()

        # Active subscription
        create_subscription(
            self.student,
            'ONE_TIME',
            start_date=today - timedelta(days=5)
        )

        # Payment this month
        Payment.objects.create(
            student=self.student,
            amount=Decimal('500.00'),
            method='CASH'
        )

        # Extra order this month
        ExtraOrder.objects.create(
            student=self.student,
            item_name='Tea',
            price=Decimal('10.00')
        )

        kpis = get_dashboard_kpis()

        self.assertEqual(kpis['active_packages'], 1)
        self.assertEqual(kpis['revenue_month'], Decimal('500.00'))
        self.assertEqual(kpis['extra_orders_month'], Decimal('10.00'))


class ViewsTest(TestCase):
    """Test views."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            is_staff=True
        )
        self.student = Student.objects.create(
            username='S2024001',
            full_name='Test Student'
        )

    def test_dashboard_requires_login(self):
        """Test dashboard requires authentication."""
        response = self.client.get(reverse('canteen:dashboard'))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_dashboard_view(self):
        """Test dashboard view with login."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('canteen:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('kpis', response.context)

    def test_students_list_view(self):
        """Test students list view."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('canteen:students_list'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('page_obj', response.context)

    def test_student_detail_view(self):
        """Test student detail view."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(
            reverse('canteen:student_detail', args=[self.student.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['student'], self.student)

    def test_reports_view(self):
        """Test reports view."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('canteen:reports'))
        self.assertEqual(response.status_code, 200)


class AdminTest(TestCase):
    """Test Django admin customizations."""

    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            username='admin',
            password='admin123',
            email='admin@example.com'
        )

    def test_admin_student_list(self):
        """Test admin student list page."""
        self.client.login(username='admin', password='admin123')
        response = self.client.get('/admin/canteen/student/')
        self.assertEqual(response.status_code, 200)

    def test_admin_subscription_list(self):
        """Test admin subscription list page."""
        self.client.login(username='admin', password='admin123')
        response = self.client.get('/admin/canteen/subscription/')
        self.assertEqual(response.status_code, 200)
