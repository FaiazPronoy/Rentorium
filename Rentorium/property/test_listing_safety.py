"""The listing rules from the December 2026 security review. IDs match docs/engineering/AUDIT.md."""
import io
import tempfile
from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from agents.models import AgentAction
from authentication.models import Notification, UserProfile
from property.models import AllProperty, Booking, Conversation, PropertyReport, PropertyReview
from property.tests import make_listing, make_user


def picture(name='room.png', kind='PNG', content_type='image/png'):
    out = io.BytesIO()
    Image.new('RGB', (8, 8), 'white').save(out, kind)
    return SimpleUploadedFile(name, out.getvalue(), content_type)


class Base(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner_user, self.owner = make_user('owner@test.com', 'Owner', UserProfile.Role.OWNER)
        self.agent_user, self.agent = make_user('agent@test.com', 'Agent', agent=True)
        self.other_user, self.other = make_user('other@test.com', 'Other')
        self.listing = make_listing(self.owner)

    def add(self, *files, listing=None):
        return self.client.post(
            reverse('manage_images', args=[(listing or self.listing).pk]), {'images': files})


class GalleryUploadTests(Base):
    """R1: a file is a photo because it is one, not because the browser says so."""

    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner_user)

    def test_a_web_page_called_an_image_is_refused(self):
        self.add(SimpleUploadedFile('x.html', b'<script>alert(1)</script>', 'image/png'))
        self.assertEqual(self.listing.images.count(), 0)

    def test_a_web_page_with_a_photo_name_is_refused(self):
        self.add(SimpleUploadedFile('x.png', b'<script>alert(1)</script>', 'image/png'))
        self.assertEqual(self.listing.images.count(), 0)

    def test_a_real_photo_with_a_web_page_name_is_refused(self):
        self.add(picture('x.html'))
        self.assertEqual(self.listing.images.count(), 0)

    def test_a_drawing_that_can_hold_script_is_refused(self):
        self.add(SimpleUploadedFile('x.svg', b'<svg xmlns="http://www.w3.org/2000/svg"/>', 'image/svg+xml'))
        self.assertEqual(self.listing.images.count(), 0)

    def test_real_photos_are_taken(self):
        self.add(picture(), picture('b.JPG', 'JPEG', 'image/jpeg'), picture('c.webp', 'WEBP', 'image/webp'))
        self.assertEqual(self.listing.images.count(), 3)


class PhotoReviewTests(Base):
    """R6: photos added after approval have not been seen by an agent."""

    def test_an_owner_adding_photos_goes_back_to_the_queue(self):
        self.client.force_login(self.owner_user)
        self.add(picture())
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, AllProperty.Status.PENDING)
        self.assertTrue(Notification.objects.filter(profile=self.agent).exists())

    def test_a_refused_file_changes_nothing(self):
        self.client.force_login(self.owner_user)
        self.add(SimpleUploadedFile('x.html', b'<b>', 'image/png'))
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, AllProperty.Status.APPROVED)

    def test_an_agent_adding_photos_for_someone_leaves_it_live(self):
        self.client.force_login(self.agent_user)
        self.add(picture())
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, AllProperty.Status.APPROVED)


class AgentTrailTests(Base):
    """R7: an agent is not the judge of their own listing, and every change they make is logged."""

    FIELDS = {
        'Property_Name': 'A perfectly ordinary three bedroom flat', 'Property_Description': 'x',
        'Property_on': 'rent', 'Price': 31000, 'service_charge': 0, 'security_deposit_months': 0,
        'Total_area_in_sqft': 1200, 'furnishing': 'full', 'City': 'Dhaka', 'Area': 'Gulshan',
        'floor_number': 1, 'Floor_count': 2, 'Bedrooms': 3, 'Bathrooms': 2,
        'Number_of_Balcony': 1, 'Garage_spaces_Per_Sqft': 0,
    }

    def setUp(self):
        super().setUp()
        self.client.force_login(self.agent_user)

    def test_editing_your_own_listing_sends_it_to_another_agent(self):
        mine = make_listing(self.agent)
        self.client.post(reverse('update_property', args=[mine.pk]), self.FIELDS)
        mine.refresh_from_db()
        self.assertEqual(int(mine.Price), 31000)
        self.assertEqual(mine.status, AllProperty.Status.PENDING)

    def test_editing_someone_elses_is_logged_and_stays_live(self):
        self.client.post(reverse('update_property', args=[self.listing.pk]), self.FIELDS)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, AllProperty.Status.APPROVED)
        self.assertTrue(AgentAction.objects.filter(
            agent=self.agent, property=self.listing, action='edited').exists())

    def test_deleting_someone_elses_is_logged_and_they_are_told(self):
        self.client.post(reverse('delete_property', args=[self.listing.pk]))
        row = AgentAction.objects.get(action='deleted')
        self.assertEqual((row.agent, row.subject), (self.agent, self.owner))
        self.assertIn('ordinary three bedroom', row.reason)
        self.assertTrue(Notification.objects.filter(profile=self.owner).exists())

    def test_hiding_someone_elses_is_logged(self):
        self.client.post(reverse('change_status', args=[self.listing.pk]), {'action': 'archive'})
        self.assertTrue(AgentAction.objects.filter(property=self.listing, action='edited').exists())

    def review(self, listing):
        return PropertyReview.objects.create(
            property=listing, author=self.other, rating=1, comment='Not as described at all.')

    def test_an_agent_cannot_remove_a_review_of_their_own_place(self):
        row = self.review(make_listing(self.agent))
        self.client.post(reverse('delete_review', args=[row.pk]))
        self.assertTrue(PropertyReview.objects.filter(pk=row.pk).exists())

    def test_removing_any_other_review_is_logged(self):
        row = self.review(self.listing)
        self.client.post(reverse('delete_review', args=[row.pk]))
        self.assertFalse(PropertyReview.objects.filter(pk=row.pk).exists())
        self.assertTrue(AgentAction.objects.filter(action='rev_removed', subject=self.other).exists())


