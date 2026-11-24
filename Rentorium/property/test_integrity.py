from datetime import time, timedelta
from io import StringIO

from django.core.files.base import ContentFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from agents.models import AgentAction
from authentication.models import Notification, UserProfile
from property.models import AllProperty, Booking, PropertyReview, PropertyView
from property.tests import PASSWORD, make_listing, make_user


class Base(TestCase):
    def setUp(self):
        _, self.owner = make_user('owner@test.com', 'Owner', UserProfile.Role.OWNER)
        _, self.renter = make_user('renter@test.com', 'Renter')
        _, self.agent = make_user('agent@test.com', 'Agent', agent=True)

    def sign_in(self, email):
        self.client.login(username=email, password=PASSWORD)

    def visit(self, listing, status=Booking.Status.COMPLETED, days=-3):
        return Booking.objects.create(
            property=listing, renter=self.renter, owner=listing.user,
            visit_date=timezone.localdate() + timedelta(days=days), visit_time=time(11), status=status,
        )


class PapersCheckedTests(Base):
    def with_paper(self, **kw):
        listing = make_listing(self.owner, **kw)
        listing.Property_Documents.save('deed.pdf', ContentFile(b'%PDF-1.4'), save=True)
        return listing

    def test_a_file_alone_earns_no_badge(self):
        self.assertFalse(self.with_paper().papers_checked)

    def test_an_agent_check_earns_the_badge_and_records_who(self):
        listing = self.with_paper()
        self.sign_in('agent@test.com')
        self.client.post(reverse('verify_documents', args=[listing.pk]))
        listing = AllProperty.objects.get(pk=listing.pk)
        self.assertTrue(listing.papers_checked)
        self.assertEqual(listing.papers_verified_by, self.agent)

    def test_a_new_paper_needs_checking_again(self):
        listing = self.with_paper()
        self.sign_in('agent@test.com')
        self.client.post(reverse('verify_documents', args=[listing.pk]))
        listing = AllProperty.objects.get(pk=listing.pk)
        listing.Property_Documents.save('other.pdf', ContentFile(b'%PDF-1.4 changed'), save=True)
        self.assertFalse(AllProperty.objects.get(pk=listing.pk).papers_checked)


class WorkflowTests(Base):
    def approve(self, listing):
        self.sign_in('agent@test.com')
        self.client.post(reverse('approve_property', args=[listing.pk]))
        return AllProperty.objects.get(pk=listing.pk)

    def test_a_pending_listing_can_be_approved(self):
        self.assertEqual(self.approve(make_listing(self.owner, status='pending')).status, 'approved')

    def test_terminal_and_draft_listings_cannot_jump_to_live(self):
        for status in ('rented', 'draft', 'rejected'):
            listing = make_listing(self.owner, status=status)
            self.assertEqual(self.approve(listing).status, status, status)

    def test_an_agent_cannot_approve_their_own_listing(self):
        listing = make_listing(self.agent, status='pending')
        self.assertEqual(self.approve(listing).status, 'pending')
        self.assertFalse(AgentAction.objects.filter(property=listing, action='approved').exists())

    def test_a_rejected_listing_cannot_be_rejected_again(self):
        listing = make_listing(self.owner, status='rejected', rejection_reason='First')
        self.sign_in('agent@test.com')
        self.client.post(reverse('reject_property', args=[listing.pk]), {'reason': 'Second'})
        self.assertEqual(AllProperty.objects.get(pk=listing.pk).rejection_reason, 'First')

    def test_withdrawing_approval_tells_the_owner(self):
        listing = make_listing(self.owner)
        self.sign_in('agent@test.com')
        self.client.post(reverse('cancel_approval', args=[listing.pk]), {'reason': 'Photos look wrong'})
        note = Notification.objects.filter(profile=self.owner).first()
        self.assertIsNotNone(note)
        self.assertIn('Photos look wrong', note.body)


class SuspensionTests(Base):
    def test_lifting_does_not_publish_what_the_owner_hid(self):
        mine = make_listing(self.owner, is_archived=True)
        live = make_listing(self.owner)
        self.owner.suspend(by=self.agent, reason='x')
        self.owner.lift_suspension(by=self.agent)
        self.assertTrue(AllProperty.objects.get(pk=mine.pk).is_archived)
        self.assertFalse(AllProperty.objects.get(pk=live.pk).is_archived)


