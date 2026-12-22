"""The account rules from the December 2026 security review. IDs match docs/engineering/AUDIT.md."""
import re
import tempfile
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse

from authentication.models import EmailCode, LoginAttempt, UserProfile

PASSWORD = 'Rentorium@2026'


def person(email, name='Some Person', role=UserProfile.Role.RENTER):
    user = User.objects.create_user(username=email, email=email, password=PASSWORD)
    me = user.UserProfile
    me.name, me.email, me.role = name, email, role
    me.save()
    return user


class DemoAccountTests(TestCase):
    """R3 and R9: anyone can sign in to these, so nobody may change them for the rest."""

    def setUp(self):
        self.user = person('rakib@rentorium.test', 'Rakibul Alam')
        self.client.force_login(self.user)

    def test_the_password_cannot_be_changed(self):
        self.client.post(reverse('change_password'), {
            'current_password': PASSWORD, 'new_password': 'Brandnew@2026',
            'confirm_password': 'Brandnew@2026'})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_the_profile_cannot_be_changed(self):
        self.client.post(reverse('edit_profile'), {
            'name': 'Taken Over', 'email': 'thief@test.com', 'current_password': PASSWORD,
            'role': 'renter', 'address': '', 'bio': ''})
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'rakib@rentorium.test')
        self.assertEqual(self.user.UserProfile.name, 'Rakibul Alam')

    def test_the_account_cannot_be_deleted(self):
        self.client.post(reverse('delete_account'), {'password': PASSWORD})
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_a_demo_renter_stays_a_renter(self):
        self.client.post(reverse('become_owner'))
        self.user.UserProfile.refresh_from_db()
        self.assertEqual(self.user.UserProfile.role, 'renter')

    def test_the_profile_does_not_offer_what_is_switched_off(self):
        page = self.client.get(reverse('profile'))
        self.assertNotContains(page, reverse('delete_account'))
        self.assertNotContains(page, reverse('edit_profile'))

    def test_other_visitors_addresses_are_not_shown(self):
        LoginAttempt.objects.create(username=self.user.username, ip='203.0.113.9', successful=True)
        self.assertNotContains(self.client.get(reverse('profile')), '203.0.113.9')

    def test_a_normal_person_still_sees_their_own_addresses(self):
        other = person('me@test.com')
        LoginAttempt.objects.create(username=other.username, ip='203.0.113.9', successful=True)
        self.client.force_login(other)
        self.assertContains(self.client.get(reverse('profile')), '203.0.113.9')

    def test_wrong_guesses_cannot_lock_everyone_out(self):
        self.client.logout()
        for _ in range(7):
            self.client.post(reverse('signin'), {'username': self.user.username, 'password': 'wrong'})
        self.client.post(reverse('signin'), {'username': self.user.username, 'password': PASSWORD})
        self.assertIn('_auth_user_id', self.client.session)

    def test_nobody_can_sign_up_as_a_demo_person(self):
        self.client.logout()
        self.client.post(reverse('signup'), {
            'name': 'Not Demo', 'email': 'someone@rentorium.test', 'password': PASSWORD,
            'confirm_password': PASSWORD, 'role': 'renter', 'agree': 'on'})
        self.assertFalse(User.objects.filter(username='someone@rentorium.test').exists())


