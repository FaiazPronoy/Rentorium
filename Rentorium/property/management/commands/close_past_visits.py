from django.core.management.base import BaseCommand
from django.utils import timezone

from property.models import Booking


class Command(BaseCommand):
    help = 'Closes visits whose date has passed. Safe to run as often as you like.'

    def handle(self, *args, **options):
        today = timezone.localdate()
        done = Booking.objects.filter(status=Booking.Status.ACCEPTED, visit_date__lt=today).update(
            status=Booking.Status.COMPLETED, updated_at=timezone.now())
        expired = Booking.objects.filter(status=Booking.Status.PENDING, visit_date__lt=today).update(
            status=Booking.Status.DECLINED, owner_response='The date passed without a reply.',
            updated_at=timezone.now())
        self.stdout.write(f'{done} visits completed, {expired} requests expired.')
