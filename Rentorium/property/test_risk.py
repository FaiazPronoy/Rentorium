import json

from django.test import TestCase
from django.urls import reverse

from authentication.models import UserProfile
from property.models import AllProperty
from property.risk import signals_for
from property.tests import PASSWORD, make_listing, make_user


class RiskSignalTests(TestCase):
    def setUp(self):
        _, self.owner = make_user('owner@test.com', 'Owner', UserProfile.Role.OWNER)
        _, self.other = make_user('other@test.com', 'Other', UserProfile.Role.OWNER)
        for price in (30000, 32000, 34000, 36000):
            make_listing(self.other, Price=price, Total_area_in_sqft=1000, Property_Name=f'Flat priced {price}')

    def kinds(self, listing):
        return [s['kind'] for s in signals_for([listing])[listing.pk]]

    def test_a_normal_price_raises_nothing(self):
        listing = make_listing(self.owner, status='pending', Price=33000, Total_area_in_sqft=1000, Property_Name='Ordinary flat')
        self.assertEqual(self.kinds(listing), [])

    def test_a_price_far_below_the_area_flags_it_and_says_how_many_it_compared(self):
        listing = make_listing(self.owner, status='pending', Price=9000, Total_area_in_sqft=1000, Property_Name='Cheap flat')
        signal = signals_for([listing])[listing.pk][0]
        self.assertEqual(signal['kind'], 'price')
        self.assertIn('4 live listings', signal['text'])

    def test_too_few_listings_to_compare_raises_nothing(self):
        listing = make_listing(self.owner, status='pending', Area='Uttara', Price=1000, Total_area_in_sqft=1000)
        self.assertNotIn('price', self.kinds(listing))

    def test_a_number_shared_by_another_account_is_flagged(self):
        self.owner.contact_no = '01711000000'
        self.owner.save()
        self.other.contact_no = '01711000000'
        self.other.save()
        listing = make_listing(self.owner, status='pending', Price=33000, Total_area_in_sqft=1000)
        self.assertIn('phone', self.kinds(listing))

    def test_the_same_title_from_another_owner_is_flagged(self):
        listing = make_listing(self.owner, status='pending', Price=33000, Total_area_in_sqft=1000, Property_Name='flat priced  30000')
        self.assertIn('duplicate', self.kinds(listing))

    def test_the_agent_queue_shows_the_signals(self):
        _, agent = make_user('agent@test.com', 'Agent', agent=True)
        make_listing(self.owner, status='pending', Price=9000, Total_area_in_sqft=1000, Property_Name='Cheap flat')
        self.client.login(username='agent@test.com', password=PASSWORD)
        self.assertContains(self.client.get(reverse('agent_dashboard')), 'below the area median')


class ExportTests(TestCase):
    def test_a_person_can_download_their_own_data_and_nobody_elses(self):
        _, me = make_user('me@test.com', 'Me', UserProfile.Role.OWNER)
        _, other = make_user('other@test.com', 'Other', UserProfile.Role.OWNER)
        make_listing(me, Property_Name='My own flat')
        make_listing(other, Property_Name='Someone elses flat')
        self.client.login(username='me@test.com', password=PASSWORD)
        response = self.client.get(reverse('export_my_data'))
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertIn('attachment', response['Content-Disposition'])
        data = json.loads(response.content)
        self.assertEqual(data['profile']['email'], 'me@test.com')
        self.assertEqual([l['title'] for l in data['listings']], ['My own flat'])
        self.assertNotIn('Someone elses flat', response.content.decode())
        self.assertNotIn('password', response.content.decode().lower())

    def test_signed_out_visitors_are_sent_to_sign_in(self):
        response = self.client.get(reverse('export_my_data'))
        self.assertEqual(response.status_code, 302)
