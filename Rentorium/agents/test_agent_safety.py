"""The agent rules from the December 2026 security review. IDs match docs/engineering/AUDIT.md."""
from django.contrib.auth.models import User
from django.core import mail
from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse

from agents.models import AgentAction
from authentication.models import Notification, UserProfile
from pages.models import Contact
from property.models import AllProperty, PropertyReport, PropertyReview
from property.tests import make_listing, make_user


class DemoAgentTests(TestCase):
    """R2: the agent key is on the sign in page, so it only opens the sample data."""

    def setUp(self):
        self.agent_user, self.agent = make_user('agent@rentorium.test', 'Masud', agent=True)
        _, self.sample = make_user('shahana@rentorium.test', 'Shahana', UserProfile.Role.OWNER)
        _, self.real = make_user('real@test.com', 'Reallife Owner', UserProfile.Role.OWNER)
        UserProfile.objects.filter(pk=self.real.pk).update(contact_no='01755555555')
        self.theirs = make_listing(self.real, Property_Name='Private real flat waiting',
                                   status=AllProperty.Status.PENDING)
        self.ours = make_listing(self.sample, Property_Name='Sample flat in the queue',
                                 status=AllProperty.Status.PENDING)
        self.client.force_login(self.agent_user)

    def test_the_queue_holds_only_sample_listings(self):
        r = self.client.get(reverse('agent_dashboard'))
        self.assertEqual([p.pk for p in r.context['pending_properties']], [self.ours.pk])

    def test_a_sample_listing_can_still_be_approved(self):
        self.client.post(reverse('approve_property', args=[self.ours.pk]))
        self.ours.refresh_from_db()
        self.assertEqual(self.ours.status, AllProperty.Status.APPROVED)

    def test_a_real_listing_cannot_be_decided(self):
        for name in ('approve_property', 'reject_property', 'toggle_feature'):
            r = self.client.post(reverse(name, args=[self.theirs.pk]), {'reason': 'x'})
            self.assertEqual(r.status_code, 404, name)
        self.client.post(reverse('bulk_decide'), {'picked': [self.theirs.pk], 'bulk_action': 'approve'})
        self.theirs.refresh_from_db()
        self.assertEqual(self.theirs.status, AllProperty.Status.PENDING)
        self.assertFalse(self.theirs.is_featured)

    def test_a_real_listing_cannot_be_opened_edited_or_deleted(self):
        self.assertEqual(self.client.get(self.theirs.get_absolute_url()).status_code, 404)
        for name in ('update_property', 'manage_images', 'property_analytics'):
            self.assertEqual(self.client.get(reverse(name, args=[self.theirs.pk])).status_code, 404, name)
        self.client.post(reverse('delete_property', args=[self.theirs.pk]))
        self.assertTrue(AllProperty.objects.filter(pk=self.theirs.pk).exists())

    def test_sample_listings_cannot_be_deleted_for_everyone(self):
        self.client.post(reverse('delete_property', args=[self.ours.pk]))
        self.assertTrue(AllProperty.objects.filter(pk=self.ours.pk).exists())

    def test_real_papers_stay_closed(self):
        self.theirs.Property_Documents.save('deed.pdf', ContentFile(b'%PDF-1.4'))
        self.addCleanup(self.theirs.Property_Documents.delete, save=False)
        for name in ('view_property_documents', 'property_document_file'):
            self.assertEqual(self.client.get(reverse(name, args=[self.theirs.pk])).status_code, 404, name)
        self.assertEqual(
            self.client.post(reverse('verify_documents', args=[self.theirs.pk])).status_code, 404)

    def test_the_users_page_lists_only_sample_people(self):
        r = self.client.get(reverse('agent_users'))
        self.assertContains(r, 'Shahana')
        self.assertNotContains(r, 'real@test.com')
        self.assertNotContains(r, '01755555555')

    def test_nothing_can_be_exported(self):
        for what in ('listings', 'users', 'enquiries', 'reports', 'log'):
            r = self.client.get(reverse('agent_export', args=[what]))
            self.assertEqual(r.status_code, 302, what)
        self.assertNotContains(self.client.get(reverse('agent_dashboard')), 'export/')

    def test_nobody_can_be_suspended_or_let_back_in(self):
        for who in (self.real, self.sample):
            self.client.post(reverse('suspend_user', args=[who.pk]), {'reason': 'Because'})
            who.refresh_from_db()
            self.assertFalse(who.is_suspended)
        self.real.suspend(reason='A real reason')
        self.client.post(reverse('lift_suspension', args=[self.real.pk]))
        self.real.refresh_from_db()
        self.assertTrue(self.real.is_suspended)

    def test_real_enquiries_are_neither_shown_nor_answered(self):
        real = Contact.objects.create(name='Ayesha', email='ayesha@test.com', subject='Private matter',
                                      message='Something private here.')
        Contact.objects.create(name='Imran', email='imran@example.com', subject='Sample matter',
                               message='Something for the demo.')
        r = self.client.get(reverse('agent_enquiries'))
        self.assertContains(r, 'Sample matter')
        self.assertNotContains(r, 'Private matter')
        r = self.client.post(reverse('agent_enquiries'), {'id': real.pk, 'reply': 'Spam'})
        self.assertEqual(r.status_code, 404)
        self.assertEqual(mail.outbox, [])

    def test_real_reports_and_log_rows_are_left_out(self):
        PropertyReport.objects.create(property=self.theirs, reporter=self.sample, reason='fake')
        PropertyReport.objects.create(property=self.ours, reporter=self.real, reason='fake')
        AgentAction.objects.create(agent=self.agent, subject=self.real, action='suspended', reason='Fraud case')
        reports = self.client.get(reverse('agent_reports'))
        self.assertNotContains(reports, 'Private real flat')
        self.assertContains(reports, 'Sample flat')
        self.assertNotContains(reports, 'Reallife Owner')
        self.assertNotContains(self.client.get(reverse('agent_log')), 'Fraud case')
        self.assertNotContains(self.client.get(reverse('agent_dashboard')), 'Fraud case')

    def test_a_real_persons_review_cannot_be_removed(self):
        live = make_listing(self.sample)
        row = PropertyReview.objects.create(property=live, author=self.real, rating=4,
                                            comment='A fair place to live.')
        self.client.post(reverse('delete_review', args=[row.pk]))
        self.assertTrue(PropertyReview.objects.filter(pk=row.pk).exists())

    def test_a_real_agent_still_sees_everything(self):
        user, _ = make_user('agent@test.com', 'Agent', agent=True)
        self.client.force_login(user)
        r = self.client.get(reverse('agent_dashboard'))
        self.assertEqual(len(r.context['pending_properties']), 2)
        self.assertContains(self.client.get(reverse('agent_users')), 'real@test.com')

    def test_the_demo_agent_is_not_told_about_real_listings(self):
        from property.views import _notify_agents
        make_user('agent@test.com', 'Agent', agent=True)
        _notify_agents(self.theirs, 'Waiting', 'Private real flat waiting', '/')
        self.assertEqual([n.profile.name for n in Notification.objects.all()], ['Agent'])