class RoleTests(Base):
    def test_an_agent_can_be_demoted(self):
        self.agent.role = UserProfile.Role.RENTER
        self.agent.save()
        self.agent.refresh_from_db()
        self.assertEqual(self.agent.role, UserProfile.Role.RENTER)
        self.assertFalse(self.agent.is_agent)

    def test_the_role_decides_agent_access(self):
        self.renter.role = UserProfile.Role.AGENT
        self.renter.save()
        self.renter.refresh_from_db()
        self.assertTrue(self.renter.is_agent)


class BookingTests(Base):
    def post(self, listing, day):
        return self.client.post(reverse('book_property', args=[listing.pk]), {'visit_date': day.isoformat(), 'visit_time': '11:00'})

    def test_a_slot_can_be_requested_again_after_cancelling(self):
        listing = make_listing(self.owner)
        day = timezone.localdate() + timedelta(days=4)
        self.visit(listing, Booking.Status.CANCELLED, days=4)
        self.sign_in('renter@test.com')
        self.post(listing, day)
        self.assertEqual(Booking.objects.filter(property=listing, status='pending').count(), 1)

    def test_two_open_requests_for_one_slot_are_refused_by_the_database(self):
        listing = make_listing(self.owner)
        self.visit(listing, Booking.Status.PENDING, days=4)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.visit(listing, Booking.Status.PENDING, days=4)

    def test_opening_the_visits_page_changes_nothing(self):
        booking = self.visit(make_listing(self.owner), Booking.Status.ACCEPTED)
        self.sign_in('renter@test.com')
        response = self.client.get(reverse('bookings'))
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'accepted')
        self.assertContains(response, 'Completed')

    def test_the_command_closes_past_visits(self):
        accepted = self.visit(make_listing(self.owner), Booking.Status.ACCEPTED)
        pending = self.visit(make_listing(self.owner), Booking.Status.PENDING)
        upcoming = self.visit(make_listing(self.owner), Booking.Status.ACCEPTED, days=3)
        call_command('close_past_visits', stdout=StringIO())
        for row in (accepted, pending, upcoming):
            row.refresh_from_db()
        self.assertEqual((accepted.status, pending.status, upcoming.status), ('completed', 'declined', 'accepted'))

    def test_a_past_request_cannot_be_accepted(self):
        booking = self.visit(make_listing(self.owner), Booking.Status.PENDING)
        self.sign_in('owner@test.com')
        self.client.post(reverse('booking_action', args=[booking.pk, 'accept']))
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'pending')


class ReviewRuleTests(Base):
    body = {'rating': 4, 'title': 'Fair', 'comment': 'A decent place with good light in the morning.'}

    def write(self, listing):
        self.sign_in('renter@test.com')
        self.client.post(reverse('write_review', args=[listing.pk]), self.body)
        return PropertyReview.objects.filter(property=listing).count()

    def test_no_visit_means_no_review(self):
        self.assertEqual(self.write(make_listing(self.owner)), 0)

    def test_a_pending_or_future_visit_is_not_enough(self):
        listing = make_listing(self.owner)
        self.visit(listing, Booking.Status.ACCEPTED, days=3)
        self.assertEqual(self.write(listing), 0)

    def test_a_completed_visit_allows_it(self):
        listing = make_listing(self.owner)
        self.visit(listing)
        self.assertEqual(self.write(listing), 1)

    def test_an_accepted_visit_in_the_past_allows_it(self):
        listing = make_listing(self.owner)
        self.visit(listing, Booking.Status.ACCEPTED)
        self.assertEqual(self.write(listing), 1)

    def test_a_hidden_listing_takes_no_reviews(self):
        listing = make_listing(self.owner, status='pending')
        self.visit(listing)
        self.assertEqual(self.write(listing), 0)


class ViewCounterTests(Base):
    def test_the_database_refuses_a_second_view_row(self):
        listing = make_listing(self.owner)
        today = timezone.localdate()
        PropertyView.objects.create(property=listing, profile=self.renter, viewed_on=today)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PropertyView.objects.create(property=listing, profile=self.renter, viewed_on=today)

    def test_registering_twice_counts_once(self):
        listing = make_listing(self.owner)
        self.assertTrue(listing.register_view(self.renter))
        self.assertFalse(listing.register_view(self.renter))
        self.assertEqual(AllProperty.objects.get(pk=listing.pk).view_count, 1)
