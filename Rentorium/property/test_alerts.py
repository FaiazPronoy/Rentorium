from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from authentication.models import Notification, UserProfile
from property.models import SavedSearch
from property.tests import make_listing, make_user


class SearchAlertTests(TestCase):
    def setUp(self):
        _, self.owner = make_user('owner@test.com', 'Owner', UserProfile.Role.OWNER)
        _, self.renter = make_user('renter@test.com', 'Renter')
        self.search = SavedSearch.objects.create(
            profile=self.renter, label='Gulshan rentals', query_string='area=Gulshan&property_on=rent',
            last_checked=timezone.now() - timedelta(days=1),
        )

    def run_alerts(self):
        call_command('send_search_alerts', stdout=StringIO())
        return Notification.objects.filter(profile=self.renter, kind='alert')

    def test_a_new_match_is_announced_with_the_count(self):
        make_listing(self.owner, Area='Gulshan', Property_on='rent')
        notes = self.run_alerts()
        self.assertEqual(notes.count(), 1)
        self.assertIn('1 new listing for "Gulshan rentals"', notes.first().body)

    def test_the_same_listing_is_not_announced_twice(self):
        make_listing(self.owner, Area='Gulshan', Property_on='rent')
        self.run_alerts()
        self.assertEqual(self.run_alerts().count(), 1)

    def test_a_listing_that_does_not_match_is_ignored(self):
        make_listing(self.owner, Area='Banani', Property_on='rent')
        make_listing(self.owner, Area='Gulshan', Property_on='sale')
        self.assertEqual(self.run_alerts().count(), 0)

    def test_hidden_listings_are_never_announced(self):
        make_listing(self.owner, Area='Gulshan', Property_on='rent', status='pending')
        self.assertEqual(self.run_alerts().count(), 0)

    def test_alerts_can_be_turned_off(self):
        self.search.alert_enabled = False
        self.search.save()
        make_listing(self.owner, Area='Gulshan', Property_on='rent')
        self.assertEqual(self.run_alerts().count(), 0)