class EmailChangeTests(TestCase):
    """R4: whoever holds the email can reset the password, so moving it needs the password."""

    def setUp(self):
        self.user = person('me@test.com', 'Me Myself')
        self.client.force_login(self.user)

    def edit(self, **over):
        data = {'name': 'Me Myself', 'email': 'me@test.com', 'role': 'renter', 'address': '', 'bio': ''}
        data.update(over)
        self.client.post(reverse('edit_profile'), data)
        self.user.refresh_from_db()
        return self.user

    def test_a_new_email_needs_the_password(self):
        self.assertEqual(self.edit(email='thief@test.com').email, 'me@test.com')
        self.assertEqual(self.edit(email='thief@test.com', current_password='wrong').email, 'me@test.com')

    def test_the_right_password_moves_it_and_tells_the_old_address(self):
        user = self.edit(email='new@test.com', current_password=PASSWORD)
        self.assertEqual((user.email, user.username), ('new@test.com', 'new@test.com'))
        self.assertIn(['me@test.com'], [m.to for m in mail.outbox])

    def test_other_details_need_no_password(self):
        self.edit(name='New Name')
        self.user.UserProfile.refresh_from_db()
        self.assertEqual(self.user.UserProfile.name, 'New Name')

    def test_it_cannot_move_to_a_demo_address(self):
        self.assertEqual(
            self.edit(email='x@rentorium.test', current_password=PASSWORD).email, 'me@test.com')


class PasswordGuessTests(TestCase):
    """R5: an open session is not a place to guess the password from."""

    def setUp(self):
        self.user = person('me@test.com')
        self.client.force_login(self.user)

    def use_up(self):
        for _ in range(6):
            self.client.post(reverse('delete_account'), {'password': 'wrong'})

    def test_deleting_stops_taking_guesses(self):
        self.use_up()
        self.client.post(reverse('delete_account'), {'password': PASSWORD})
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_the_limit_is_shared_with_change_password(self):
        self.use_up()
        self.client.post(reverse('change_password'), {
            'current_password': PASSWORD, 'new_password': 'Brandnew@2026',
            'confirm_password': 'Brandnew@2026'})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_and_with_turning_two_step_off(self):
        UserProfile.objects.filter(user=self.user).update(two_step=True)
        self.use_up()
        self.client.post(reverse('two_step_off'), {'password': PASSWORD})
        self.assertTrue(UserProfile.objects.get(user=self.user).two_step)

    def test_and_with_moving_the_email(self):
        self.use_up()
        self.client.post(reverse('edit_profile'), {
            'name': 'Some Person', 'email': 'new@test.com', 'role': 'renter',
            'address': '', 'bio': '', 'current_password': PASSWORD})
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'me@test.com')

    def test_right_answers_do_not_count(self):
        for _ in range(8):
            self.client.post(reverse('two_step_off'), {'password': PASSWORD})
        self.client.post(reverse('delete_account'), {'password': PASSWORD})
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())

    def test_a_stranger_cannot_use_up_the_tries_from_the_sign_in_page(self):
        self.client.logout()
        for name in (f'CONFIRM:{self.user.pk}', f'confirm:{self.user.pk}'):
            for _ in range(6):
                self.client.post(reverse('signin'), {'username': name, 'password': 'x'})
        self.client.force_login(self.user)
        self.client.post(reverse('delete_account'), {'password': PASSWORD})
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())


class AdminDoorTests(TestCase):
    """R5: Django's own admin sign in had neither the lock nor the two-step code."""

    def setUp(self):
        self.boss = User.objects.create_superuser('Boss', 'boss@test.com', PASSWORD)

    def test_the_admin_uses_the_site_sign_in(self):
        r = self.client.get('/admin/login/?next=/admin/')
        self.assertRedirects(r, reverse('signin') + '?next=/admin/')
        self.client.post('/admin/login/', {'username': 'Boss', 'password': PASSWORD})
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_a_superuser_with_a_capital_letter_can_still_get_in(self):
        r = self.client.post(reverse('signin'), {'username': 'Boss', 'password': PASSWORD, 'next': '/admin/'})
        self.assertRedirects(r, '/admin/')

    def test_an_ordinary_person_is_not_sent_round_in_circles(self):
        self.client.force_login(person('me@test.com'))
        self.assertEqual(self.client.get('/admin/', follow=True).status_code, 404)

    def test_the_admin_door_cannot_send_you_to_another_site(self):
        r = self.client.get('/admin/login/?next=https://example.com/')
        self.assertRedirects(r, reverse('signin') + '?next=/admin/')


