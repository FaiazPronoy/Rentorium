from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.urls import reverse
from django.utils import timezone

from authentication.models import Notification
from property.models import AllProperty, SavedSearch
from property.views import matching_listings


class Command(BaseCommand):
    help = ('Tells people about new listings that match their saved searches. '
            'Each new listing is announced once, so it is safe to run as often as you like.')

    def add_arguments(self, parser):
        parser.add_argument('--email', action='store_true', help='Also send an email to each person.')

    def handle(self, *args, **options):
        now = timezone.now()
        told = 0
        for search in SavedSearch.objects.filter(alert_enabled=True).select_related('profile'):
            # whichever is later: when they last looked, or when we last told them
            since = max(filter(None, [search.last_checked, search.last_alerted]))
            fresh = matching_listings(search).filter(created_at__gt=since).count()
            search.last_alerted = now
            search.save(update_fields=['last_alerted'])
            if not fresh:
                continue
            noun = 'listing' if fresh == 1 else 'listings'
            body = f'{fresh} new {noun} for "{search.label}".'
            Notification.push(search.profile, 'New matches for your search', body,
                              reverse('saved_searches'), Notification.Kind.ALERT)
            if options['email'] and search.profile.email:
                send_mail('New matches on Rentorium', body + ' Open your saved searches to see them.',
                          settings.DEFAULT_FROM_EMAIL, [search.profile.email], fail_silently=True)
            told += 1
        self.stdout.write(f'{told} people told about new matches.')
