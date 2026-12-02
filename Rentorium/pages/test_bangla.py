import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import translation

from pages.bangla import say, translate_html


class PageTests(TestCase):
    def test_english_is_the_default(self):
        page = self.client.get(reverse('home')).content.decode()
        self.assertIn('<html lang="en">', page)
        self.assertIn('Find a place to rent or buy', page)

    def test_the_switch_changes_the_page_and_is_remembered(self):
        r = self.client.post(reverse('set_language'), {'language': 'bn', 'next': reverse('home')})
        self.assertRedirects(r, reverse('home'))
        page = self.client.get(reverse('home')).content.decode()
        self.assertIn('<html lang="bn">', page)
        self.assertIn('ভাড়া বা কেনার জায়গা খুঁজুন', page)
        self.assertIn('js/bn.js', page)
        self.assertNotIn('Find a place to rent or buy', page)

    def test_the_switch_will_not_send_people_elsewhere(self):
        r = self.client.post(reverse('set_language'), {'language': 'bn', 'next': 'https://evil.example/'})
        self.assertFalse(r['Location'].startswith('https://evil'))

    def test_form_labels_and_errors_are_bangla(self):
        self.client.cookies['django_language'] = 'bn'
        page = self.client.post(reverse('signin'), {'username': 'a@b.cd', 'password': 'x'}).content.decode()
        self.assertIn('ইমেইল বা পাসওয়ার্ড ভুল', page)


class WordTests(SimpleTestCase):
    def setUp(self):
        translation.activate('bn')
        self.addCleanup(translation.activate, 'en')

    def test_stored_notifications(self):
        self.assertEqual(say('Rakib saved "Flat in Uttara".'), 'Rakib "Flat in Uttara" সেভ করেছেন।')

    def test_addresses(self):
        self.assertEqual(say('House 4, Road 2, Gulshan, Dhaka'), 'বাড়ি ৪, রোড ২, গুলশান, ঢাকা')

    def test_what_people_write_is_left_alone(self):
        for text in ('Yes, still available. Come at 5.', 'Bright 3 bedroom flat near Gulshan 2 circle', 'Office floor in Mohakhali, 2400 sq ft'):
            self.assertEqual(translate_html(f'<p>{text}</p>'), f'<p>{text}</p>')

    def test_digits(self):
        self.assertEqual(translate_html('<b>৳ 42,000</b>'), '<b>৳ ৪২,০০০</b>')
        self.assertEqual(translate_html('<i>a1@b2.cd</i>'), '<i>a1@b2.cd</i>')
        self.assertEqual(translate_html('<script>var a = 1;</script>'), '<script>var a = 1;</script>')

    def test_markup_in_a_name_stays_escaped(self):
        out = translate_html('<p>&lt;b&gt;x&lt;/b&gt; saved &quot;Flat&quot;.</p>')
        self.assertIn('সেভ করেছেন', out)
        self.assertNotIn('<b>', out)


class CatalogueTests(SimpleTestCase):
    def test_every_placeholder_exists_in_the_english(self):
        po = (Path(settings.BASE_DIR) / 'locale/bn/LC_MESSAGES/django.po').read_text(encoding='utf-8')
        for en, bn in re.findall(r'^msgid "(.+)"[^m]msgstr "(.+)"$', po, re.M):
            self.assertLessEqual(set(re.findall(r'%\((\w+)\)s', bn)), set(re.findall(r'%\((\w+)\)s', en)), en)

    def test_the_compiled_file_is_up_to_date(self):
        with translation.override('bn'):
            self.assertEqual(translation.gettext('Saved'), 'সেভ করা')
            self.assertEqual(translation.gettext('- The Rentorium team'), '- Rentorium টিম')