class OwnListingTests(TestCase):
    """R7: the agent who owns a listing does not decide about it."""

    def setUp(self):
        self.user, self.agent = make_user('agent@test.com', 'Agent', agent=True)
        _, self.other = make_user('other@test.com', 'Other')
        self.mine = make_listing(self.agent)
        self.client.force_login(self.user)

    def test_a_report_against_it_waits_for_another_agent(self):
        report = PropertyReport.objects.create(property=self.mine, reporter=self.other, reason='fake')
        self.client.post(reverse('resolve_report', args=[report.pk]), {'decision': 'dismiss'})
        report.refresh_from_db()
        self.assertEqual(report.status, PropertyReport.Status.OPEN)

    def test_it_cannot_be_put_on_the_front_page(self):
        self.client.post(reverse('toggle_feature', args=[self.mine.pk]))
        self.mine.refresh_from_db()
        self.assertFalse(self.mine.is_featured)


class SpreadsheetTests(TestCase):
    """R8: text that people typed must open as text, not run as a formula."""

    def test_a_formula_is_defused(self):
        user, _ = make_user('agent@test.com', 'Agent', agent=True)
        for i, start in enumerate('=+-@\t\r'):
            Contact.objects.create(name=f'{start}HYPERLINK("http://x")', email=f'a{i}@test.com',
                                   subject='Plain subject', message='Ordinary words')
        self.client.force_login(user)
        text = self.client.get(reverse('agent_export', args=['enquiries'])).content.decode('utf-8-sig')
        import csv
        import io
        rows = list(csv.reader(io.StringIO(text, newline='')))[1:]
        self.assertEqual(len(rows), 6)
        for row in rows:
            self.assertTrue(row[1].startswith("'"), row[1])
            self.assertEqual(row[3], 'Plain subject')