class CountBeforeCheckTests(TestCase):
    """R12: a try is on record before the password is looked at, so parallel tries add up."""

    def setUp(self):
        self.user = person('me@test.com')

    def failures(self):
        return LoginAttempt.objects.filter(username='me@test.com', successful=False).count()

    def test_sign_in(self):
        seen = []
        with mock.patch('authentication.forms.SignInForm.is_valid',
                        side_effect=lambda: seen.append(self.failures()) or False):
            self.client.post(reverse('signin'), {'username': 'me@test.com', 'password': 'x'})
        self.assertEqual(seen, [1])

    def test_a_locked_page_does_not_say_whether_the_password_was_right(self):
        for _ in range(6):
            self.client.post(reverse('signin'), {'username': 'me@test.com', 'password': 'x'})
        with mock.patch('django.contrib.auth.forms.authenticate') as look:
            r = self.client.post(reverse('signin'), {'username': 'me@test.com', 'password': 'x'})
        self.assertContains(r, 'Too many failed attempts')
        self.assertNotContains(r, 'Wrong email')
        look.assert_not_called()

    def test_a_good_sign_in_leaves_no_failure_behind(self):
        self.client.post(reverse('signin'), {'username': 'me@test.com', 'password': PASSWORD})
        self.assertEqual(self.failures(), 0)
        self.assertEqual(LoginAttempt.objects.filter(successful=True).count(), 1)

    def test_an_emailed_code(self):
        EmailCode.issue(self.user, EmailCode.Purpose.SIGN_IN)
        seen = []

        def look(*_):
            seen.append(EmailCode.objects.get(user=self.user).tries)
            return False

        with mock.patch('authentication.models.check_password', side_effect=look):
            EmailCode.redeem(self.user, EmailCode.Purpose.SIGN_IN, '000000')
        self.assertEqual(seen, [1])


class SuspendedNoticeTests(TestCase):
    """R13: the reason for a suspension is for its owner, not for whoever types the email."""

    def test_the_reason_needs_the_right_password(self):
        user = person('held@test.com')
        user.UserProfile.suspend(reason='Three fake flats')
        r = self.client.post(reverse('signin'), {'username': 'held@test.com', 'password': 'wrong'})
        self.assertNotContains(r, 'Three fake flats')
        self.assertNotContains(r, 'suspended')
        r = self.client.post(reverse('signin'), {'username': 'held@test.com', 'password': PASSWORD})
        self.assertContains(r, 'Three fake flats')


class MailLimitTests(TestCase):
    """R11: the site must not be a way to fill someone's inbox."""

    def test_password_reset_mail_is_limited(self):
        person('me@test.com')
        for _ in range(6):
            r = self.client.post(reverse('password_reset'), {'email': 'me@test.com'})
            self.assertRedirects(r, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 3)

    def test_two_step_codes_wait_a_minute(self):
        self.client.force_login(person('me@test.com'))
        for _ in range(3):
            self.client.post(reverse('two_step_on'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(re.search(r'\d{6}', mail.outbox[0].subject))


class SmallAccountTests(TestCase):
    def test_a_common_password_is_refused_at_sign_up(self):
        self.client.post(reverse('signup'), {
            'name': 'Some Person', 'email': 'me@test.com', 'password': 'P@ssw0rd',
            'confirm_password': 'P@ssw0rd', 'role': 'renter', 'agree': 'on'})
        self.assertEqual(User.objects.count(), 0)

    def test_an_old_profile_picture_is_removed_when_replaced(self):
        with tempfile.TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            me = person('me@test.com').UserProfile
            me.profile_picture.save('one.png', ContentFile(b'one'))
            store, old = me.profile_picture.storage, me.profile_picture.name
            with self.captureOnCommitCallbacks(execute=True):
                me.profile_picture = ContentFile(b'two', name='two.png')
                me.save()
            self.assertFalse(store.exists(old))
            self.assertTrue(store.exists(me.profile_picture.name))
