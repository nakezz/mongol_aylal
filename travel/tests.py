from unittest.mock import patch, MagicMock
import requests
from datetime import date, timedelta
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import Booking, Review, ChatMessage, Tour


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_data', verbosity=0)
        cls.user = User.objects.create_user('tester', password='pw12345!x')
        cls.other = User.objects.create_user('other', password='pw12345!x')
        cls.tour = Tour.objects.get(slug='tavan-bogd')


class PageTests(Base):
    def test_public_pages(self):
        for name, args in [('home', ()), ('tours', ()), ('region', ('altai',)), ('tour', ('altai', 'tavan-bogd')), ('services', ()),
                           ('about', ()), ('login', ()), ('register', ()), ('search', ())]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)

    def test_seed_counts(self):
        self.assertGreaterEqual(Tour.objects.count() + Review.objects.count(), 15)

    def test_search_filter(self):
        r = self.client.get(reverse('search'), {'q': 'Таван'})
        self.assertContains(r, 'Таван Богд'); self.assertNotContains(r, 'Цамбагарав')
        r = self.client.get(reverse('search'), {'region': 'gobi'})
        self.assertContains(r, 'Хонгорын элс')

    @override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver'])
    def test_custom_404(self):
        r = self.client.get('/tours/xxx/')
        self.assertEqual(r.status_code, 404); self.assertTemplateUsed(r, '404.html')


class BookingCrudTests(Base):
    def data(self, **kw):
        d = dict(tour=self.tour.pk, name='Тест', email='a@b.mn', phone='99', date=(date.today() + timedelta(days=10)).isoformat(), people=2)
        d.update(kw); return d

    def test_login_required(self):
        self.assertEqual(self.client.get(reverse('booking')).status_code, 302)
        self.assertEqual(self.client.get(reverse('my_bookings')).status_code, 302)

    def test_create_update_delete(self):
        self.client.login(username='tester', password='pw12345!x')
        self.assertEqual(self.client.post(reverse('booking'), self.data()).status_code, 302)
        b = Booking.objects.get(user=self.user)
        self.assertContains(self.client.get(reverse('my_bookings')), 'Таван Богд')
        self.client.post(reverse('booking_edit', args=[b.pk]), self.data(people=5))
        b.refresh_from_db(); self.assertEqual(b.people, 5)
        self.client.post(reverse('booking_delete', args=[b.pk]))
        self.assertFalse(Booking.objects.filter(pk=b.pk).exists())

    def test_validation_and_ownership(self):
        self.client.login(username='tester', password='pw12345!x')
        past = (date.today() - timedelta(days=1)).isoformat()
        self.assertEqual(Booking.objects.count(), 0)
        r = self.client.post(reverse('booking'), self.data(date=past)); self.assertEqual(r.status_code, 200)
        self.assertEqual(Booking.objects.count(), 0)
        b = Booking.objects.create(user=self.other, tour=self.tour, name='x', email='a@b.mn', phone='1', date=date.today(), people=1)
        self.assertEqual(self.client.get(reverse('booking_edit', args=[b.pk])).status_code, 404)


class ReviewTests(Base):
    def test_review_validation(self):
        self.client.login(username='tester', password='pw12345!x')
        n = Review.objects.count()
        self.client.post(reverse('review_add', args=[self.tour.pk]), {'rating': 5, 'text': 'богино'})
        self.assertEqual(Review.objects.count(), n)
        self.client.post(reverse('review_add', args=[self.tour.pk]), {'rating': 5, 'text': 'Маш сайхан аялал байлаа, баярлалаа!'})
        self.assertEqual(Review.objects.count(), n + 1)


class ChatTests(Base):
    def post(self, msg):
        return self.client.post(reverse('chat'), data={'message': msg}, content_type='application/json')

    @override_settings(GEMINI_API_KEY='')
    def test_no_key(self):
        r = self.post('сайн уу'); self.assertEqual(r.status_code, 503); self.assertIn('error', r.json())

    def test_empty_and_long(self):
        self.assertEqual(self.post('').status_code, 400); self.assertEqual(self.post('a' * 501).status_code, 400)

    @override_settings(GEMINI_API_KEY='test-key')
    @patch('travel.ai.requests.post')
    def test_success_saves_history(self, post):
        post.return_value = MagicMock(status_code=200, json=lambda: {'candidates': [{'content': {'parts': [{'text': 'Таван Богд 8 өдөр.'}]}}]})
        r = self.post('Алтайн аялал?'); self.assertEqual(r.json()['reply'], 'Таван Богд 8 өдөр.')
        self.assertEqual(ChatMessage.objects.count(), 2)
        body = post.call_args.kwargs['json']
        self.assertIn('Таван Богд', body['system_instruction']['parts'][0]['text'])
        self.assertEqual(body['contents'][-1]['role'], 'user')
        self.assertEqual(len(self.client.get(reverse('chat')).json()['messages']), 2)

    @override_settings(GEMINI_API_KEY='test-key')
    @patch('travel.ai.requests.post', side_effect=requests.Timeout)
    def test_timeout(self, post):
        r = self.post('сайн уу'); self.assertEqual(r.status_code, 503); self.assertEqual(ChatMessage.objects.count(), 0)

    @override_settings(GEMINI_API_KEY='bad')
    @patch('travel.ai.requests.post')
    def test_bad_key_and_quota(self, post):
        post.return_value = MagicMock(status_code=403, text='denied'); self.assertEqual(self.post('a').status_code, 503)
        post.return_value = MagicMock(status_code=429, text='quota'); self.assertIn('олон', self.post('a').json()['error'])
