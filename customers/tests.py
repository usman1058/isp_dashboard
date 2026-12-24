from datetime import date
from decimal import Decimal
import io
import json
import zipfile

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import BackupSchedule, Customer, Payment, ServicePlan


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


class BackupExportAndScheduleTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='testpass123'
        )
        self.client.force_login(self.user)
        self.plan = ServicePlan.objects.create(
            name='Basic', speed='10 Mbps', price=Decimal('1000.00')
        )
        self.customer = Customer.objects.create(
            username='alice',
            first_name='Alice',
            last_name='Test',
            phone='03001234567',
            service_plan=self.plan,
            service_installation_date=date(2026, 4, 1),
            join_date=date(2026, 4, 1),
        )
        self.payment = Payment.objects.create(
            customer=self.customer,
            amount=Decimal('1000.00'),
            payment_date=date(2026, 4, 5),
            month_for=date(2026, 4, 1),
            method='cash',
            received_by=self.user,
            invoice_number='INV-TEST-001',
        )

    def test_backup_page_shows_new_backup_options_and_scheduler(self):
        response = self.client.get(reverse('create_backup'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'JSON Backup')
        self.assertContains(response, 'CSV Backup (ZIP)')
        self.assertContains(response, 'Full SQLite Database Copy')
        self.assertContains(response, 'Backup Reminder Scheduler')

    def test_json_backup_is_database_ready(self):
        response = self.client.get(reverse('create_backup'), {'format': 'json'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertTrue(response['Content-Disposition'].endswith('.json"'))

        payload = json.loads(response.content.decode('utf-8'))
        self.assertEqual(payload['format'], 'ssisp-backup')
        self.assertIn('customers_customer', payload['tables'])
        self.assertIn('customers_payment', payload['tables'])
        self.assertIn('auth_user', payload['tables'])

        customer_rows = payload['tables']['customers_customer']['rows']
        self.assertEqual(len(customer_rows), 1)
        row = customer_rows[0]
        self.assertEqual(row['id'], self.customer.id)
        self.assertEqual(row['first_name'], 'Alice')
        self.assertEqual(row['service_plan_id'], self.plan.id)

        payment_rows = payload['tables']['customers_payment']['rows']
        self.assertEqual(payment_rows[0]['invoice_number'], 'INV-TEST-001')
        self.assertEqual(payment_rows[0]['received_by_id'], self.user.id)

    def test_csv_backup_contains_one_csv_per_table(self):
        response = self.client.get(reverse('create_backup'), {'format': 'csv'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertTrue(response['Content-Disposition'].endswith('.zip"'))

        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            names = archive.namelist()
            customer_csv = next(n for n in names if n.endswith('customers_customer.csv'))
            payment_csv = next(n for n in names if n.endswith('customers_payment.csv'))
            customer_text = archive.read(customer_csv).decode('utf-8-sig')
            payment_text = archive.read(payment_csv).decode('utf-8-sig')

        self.assertIn('first_name', customer_text)
        self.assertIn('Alice', customer_text)
        self.assertIn('service_plan_id', customer_text)
        self.assertIn('INV-TEST-001', payment_text)

    def test_schedule_save_status_and_ack(self):
        response = self.client.post(reverse('backup_schedule'), {
            'reminder_time': '23:45',
            'enabled': 'on',
        })
        self.assertEqual(response.status_code, 302)

        schedule = BackupSchedule.get_solo()
        self.assertTrue(schedule.enabled)
        self.assertEqual(schedule.reminder_time.strftime('%H:%M'), '23:45')

        status = self.client.get(reverse('backup_reminder_status'))
        self.assertEqual(status.status_code, 200)
        data = json.loads(status.content)
        self.assertTrue(data['enabled'])
        self.assertEqual(data['time'], '23:45')
        self.assertIsNone(data['last_prompted_on'])

        ack = self.client.post(reverse('backup_reminder_ack'), {'date': '2026-08-15'})
        self.assertEqual(ack.status_code, 200)
        self.assertEqual(json.loads(ack.content)['last_prompted_on'], '2026-08-15')
        self.assertEqual(
            BackupSchedule.get_solo().last_prompted_on, date(2026, 8, 15)
        )

        invalid_ack = self.client.post(reverse('backup_reminder_ack'), {'date': 'bad'})
        self.assertEqual(invalid_ack.status_code, 400)

        disabled = self.client.post(reverse('backup_schedule'), {
            'reminder_time': '00:00',
        })
        self.assertEqual(disabled.status_code, 302)
        schedule = BackupSchedule.get_solo()
        self.assertFalse(schedule.enabled)

    def test_non_superuser_cannot_change_schedule_or_check_status(self):
        normal_user = get_user_model().objects.create_user(
            username='normal', password='testpass123'
        )
        self.client.force_login(normal_user)
        status = self.client.get(reverse('backup_reminder_status'))
        self.assertEqual(status.status_code, 403)
        ack = self.client.post(reverse('backup_reminder_ack'), {'date': '2026-08-15'})
        self.assertEqual(ack.status_code, 403)
        save = self.client.post(reverse('backup_schedule'), {
            'reminder_time': '01:00', 'enabled': 'on'
        })
        self.assertEqual(save.status_code, 302)