class HiddenListingTests(Base):
    """R10: knowing the number of a hidden listing is not a way to see it."""

    def setUp(self):
        super().setUp()
        self.hidden = make_listing(self.owner, Property_Name='Secret pending penthouse',
                                   status=AllProperty.Status.PENDING)
        self.client.force_login(self.other_user)

    def test_it_cannot_be_saved(self):
        r = self.client.post(reverse('toggle_favourite', args=[self.hidden.pk]))
        self.assertEqual(r.status_code, 404)
        self.assertNotContains(self.client.get(reverse('favourites')), 'Secret pending')

    def test_one_saved_earlier_is_not_shown_once_hidden(self):
        self.client.post(reverse('toggle_favourite', args=[self.listing.pk]))
        AllProperty.objects.filter(pk=self.listing.pk).update(
            status='pending', Property_Name='Secret new title')
        self.assertNotContains(self.client.get(reverse('favourites')), 'Secret new title')
        self.client.post(reverse('toggle_favourite', args=[self.listing.pk]))
        self.assertEqual(self.other.favourites.count(), 0)

    def test_it_cannot_be_asked_about_or_reported(self):
        self.client.post(reverse('start_conversation', args=[self.hidden.pk]), {'body': 'Hello there'})
        self.client.post(reverse('report_property', args=[self.hidden.pk]), {'reason': 'fake'})
        self.assertEqual(Conversation.objects.count(), 0)
        self.assertEqual(PropertyReport.objects.count(), 0)


class PhonePrivacyTests(Base):
    """R2: signing in to a public demo account must not reveal a real person's phone."""

    def setUp(self):
        super().setUp()
        self.demo_user, self.demo = make_user('shahana@rentorium.test', 'Shahana', UserProfile.Role.OWNER)
        UserProfile.objects.filter(pk=self.owner.pk).update(contact_no='01755555555')
        UserProfile.objects.filter(pk=self.other.pk).update(contact_no='01766666666')

    def test_on_a_listing(self):
        url = self.listing.get_absolute_url()
        self.client.force_login(self.demo_user)
        self.assertNotContains(self.client.get(url), '01755555555')
        self.client.force_login(self.other_user)
        self.assertContains(self.client.get(url), '01755555555')

    def test_on_an_accepted_visit(self):
        for owner in (self.demo, self.owner):
            Booking.objects.create(
                property=make_listing(owner), renter=self.other, owner=owner, status='accepted',
                visit_date=timezone.localdate() + timedelta(days=2), visit_time='11:00')
        self.client.force_login(self.demo_user)
        self.assertNotContains(self.client.get(reverse('bookings')), '01766666666')
        self.client.force_login(self.owner_user)
        self.assertContains(self.client.get(reverse('bookings')), '01766666666')


class PaperTests(Base):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = AllProperty._meta.get_field('Property_Documents').storage
        old, store._location = store._location, folder.name
        store.__dict__.pop('base_location', None)
        store.__dict__.pop('location', None)

        def back():
            store._location = old
            store.__dict__.pop('base_location', None)
            store.__dict__.pop('location', None)
        self.addCleanup(back)
        self.listing.Property_Documents.save('deed.pdf', ContentFile(b'%PDF-1.4 old'))

    def test_the_old_paper_is_removed_when_replaced(self):
        store, old = self.listing.Property_Documents.storage, self.listing.Property_Documents.name
        with self.captureOnCommitCallbacks(execute=True):
            self.listing.Property_Documents = ContentFile(b'%PDF-1.4 new', name='new.pdf')
            self.listing.save()
        self.assertFalse(store.exists(old))
        self.assertTrue(store.exists(self.listing.Property_Documents.name))

    def test_the_preview_may_be_framed_by_this_site_only(self):
        self.client.force_login(self.owner_user)
        r = self.client.get(reverse('property_document_file', args=[self.listing.pk]))
        r.close()
        self.assertIn("frame-ancestors 'self'", r['Content-Security-Policy'])
