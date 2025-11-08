"""
Management command to seed demo data for development and testing.
"""
from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from canteen.models import Student, Subscription, Payment, ExtraOrder
from canteen.services import create_subscription, DEFAULT_ONE_TIME_PRICE, DEFAULT_TWO_TIME_PRICE


class Command(BaseCommand):
    help = 'Seed demo data: users, groups, students, subscriptions, payments, and extra orders'

    def handle(self, *args, **options):
        self.stdout.write('Seeding demo data...')

        # Create groups with permissions
        self.create_groups()

        # Create demo users
        self.create_users()

        # Create demo students
        students = self.create_students()

        # Create subscriptions
        self.create_subscriptions(students)

        # Create payments
        self.create_payments(students)

        # Create extra orders
        self.create_extra_orders(students)

        self.stdout.write(self.style.SUCCESS('Demo data seeded successfully!'))

    def create_groups(self):
        """Create user groups with appropriate permissions."""
        self.stdout.write('Creating groups...')

        # Admin group - all permissions
        admin_group, created = Group.objects.get_or_create(name='Admin')
        if created:
            admin_group.permissions.set(Permission.objects.all())

        # Manager group - view permissions
        manager_group, created = Group.objects.get_or_create(name='Manager')
        if created:
            view_perms = Permission.objects.filter(codename__startswith='view_')
            manager_group.permissions.set(view_perms)

        # Cashier group - specific permissions
        cashier_group, created = Group.objects.get_or_create(name='Cashier')
        if created:
            ct_student = ContentType.objects.get_for_model(Student)
            ct_subscription = ContentType.objects.get_for_model(Subscription)
            ct_payment = ContentType.objects.get_for_model(Payment)
            ct_extra = ContentType.objects.get_for_model(ExtraOrder)

            perms = Permission.objects.filter(
                content_type__in=[ct_student, ct_subscription, ct_payment, ct_extra]
            ).filter(
                codename__in=[
                    'view_student', 'view_subscription', 'view_payment', 'view_extraorder',
                    'add_payment', 'add_extraorder', 'change_subscription'
                ]
            )
            cashier_group.permissions.set(perms)

    def create_users(self):
        """Create demo users."""
        self.stdout.write('Creating users...')

        # Superuser
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='Admin!234'
            )
            self.stdout.write(f'  Created superuser: admin / Admin!234')

        # Manager user
        if not User.objects.filter(username='manager').exists():
            manager = User.objects.create_user(
                username='manager',
                email='manager@example.com',
                password='Manager!234',
                is_staff=True
            )
            manager.groups.add(Group.objects.get(name='Manager'))
            self.stdout.write(f'  Created manager: manager / Manager!234')

        # Cashier user
        if not User.objects.filter(username='cashier').exists():
            cashier = User.objects.create_user(
                username='cashier',
                email='cashier@example.com',
                password='Cashier!234',
                is_staff=True
            )
            cashier.groups.add(Group.objects.get(name='Cashier'))
            self.stdout.write(f'  Created cashier: cashier / Cashier!234')

    def create_students(self):
        """Create demo students."""
        self.stdout.write('Creating students...')

        students_data = [
            {'username': 'S2024001', 'full_name': '张伟', 'phone': '13800138001'},
            {'username': 'S2024002', 'full_name': '李娜', 'phone': '13800138002'},
            {'username': 'S2024003', 'full_name': '王强', 'phone': '13800138003'},
            {'username': 'WX_abc123', 'full_name': '刘洋', 'phone': '13800138004'},
            {'username': 'WX_def456', 'full_name': '陈静', 'phone': ''},
        ]

        students = []
        for data in students_data:
            student, created = Student.objects.get_or_create(
                username=data['username'],
                defaults={
                    'full_name': data['full_name'],
                    'phone': data['phone'],
                    'is_active': True
                }
            )
            students.append(student)
            if created:
                self.stdout.write(f'  Created student: {student.username} - {student.full_name}')

        return students

    def create_subscriptions(self, students):
        """Create demo subscriptions."""
        self.stdout.write('Creating subscriptions...')

        today = date.today()

        # Student 1: Active subscription (ONE_TIME)
        if not students[0].subscriptions.filter(status__in=['ACTIVE', 'EXPIRING_SOON']).exists():
            sub1 = create_subscription(
                student=students[0],
                package_type='ONE_TIME',
                start_date=today - timedelta(days=10),
                duration=30
            )
            self.stdout.write(f'  Created active subscription for {students[0].full_name}')

        # Student 2: Expiring soon subscription (TWO_TIME)
        if not students[1].subscriptions.filter(status__in=['ACTIVE', 'EXPIRING_SOON']).exists():
            sub2 = create_subscription(
                student=students[1],
                package_type='TWO_TIME',
                start_date=today - timedelta(days=25),
                duration=30
            )
            self.stdout.write(f'  Created expiring-soon subscription for {students[1].full_name}')

        # Student 3: Active subscription (TWO_TIME)
        if not students[2].subscriptions.filter(status__in=['ACTIVE', 'EXPIRING_SOON']).exists():
            sub3 = create_subscription(
                student=students[2],
                package_type='TWO_TIME',
                start_date=today - timedelta(days=5),
                duration=30
            )
            self.stdout.write(f'  Created active subscription for {students[2].full_name}')

        # Student 4: Expired subscription
        if not students[3].subscriptions.exists():
            sub4 = Subscription.objects.create(
                student=students[3],
                package_type='ONE_TIME',
                price=DEFAULT_ONE_TIME_PRICE,
                start_date=today - timedelta(days=60),
                end_date=today - timedelta(days=30),
                status='EXPIRED'
            )
            self.stdout.write(f'  Created expired subscription for {students[3].full_name}')

    def create_payments(self, students):
        """Create demo payments."""
        self.stdout.write('Creating payments...')

        now = timezone.now()

        payments_data = [
            {
                'student': students[0],
                'amount': DEFAULT_ONE_TIME_PRICE,
                'method': 'WECHAT_PAY',
                'reference_no': 'WX20240101001',
                'paid_at': now - timedelta(days=10),
            },
            {
                'student': students[1],
                'amount': DEFAULT_TWO_TIME_PRICE,
                'method': 'ALIPAY',
                'reference_no': 'ALI20240101002',
                'paid_at': now - timedelta(days=25),
            },
            {
                'student': students[2],
                'amount': DEFAULT_TWO_TIME_PRICE,
                'method': 'CASH',
                'reference_no': '',
                'paid_at': now - timedelta(days=5),
            },
            {
                'student': students[0],
                'amount': Decimal('50.00'),
                'method': 'WECHAT_PAY',
                'reference_no': 'WX20240102001',
                'paid_at': now - timedelta(days=2),
                'note': 'Additional payment'
            },
        ]

        for data in payments_data:
            if not Payment.objects.filter(
                student=data['student'],
                reference_no=data.get('reference_no', '')
            ).exists():
                # Link to subscription if it's a subscription payment
                subscription = None
                if data['amount'] in [DEFAULT_ONE_TIME_PRICE, DEFAULT_TWO_TIME_PRICE]:
                    subscription = data['student'].get_active_subscription()

                Payment.objects.create(
                    student=data['student'],
                    subscription=subscription,
                    amount=data['amount'],
                    method=data['method'],
                    reference_no=data.get('reference_no', ''),
                    paid_at=data['paid_at'],
                    note=data.get('note', '')
                )
                self.stdout.write(f'  Created payment: ¥{data["amount"]} for {data["student"].full_name}')

    def create_extra_orders(self, students):
        """Create demo extra orders."""
        self.stdout.write('Creating extra orders...')

        now = timezone.now()

        orders_data = [
            {
                'student': students[0],
                'item_name': '绿茶',
                'price': Decimal('5.00'),
                'created_at': now - timedelta(days=3),
            },
            {
                'student': students[1],
                'item_name': '咖啡',
                'price': Decimal('15.00'),
                'created_at': now - timedelta(days=2),
            },
            {
                'student': students[2],
                'item_name': '小吃',
                'price': Decimal('10.00'),
                'created_at': now - timedelta(days=1),
            },
        ]

        for data in orders_data:
            if not ExtraOrder.objects.filter(
                student=data['student'],
                item_name=data['item_name'],
                created_at=data['created_at']
            ).exists():
                ExtraOrder.objects.create(
                    student=data['student'],
                    item_name=data['item_name'],
                    price=data['price'],
                    created_at=data['created_at']
                )
                self.stdout.write(f'  Created extra order: {data["item_name"]} for {data["student"].full_name}')
