"""
Management command to update subscription statuses.
Should be run daily to keep statuses current.
"""
from django.core.management.base import BaseCommand
from canteen.services import update_all_subscription_statuses


class Command(BaseCommand):
    help = 'Update subscription statuses based on current date (ACTIVE/EXPIRING_SOON/EXPIRED)'

    def handle(self, *args, **options):
        self.stdout.write('Updating subscription statuses...')

        updated_count = update_all_subscription_statuses()

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully updated {updated_count} subscription(s)'
            )
        )
