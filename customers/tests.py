from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Customer, Payment, ServicePlan


class PaymentStatusViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='testpass123'
        )
        self.client.force_login(self.user)
        self.plan = ServicePlan.objects.create(name='Basic', speed='10 Mbps', price=Decimal('1000.00'))

    def make_customer(self, username, first_name, install_date):
        return Customer.objects.create(
            username=username,
            first_name=first_name,
            last_name='Test',
            phone='03001234567',
            service_plan=self.plan,
            service_installation_date=install_date,
            join_date=install_date,
        )

    def make_payment(self, customer, month_for, method='cash'):
        return Payment.objects.create(
            customer=customer,
            amount=self.plan.price,
            payment_date=month_for,
            month_for=month_for,
            method=method,
            received_by=self.user,
            invoice_number=f'INV-{customer.pk}-{month_for.strftime("%Y%m")}-{method}',
        )

    def test_unpaid_is_only_for_selected_month(self):
        # Alice missed March but paid April: she should NOT be unpaid in April.
        alice = self.make_customer('alice', 'Alice', date(2026, 1, 15))
        self.make_payment(alice, date(2026, 1, 1))
        self.make_payment(alice, date(2026, 2, 1))
        self.make_payment(alice, date(2026, 4, 1))

        # Bob missed March and April: in April he should appear once, for April only.
        bob = self.make_customer('bob', 'Bob', date(2026, 1, 10))
        self.make_payment(bob, date(2026, 1, 1))
        self.make_payment(bob, date(2026, 2, 1))

        # Carol was installed after April: she should not appear for April.
        self.make_customer('carol', 'Carol', date(2026, 5, 1))

        # Dave was installed during April and has no payment for April.
        dave = self.make_customer('dave', 'Dave', date(2026, 4, 20))

        response = self.client.get(reverse('payment_status'), {'month': '2026-04'})
        self.assertEqual(response.status_code, 200)

        unpaid = response.context['unpaid_data']
        unpaid_ids = {entry['customer'].pk for entry in unpaid}
        self.assertEqual(unpaid_ids, {bob.pk, dave.pk})
        self.assertTrue(all(entry['month_for'] == date(2026, 4, 1) for entry in unpaid))

        paid_ids = {payment.customer_id for payment in response.context['payments_done']}
        self.assertEqual(paid_ids, {alice.pk})

    def test_status_method_and_search_filters(self):
        alice = self.make_customer('alice', 'Alice', date(2026, 4, 1))
        bob = self.make_customer('bob', 'Bob', date(2026, 4, 1))
        self.make_payment(alice, date(2026, 4, 1), method='cash')

        paid_only = self.client.get(reverse('payment_status'), {'month': '2026-04', 'status': 'paid'})
        self.assertEqual(paid_only.context['unpaid_data'], [])
        self.assertEqual(paid_only.context['payments_done'].count(), 1)

        unpaid_only = self.client.get(reverse('payment_status'), {'month': '2026-04', 'status': 'unpaid'})
        self.assertEqual(unpaid_only.context['payments_done'].count(), 0)
        self.assertEqual({e['customer'].pk for e in unpaid_only.context['unpaid_data']}, {bob.pk})

        search = self.client.get(reverse('payment_status'), {'month': '2026-04', 'q': 'bob'})
        self.assertEqual(search.context['payments_done'].count(), 0)
        self.assertEqual({e['customer'].pk for e in search.context['unpaid_data']}, {bob.pk})

        bank_required = self.client.get(reverse('payment_status'), {'month': '2026-04', 'method': 'bank'})
        self.assertEqual(bank_required.context['payments_done'].count(), 0)

        cash_only = self.client.get(reverse('payment_status'), {'month': '2026-04', 'method': 'cash'})
        self.assertEqual({p.customer_id for p in cash_only.context['payments_done']}, {alice.pk})

    def test_invalid_filters_fall_back_safely(self):
        response = self.client.get(reverse('payment_status'), {
            'month': 'not-a-month',
            'status': 'bogus',
            'method': 'bogus',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['status_filter'], 'all')
        self.assertEqual(response.context['method_filter'], '')
