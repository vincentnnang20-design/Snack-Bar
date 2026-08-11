from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core import mail

from .models import Produits, Stock, PasswordResetCode


class StockListViewTest(TestCase):
    def test_stock_page_lists_existing_stock(self):
        user = get_user_model().objects.create_user(
            username='gerant',
            password='secret123',
            role='Gerant',
        )

        produit = Produits.objects.create(
            nom='Coca-Cola',
            Cathegories='Non alcoolisée',
            Genres='Jus gazeux',
            Prix_vente=1000,
        )
        stock = Stock.objects.get(Produits_id=produit)
        stock.Quantité_actuel = 24
        stock.Seuil_alert = 5
        stock.save()

        self.client.force_login(user)
        response = self.client.get(reverse('stock_list_html'))

        self.assertEqual(response.status_code, 200)
        self.assertIn('stocks', response.context)
        self.assertIn(stock, response.context['stocks'])
        self.assertContains(response, 'Coca-Cola')
        self.assertContains(response, '24')
        self.assertContains(response, '5')


class TeamMemberCreationViewTest(TestCase):
    def test_admin_can_create_team_member_with_hashed_password(self):
        admin = get_user_model().objects.create_user(
            username='admin',
            password='secret123',
            role='Gerant',
        )

        self.client.force_login(admin)
        response = self.client.post(reverse('create_team_member'), {
            'username': 'caissier1',
            'email': 'caissier@example.com',
            'password': 'Azerty123!',
            'password_confirm': 'Azerty123!',
            'role': 'Caissiers',
            'phone': '0123456789',
        })

        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(username='caissier1')
        self.assertEqual(user.role, 'Caissiers')
        self.assertTrue(user.check_password('Azerty123!'))
        self.assertTrue(self.client.login(username='caissier1', password='Azerty123!'))


class PasswordRecoveryTest(TestCase):
    def test_forgot_password_sends_code_and_allows_reset(self):
        user = get_user_model().objects.create_user(
            username='employee',
            email='employee@example.com',
            password='oldpass123',
            role='Caissiers',
        )

        response = self.client.post(reverse('login'), {'forgot_password': '1', 'username': 'employee'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)

        reset_code = PasswordResetCode.objects.get(user=user)
        response = self.client.post(reverse('login'), {'verify_code': '1', 'username': 'employee', 'code': reset_code.code})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session.get('reset_username'), 'employee')

        response = self.client.post(reverse('login'), {
            'new_password': '1',
            'username': 'employee',
            'password': 'newpass123!',
            'password_confirm': 'newpass123!',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(get_user_model().objects.get(username='employee').check_password('newpass123!'))
