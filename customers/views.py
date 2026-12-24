from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from .models import Customer, Payment, ServicePlan
from .forms import CustomerForm, PaymentForm, ServicePlanForm
from django.views.generic import FormView
from django.contrib.auth.decorators import permission_required
from django.urls import reverse_lazy
from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum
from django.contrib import messages
from .forms import BulkStatusUpdateForm
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from .models import *
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from .models import *
from .forms import *
from django.db.models import Sum  # Add this import
from django.views.generic import CreateView
from django.urls import reverse
from django_filters.views import FilterView
from .filters import *
import phonenumbers
from phonenumbers import PhoneNumberFormat
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.contrib.auth.mixins import UserPassesTestMixin

class PermissionRequiredMixin(UserPassesTestMixin):
    """Redirect users to appropriate page instead of 403"""
    permission_required = None
    redirect_url = reverse_lazy('dashboard')  # Default fallback
    
    def get_redirect_url(self):
        """Determine where to redirect based on user permissions"""
        user = self.request.user
        
        # Check for common permissions and return appropriate URLs
        if user.has_perm('customers.view_dashboard'):
            return reverse_lazy('dashboard')
        elif user.has_perm('customers.view_customer'):
            return reverse_lazy('customer_list')
        elif user.has_perm('customers.view_payment'):
            return reverse_lazy('payment_list')
        # Add more permission checks as needed
        
        return self.redirect_url
    
    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        if self.permission_required is None:
            return True
        return self.request.user.has_perm(self.permission_required)
    
    def handle_no_permission(self):
        messages.error(self.request, "You don't have permission to access this page.")
        return redirect(self.get_redirect_url())
    
    
from functools import wraps
from django.shortcuts import redirect
from django.urls import reverse_lazy

def permission_required_with_redirect(perm, login_url=None):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if request.user.has_perm(perm):
                return view_func(request, *args, **kwargs)
            
            messages.error(request, "You don't have permission to access this page.")
            
            # Determine redirect URL based on permissions
            if request.user.has_perm('customers.view_dashboard'):
                return redirect('dashboard')
            elif request.user.has_perm('customers.view_customer'):
                return redirect('customer_list')
            elif request.user.has_perm('customers.view_payment'):
                return redirect('payment_list')
            # Add more permission checks as needed
            
            return redirect(login_url or reverse_lazy('login'))
        return _wrapped_view
    return decorator

class ServicePlanListView(PermissionRequiredMixin, FilterView):
    permission_required = 'customers.view_serviceplan'
    model = ServicePlan
    template_name = 'customers/serviceplan_list.html'
    context_object_name = 'serviceplans'
    paginate_by = 20
    filterset_class = ServicePlanFilter

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.order_by('-name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = context['filter'].form
        return context
    
    
class ServicePlanDetailView(PermissionRequiredMixin, DetailView):
    permission_required = 'customers.view_serviceplan'
    model = ServicePlan
    template_name = 'customers/serviceplan_detail.html'
    context_object_name = 'serviceplan'

class ServicePlanCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'customers.add_serviceplan'
    model = ServicePlan
    form_class = ServicePlanForm
    template_name = 'customers/serviceplan_form.html'
    success_url = reverse_lazy('service_plan_list')

class ServicePlanUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = 'customers.change_serviceplan'
    model = ServicePlan
    form_class = ServicePlanForm
    template_name = 'customers/serviceplan_form.html'
    success_url = reverse_lazy('service_plan_list')

class ServicePlanDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'customers.delete_serviceplan'
    model = ServicePlan
    template_name = 'customers/serviceplan_confirm_delete.html'
    success_url = reverse_lazy('service_plan_list')


class PaymentListView(PermissionRequiredMixin, FilterView):
    permission_required = 'customers.view_payment'
    model = Payment
    template_name = 'customers/payment_list.html'
    context_object_name = 'payments'
    paginate_by = 20
    filterset_class = PaymentFilter

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.order_by('-payment_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = context['filter'].form
        return context
    
    
class PaymentDetailView(PermissionRequiredMixin, DetailView):
    permission_required = 'customers.view_payment'
    model = Payment
    template_name = 'customers/payment_detail.html'
    context_object_name = 'payment'

class PaymentCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'customers.add_payment'
    model = Payment
    form_class = PaymentForm
    template_name = 'customers/payment_form.html'
    success_url = reverse_lazy('payment_list')

    def form_valid(self, form):
        form.instance.received_by = self.request.user
        return super().form_valid(form)

from django.urls import reverse_lazy

class PaymentUpdateView(PermissionRequiredMixin,UpdateView):
    permission_required = 'customers.change_payment'
    model = Payment
    form_class = PaymentForm
    template_name = 'customers/payment_form.html'

    def get_success_url(self):
        return reverse_lazy('payment_status')
    
class PaymentDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'customers.delete_payment'
    model = Payment
    template_name = 'customers/payment_confirm_delete.html'
    success_url = reverse_lazy('payment_list')


class BulkStatusUpdateView(PermissionRequiredMixin, FormView):
    template_name = 'customers/bulk_status_update.html'
    form_class = BulkStatusUpdateForm
    success_url = reverse_lazy('customer_list')
    
    def form_valid(self, form):
        customers = form.cleaned_data['customers']
        new_status = form.cleaned_data['new_status']
        
        updated_count = customers.update(status=new_status)
        
        messages.success(
            self.request,
            f'Successfully updated status for {updated_count} customers to {new_status}.'
        )
        return super().form_valid(form)

import django_filters
from django.db.models import Q
from .models import Customer

class CustomerFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='filter_search', label='Search')

    class Meta:
        model = Customer
        fields = []  # We won't use the default fields

    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(first_name__icontains=value) |
            Q(last_name__icontains=value) |
            Q(username__icontains=value) |
            Q(phone__icontains=value)
        )


class CustomerListView(PermissionRequiredMixin, FilterView):
    permission_required = 'customers.view_customer'
    model = Customer
    template_name = 'customers/customer_list.html'
    context_object_name = 'customers'
    paginate_by = 20
    filterset_class = CustomerFilter  # Add this line

    def get_queryset(self):
        # Sort by latest created (assuming higher ID means newer)
        queryset = super().get_queryset()
        return queryset.order_by('-id')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = context['filter'].form  # Pass the filter form to template
        return context
    
    

from dateutil.relativedelta import relativedelta
from django.views.generic.detail import DetailView
    
from datetime import date, timedelta
from django.urls import reverse
from django.utils.timezone import now
from django.views.generic.detail import DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from dateutil.relativedelta import relativedelta
from .models import Customer, Payment

class CustomerDetailView(PermissionRequiredMixin, DetailView):
    permission_required = 'customers.view_customer'
    model = Customer
    template_name = 'customers/customer_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer = self.object
        today = date.today()

        if customer.service_plan and customer.service_installation_date:
            start_date = customer.service_installation_date.replace(day=1)
            months_passed = (today.year - start_date.year) * 12 + (today.month - start_date.month) + 1

            # Payments mapped by month
            payments_by_month = {
                p.month_for.replace(day=1): p for p in customer.payments.all()
            }

            history = []
            paid_payments = []
            unpaid_payments = []
            upcoming_payments = []
            total_paid = 0

            for i in range(months_passed):
                month = (start_date + relativedelta(months=i)).replace(day=1)
                payment = payments_by_month.get(month)

                if payment:
                    status = 'Paid'
                    payment_date = payment.payment_date
                    action_url = reverse('payment_update', kwargs={'pk': payment.pk})
                    paid_payments.append(payment)
                    total_paid += payment.amount
                else:
                    status = 'Unpaid'
                    payment_date = None
                    action_url = reverse('payment_add_prefilled', kwargs={
                        'customer_id': customer.pk,
                        'year': month.year,
                        'month': month.month
                    })
                    # Check if upcoming (within next 7 days)
                    days_until_due = (month - today).days
                    if 0 <= days_until_due <= 7:
                        upcoming_payments.append({
                            'month': month,
                            'days_left': days_until_due
                        })

                    unpaid_payments.append(month)

# Calculate due date using install day
                due_day = customer.service_installation_date.day
                last_day_of_month = calendar.monthrange(month.year, month.month)[1]
                safe_day = min(due_day, last_day_of_month)

                due_date = month.replace(day=safe_day)

                history.append({
                    'month': month,
                    'due_date': due_date,
                    'status': status,
                    'amount': customer.service_plan.price,
                    'payment_date': payment_date,
                    'action_url': action_url,
                    'slip_url': reverse('payment_challan', kwargs={'pk': payment.pk}) if payment else None,
                })


            context.update({
                'payment_history': history,
                'paid_payments': paid_payments,
                'unpaid_payments': unpaid_payments,
                'upcoming_payments': upcoming_payments,
                'total_paid': total_paid,
            })

        return context

class CustomerCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'customers.add_customer'
    model = Customer
    form_class = CustomerForm
    template_name = 'customers/customer_form.html'
    success_url = reverse_lazy('customer_list')

class CustomerUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = 'customers.change_customer'
    model = Customer
    form_class = CustomerForm
    template_name = 'customers/customer_form.html'
    success_url = reverse_lazy('customer_list')

class CustomerDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'customers.delete_customer'
    model = Customer
    template_name = 'customers/customer_confirm_delete.html'
    success_url = reverse_lazy('customer_list')

# Similar views for Payment, ServicePlan, and CustomerService would follow
# Implement List, Detail, Create, Update, Delete views for each model

# views.py
from django.shortcuts import render
from datetime import date
from .models import Customer



@login_required
@permission_required_with_redirect('customers.view_payment')
def payment_status_view(request):
    today = date.today()
    selected_month_param = request.GET.get('month')

    year, month = today.year, today.month
    if selected_month_param:
        try:
            parsed_month = datetime.strptime(selected_month_param, '%Y-%m').date()
            year, month = parsed_month.year, parsed_month.month
        except (TypeError, ValueError):
            pass

    selected_first = date(year, month, 1)
    next_month_start = selected_first + relativedelta(months=1)

    status_filter = request.GET.get('status', 'all')
    if status_filter not in ('all', 'paid', 'unpaid'):
        status_filter = 'all'

    search_query = request.GET.get('q', '').strip()

    valid_methods = {choice[0] for choice in Payment._meta.get_field('method').choices}
    method_filter = request.GET.get('method', '')
    if method_filter not in valid_methods:
        method_filter = ''

    # Paid customers for the selected month only.
    payments_done = (
        Payment.objects
        .filter(month_for__year=year, month_for__month=month)
        .select_related('customer', 'received_by')
        .order_by('customer__first_name', 'customer__last_name')
    )
    if search_query:
        payments_done = payments_done.filter(
            Q(customer__username__icontains=search_query) |
            Q(customer__first_name__icontains=search_query) |
            Q(customer__last_name__icontains=search_query) |
            Q(customer__phone__icontains=search_query) |
            Q(invoice_number__icontains=search_query)
        )
    if method_filter:
        payments_done = payments_done.filter(method=method_filter)
    if status_filter == 'unpaid':
        payments_done = Payment.objects.none()

    # Unpaid customers for the selected month only:
    # installed on or before the selected month, with no payment recorded for that month.
    paid_customer_ids = Payment.objects.filter(
        month_for__year=year,
        month_for__month=month
    ).values_list('customer_id', flat=True)

    unpaid_customers = (
        Customer.objects
        .filter(
            service_plan__isnull=False,
            service_installation_date__isnull=False,
            service_installation_date__lt=next_month_start,
        )
        .exclude(pk__in=paid_customer_ids)
        .select_related('service_plan')
        .order_by('first_name', 'last_name')
    )
    if search_query:
        unpaid_customers = unpaid_customers.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    if status_filter == 'paid':
        unpaid_customers = Customer.objects.none()

    unpaid_prepared = [
        {
            'customer': customer,
            'amount': customer.service_plan.price,
            'month_for': selected_first,
        }
        for customer in unpaid_customers
    ]

    paid_total = payments_done.aggregate(total=Sum('amount'))['total'] or 0
    unpaid_total = sum((entry['amount'] for entry in unpaid_prepared), 0)

    return render(request, 'customers/payment_status.html', {
        'payments_done': payments_done,
        'unpaid_data': unpaid_prepared,
        'month': selected_first,
        'year': year,
        'selected_month_value': selected_first.strftime('%Y-%m'),
        'status_filter': status_filter,
        'method_filter': method_filter,
        'search_query': search_query,
        'payment_methods': Payment._meta.get_field('method').choices,
        'paid_total': paid_total,
        'unpaid_total': unpaid_total,
    })

from django.db.models.functions import TruncMonth, TruncDate
from django.db.models import Sum
from datetime import date, datetime
from calendar import month_name
import json

@login_required
@permission_required_with_redirect('customers.view_expense')
def expense_monthly_report_view(request):
    print("🔥 ENTERED expense_monthly_report_view")
    year = int(request.GET.get('year', date.today().year))
    month = request.GET.get('month')  # optional

    expenses = Expense.objects.filter(date__year=year)

    if month:
        month = int(month)
        expenses = expenses.filter(date__month=month)
        daily_data = (
            expenses.values('date')
            .annotate(total=Sum('amount'))
            .order_by('date')
        )
        labels = [entry['date'].strftime('%b %d') for entry in daily_data]
        values = [float(entry['total']) for entry in daily_data]
        graph_label = f'Daily Expenses for {month_name[month]} {year}'
        summary_data = [(entry['date'].strftime('%b %d'), entry['total']) for entry in daily_data]
    else:
        monthly_data = (
            expenses.annotate(month=TruncMonth('date'))
            .values('month')
            .annotate(total=Sum('amount'))
            .order_by('month')
        )
        labels = [entry['month'].strftime('%b') for entry in monthly_data]
        values = [float(entry['total']) for entry in monthly_data]
        graph_label = f'Monthly Expenses for {year}'
        summary_data = [(entry['month'].strftime('%B'), entry['total']) for entry in monthly_data]


        # ✅ DEBUG
    print("Expenses Count:", expenses.count())
    print("Labels:", labels)
    print("Values:", values)
    year_range = range(2022, date.today().year + 1)
    print("Year Range:", list(year_range))

    total_year = sum(values)
    year_range = range(2022, date.today().year + 1)  # Example: 2022 to 2025
    context = {
        'year': year,
        'month': month,
        'months': json.dumps(labels),               # for chart.js
        'monthly_totals': json.dumps(values),
        'graph_label': graph_label,
        'total_year': total_year,
        'monthly_data': summary_data,
        'year_range': year_range,
    }
    return render(request, 'expenses/expense_report.html', context)


from django.db.models.functions import TruncMonth
from django.db.models import Sum
from datetime import date, timedelta
import calendar
from django.contrib import messages
import json
@login_required
@permission_required_with_redirect('customers.add_payment')
def prefilled_payment_form(request, customer_id, year, month):
    customer = get_object_or_404(Customer, pk=customer_id)
    payment_month = date(year, month, 1)

    # Check if payment already exists
    existing_payment = Payment.objects.filter(customer=customer, month_for=payment_month).first()
    if existing_payment:
        messages.warning(request, "Payment for this customer and month already exists.")
        return redirect('payment_challan', pk=existing_payment.pk)

    initial_data = {
        'customer': customer,
        'amount': customer.service_plan.price,
        'month_for': payment_month,
        'payment_date': date.today(),
    }

    form = PaymentForm(initial=initial_data)

    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            if not payment.invoice_number:
                import uuid
                payment.invoice_number = f"INV-{uuid.uuid4().hex[:8].upper()}"
            payment.save()
            messages.success(request, "Payment successfully created.")
            return redirect('payment_challan', pk=payment.pk)

    return render(request, 'customers/payment_form.html', {'form': form})

from django.shortcuts import render, redirect
from .models import Expense, ExpenseCategory
from .forms import ExpenseForm
from django.db.models import Sum

from decimal import Decimal

@login_required
@permission_required_with_redirect('customers.view_expense')
def expense_dashboard(request):
    form = ExpenseForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('expense_dashboard')

    # --- Month/Year Filter ---
    today = date.today()
    selected_month = int(request.GET.get('month', today.month))
    selected_year = int(request.GET.get('year', today.year))

    expenses = (
        Expense.objects
        .select_related('category')
        .filter(date__month=selected_month, date__year=selected_year)
        .order_by('-date')
    )

    total_expense = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

    # Category Totals for filtered data
    category_totals = list(
        expenses.values('category__name')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )

    for cat in category_totals:
        if total_expense > 0:
            cat['percentage'] = (Decimal(cat['total']) / Decimal(total_expense)) * 100
        else:
            cat['percentage'] = 0

    # For dropdown options in template
    months = [
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December'),
    ]
    years = list(range(today.year - 3, today.year + 1))

    context = {
        'form': form,
        'expenses': expenses,
        'total_expense': total_expense,
        'category_totals': category_totals,
        'months': months,
        'years': years,
        'selected_month': selected_month,
        'selected_year': selected_year,
    }
    return render(request, 'expenses/expense_dashboard.html', context)


from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum
from django.contrib.auth.decorators import login_required
from .models import Customer, Payment
from dateutil.relativedelta import relativedelta
from datetime import timedelta
from django.core.paginator import Paginator

@login_required
@permission_required_with_redirect('customers.view_dashboard')
def dashboard(request):
    today = timezone.now().date()
    year = today.year
    month = today.month

    # Calculate metrics
    total_customers = Customer.objects.count()

    # Current month payments (using month_for to count payments for the month, not when they were received)
    current_month_payments = Payment.objects.filter(
        month_for__year=year,
        month_for__month=month
    )
    total_payments = current_month_payments.aggregate(total=Sum('amount'))['total'] or 0

    # Expected payments calculation
    active_customers = Customer.objects.filter(
        service_plan__isnull=False,
        status='active'
    )
    expected_payments = sum(
        customer.service_plan.price
        for customer in active_customers
        if customer.service_plan
    ) or 0

    # Collection percentage
    payment_collection_percentage = 0
    if expected_payments > 0:
        payment_collection_percentage = min(round((total_payments / expected_payments) * 100, 1), 100)

    # Recent payments
    recent_payments = Payment.objects.order_by('-payment_date')[:5]

    # Overdue customers (ONLY for current month)
    overdue_customers = []
    for customer in Customer.objects.filter(
        service_plan__isnull=False,
        service_installation_date__isnull=False
    ).select_related('service_plan'):
        installation_date = customer.service_installation_date

        # Calculate expected due date for current month
        months_since = (year - installation_date.year) * 12 + (month - installation_date.month)
        due_date = installation_date + relativedelta(months=months_since)

        # Make sure due_date is in the same month as today
        if due_date.year == year and due_date.month == month:
            if not customer.payments.filter(
                month_for__year=year,
                month_for__month=month
            ).exists():
                days_overdue = (today - due_date).days
                if days_overdue > 0:  # Only count if it's actually overdue
                    overdue_customers.append({
                        'customer': customer,
                        'due_date': due_date,
                        'due_month': due_date.strftime('%B %Y'),
                        'amount': customer.service_plan.price,
                        'days_overdue': days_overdue
                    })

    overdue_customers_sorted = sorted(overdue_customers, key=lambda x: x['days_overdue'])

    # Payment status
    paid_customers = []
    unpaid_customers = []
    for customer in Customer.objects.filter(service_plan__isnull=False):
        if customer.is_payment_done_for_month(year, month):
            paid_customers.append(customer)
        else:
            unpaid_customers.append(customer)

    # Upcoming due customers (for next 7 days)
    due_soon = []
    reminder_window = 7

    for customer in Customer.objects.filter(
        service_plan__isnull=False,
        service_installation_date__isnull=False
    ).select_related('service_plan'):
        installation_date = customer.service_installation_date

        months_since = (year - installation_date.year) * 12 + (month - installation_date.month)
        next_due_date = installation_date + relativedelta(months=months_since)

        if next_due_date < today:
            next_due_date += relativedelta(months=1)

        show_from_date = next_due_date - timedelta(days=reminder_window)

        if show_from_date <= today <= next_due_date:
            if not customer.payments.filter(
                month_for__year=next_due_date.year,
                month_for__month=next_due_date.month
            ).exists():
                days_left = (next_due_date - today).days

                due_soon.append({
                    'customer': customer,
                    'due_date': next_due_date,
                    'due_month': next_due_date.strftime('%B %Y'),
                    'amount': customer.service_plan.price,
                    'days_left': days_left
                })

    due_soon_sorted = sorted(due_soon, key=lambda x: x['days_left'])
    upcoming_limited = due_soon_sorted[:7]
    paginator = Paginator(due_soon, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'upcoming_due_customers': upcoming_limited,
        'all_upcoming_due_customers': due_soon_sorted,
        'total_customers': total_customers,
        'total_payments': total_payments,
        'expected_payments': expected_payments,
        'overdue_customers': overdue_customers_sorted,  # ✅ now filtered for current month only
        'payment_collection_percentage': payment_collection_percentage,
        'recent_payments': recent_payments,
        'paid_count': len(paid_customers),
        'unpaid_count': len(unpaid_customers),
        'current_month': today.strftime('%B %Y'),
    }

    return render(request, 'customers/dashboard.html', context)


import logging
import phonenumbers
from phonenumbers import PhoneNumberFormat
from datetime import datetime, timedelta
import time
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from urllib.parse import quote
import os
if os.environ.get("DISPLAY"):
    import pywhatkit


logger = logging.getLogger(__name__)

def format_phone(phone_raw, default_region="PK"):
    try:
        # First clean the phone number
        phone_clean = ''.join(filter(str.isdigit, str(phone_raw)))
        
        # Parse with phonenumbers library
        phone_obj = phonenumbers.parse(phone_clean, default_region)
        
        if not phonenumbers.is_valid_number(phone_obj):
            raise ValueError("Invalid phone number after parsing")
            
        # Format in E.164 format (e.g. +923001234567)
        formatted = phonenumbers.format_number(phone_obj, PhoneNumberFormat.E164)
        
        # Additional validation for Pakistani numbers
        if default_region == "PK" and not formatted.startswith('+92'):
            raise ValueError("Pakistani numbers must start with +92")
            
        return formatted
        
    except Exception as e:
        logger.error(f"Phone format error for {phone_raw}: {str(e)}")
        return None

@require_POST
@login_required
def ajax_send_reminder(request):  # This is the view function that receives request
    customer_id = request.POST.get("customer_id")
    due_date_str = request.POST.get("due_date")
    action_type = request.POST.get("action_type", "instant")
    send_time = request.POST.get("send_time")
    
    try:
        customer = get_object_or_404(Customer, pk=customer_id)
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
        
        if not customer.service_plan:
            return JsonResponse({'success': False, 'msg': 'Customer has no service plan'})
            
        # Call the utility function without request parameter
        result = send_whatsapp_reminder(
            customer=customer, 
            due_date=due_date, 
            amount=customer.service_plan.price,
            action_type=action_type,
            send_time=send_time
        )
        
        if result["status"] == "success":
            # Save to reminders
            reminder = Reminder.objects.create(
                customer=customer,
                due_date=due_date,
                reminder_type='whatsapp',
                scheduled_time=timezone.now() if action_type != "schedule" else datetime.strptime(send_time, "%Y-%m-%d %H:%M"),
                status='sent' if action_type != "schedule" else 'pending',
                message=result["message"]
            )
            
            response_data = {
                'success': True,
                'msg': 'WhatsApp message sent!' if action_type != "schedule" else f'Reminder scheduled for {send_time}',
                'scheduled': action_type == "schedule"
            }
            
            if action_type == "instant":
                response_data['url'] = result['url']
            elif action_type == "schedule":
                response_data['scheduled_time'] = result['scheduled_time']
                
            return JsonResponse(response_data)
        else:
            return JsonResponse({'success': False, 'msg': result["message"]})
            
    except Exception as e:
        return JsonResponse({'success': False, 'msg': str(e)})


# This is a utility function, not a view - no request parameter needed
def send_whatsapp_reminder(customer, due_date, amount, action_type="instant", send_time=None):
    try:
        # Validate and format phone number
        phone = format_phone(customer.phone, "PK")
        if not phone:
            raise ValueError("Invalid phone number format. Must be a valid Pakistani number starting with +92")
        
        # Prepare message
        message = (
            f"Dear {customer.first_name},\n\n"
            f"Your payment of Rs{amount} for {due_date.strftime('%B %Y')} is due.\n"
            f"Please make the payment at your earliest convenience.\n\n"
            f"Thank you!"
        )

        if action_type == "instant":
            encoded_message = quote(message)
            whatsapp_url = f"https://wa.me/{phone}?text={encoded_message}"
            
            if len(whatsapp_url) > 2000:
                raise ValueError("Generated URL is too long")
                
            return {
                "status": "success",
                "url": whatsapp_url,
                "message": message
            }

        elif action_type == "automatic":
            now = datetime.now()
            send_time = now + timedelta(minutes=3)
            
            try:
                pywhatkit.close_tab(wait_time=2)
                time.sleep(2)
                pywhatkit.sendwhatmsg(
                    phone_no=phone,
                    message=message,
                    time_hour=send_time.hour,
                    time_min=send_time.minute,
                    wait_time=45,
                    tab_close=True,
                    close_time=5
                )
                time.sleep(10)
                return {"status": "success", "message": message}
            except Exception as e:
                raise ValueError(f"Automatic send failed: {str(e)}")

        elif action_type == "schedule":
            if isinstance(send_time, str):
                send_datetime = datetime.strptime(send_time, "%Y-%m-%d %H:%M")
            else:
                send_datetime = send_time
                
            if send_datetime <= datetime.now() + timedelta(minutes=30):
                raise ValueError("Scheduled time must be at least 30 minutes in future")
                
            pywhatkit.sendwhatmsg(
                phone_no=phone,
                message=message,
                time_hour=send_datetime.hour,
                time_min=send_datetime.minute,
                wait_time=30,
                tab_close=True,
                close_time=5
            )
            return {
                "status": "success",
                "scheduled_time": send_datetime.strftime("%Y-%m-%d %H:%M"),
                "message": message
            }

    except Exception as e:
        logger.error(f"WhatsApp send failed: {str(e)}")
        return {
            "status": "error",
            "message": str(e)
        }
from datetime import date

@login_required
def payment_challan_view(request, pk):
    payment = get_object_or_404(Payment, pk=pk)

    # Compute correct due date based on service_installation_date
    install_day = payment.customer.service_installation_date.day
    due_date = payment.month_for.replace(day=install_day)

    return render(request, 'customers/challan.html', {
        'payment': payment,
        'due_date': due_date,
    })



@require_POST
def ajax_schedule_reminder(request):
    customer_id = request.POST.get("customer_id")
    due_date_str = request.POST.get("due_date")
    time_str = request.POST.get("send_time")
    
    try:
        customer = get_object_or_404(Customer, pk=customer_id)
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
        send_time = datetime.strptime(time_str, "%H:%M").time()
        
        # Combine with today's date (or could use due_date)
        scheduled_datetime = datetime.combine(due_date, send_time)
        if timezone.is_naive(scheduled_datetime):
            scheduled_datetime = timezone.make_aware(scheduled_datetime)
            
        if not customer.service_plan:
            return JsonResponse({
                "success": False, 
                "msg": "Customer has no service plan"
            })
            
        Reminder.objects.create(
            customer=customer,
            due_date=due_date,
            reminder_type='whatsapp',
            scheduled_time=scheduled_datetime,
            status='pending',
            message=f"Scheduled payment reminder for {due_date.strftime('%B %Y')}"
        )
        
        return JsonResponse({
            "success": True, 
            "msg": f"Reminder scheduled for {scheduled_datetime.strftime('%Y-%m-%d %H:%M')}"
        })
        
    except Exception as e:
        return JsonResponse({"success": False, "msg": str(e)})


import os
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.utils.timezone import now

@login_required
def download_latest_db(request):
    # Absolute path to your SQLite DB
    db_path = os.path.join(settings.BASE_DIR, 'db.sqlite3')

    if not os.path.exists(db_path):
        return HttpResponse("Database file not found.", status=404)

    # Give it a timestamped download name
    filename = f"db_backup_{now().strftime('%Y%m%d_%H%M%S')}.sqlite3"

    response = FileResponse(open(db_path, 'rb'), as_attachment=True, filename=filename)
    response.set_cookie('backup_downloaded', '1', max_age=120, path='/')
    return response


from django.utils import timezone

@login_required
def create_backup(request):
    """Create a data backup in the format chosen by the customer (Excel/PDF/JSON/CSV/Monthly)."""
    from .backup_service import (
        generate_csv_backup, generate_excel_backup, generate_json_backup,
        generate_pdf_backup, generate_monthly_report_excel,
        generate_monthly_report_pdf
    )

    fmt = request.GET.get('format')

    if fmt == 'excel':
        buffer, filename, _ = generate_excel_backup()
        response = HttpResponse(
            buffer,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.set_cookie('backup_downloaded', '1', max_age=120, path='/')
        return response

    if fmt == 'pdf':
        buffer, filename, _ = generate_pdf_backup()
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.set_cookie('backup_downloaded', '1', max_age=120, path='/')
        return response

    if fmt == 'json':
        buffer, filename, _ = generate_json_backup()
        response = HttpResponse(buffer.getvalue(), content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.set_cookie('backup_downloaded', '1', max_age=120, path='/')
        return response

    if fmt == 'csv':
        buffer, filename, _ = generate_csv_backup()
        response = HttpResponse(buffer.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.set_cookie('backup_downloaded', '1', max_age=120, path='/')
        return response

    if fmt == 'monthly_excel':
        try:
            year = int(request.GET.get('year', timezone.now().year))
            month = int(request.GET.get('month', timezone.now().month))
        except ValueError:
            year, month = timezone.now().year, timezone.now().month
        buffer, filename, _ = generate_monthly_report_excel(year, month)
        response = HttpResponse(
            buffer,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.set_cookie('backup_downloaded', '1', max_age=120, path='/')
        return response

    if fmt == 'monthly_pdf':
        try:
            year = int(request.GET.get('year', timezone.now().year))
            month = int(request.GET.get('month', timezone.now().month))
        except ValueError:
            year, month = timezone.now().year, timezone.now().month
        buffer, filename, _ = generate_monthly_report_pdf(year, month)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.set_cookie('backup_downloaded', '1', max_age=120, path='/')
        return response

    # Pass year range and months for the monthly report form
    now = timezone.now()
    year_range = range(now.year - 5, now.year + 2)
    months = [
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December'),
    ]
    schedule = BackupSchedule.get_solo()
    return render(request, 'customers/backup.html', {
        'year_range': year_range,
        'months': months,
        'current_year': now.year,
        'current_month': now.month,
        'schedule': schedule,
    })


@login_required
def save_backup_schedule(request):
    if not request.user.is_superuser:
        messages.error(request, "You don't have permission to change the backup schedule.")
        return redirect('dashboard')

    if request.method != 'POST':
        return redirect('create_backup')

    time_str = (request.POST.get('reminder_time') or '00:00').strip()
    try:
        reminder_time = datetime.strptime(time_str, '%H:%M').time()
    except ValueError:
        messages.error(request, 'Invalid time. Please use HH:MM format.')
        return redirect('create_backup')

    enabled = request.POST.get('enabled') in ('on', 'true', '1', 'yes')
    schedule = BackupSchedule.get_solo()
    schedule.reminder_time = reminder_time
    schedule.enabled = enabled
    schedule.save()
    messages.success(
        request,
        f"Backup reminder {'enabled' if enabled else 'disabled'}"
        f"{' for ' + reminder_time.strftime('%I:%M %p') if enabled else ''}."
    )
    return redirect('create_backup')


@login_required
def backup_reminder_status(request):
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    schedule = BackupSchedule.get_solo()
    return JsonResponse({
        'enabled': schedule.enabled,
        'time': schedule.reminder_time.strftime('%H:%M'),
        'last_prompted_on': (
            schedule.last_prompted_on.isoformat()
            if schedule.last_prompted_on else None
        ),
    })


@login_required
def acknowledge_backup_reminder(request):
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    date_str = (request.POST.get('date') or '').strip()
    try:
        prompted_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Invalid date'}, status=400)

    schedule = BackupSchedule.get_solo()
    schedule.last_prompted_on = prompted_date
    schedule.save()
    return JsonResponse({'success': True, 'last_prompted_on': prompted_date.isoformat()})


from django.shortcuts import render, get_object_or_404, redirect
from .models import Expense

@login_required
@permission_required_with_redirect('customers.delete_expense')
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)

    if request.method == 'POST':
        expense.delete()
        return redirect('expense_dashboard')  # Replace with your actual view name

    return render(request, 'expenses/delete_expence.html', {'expense': expense})
from django.shortcuts import render, get_object_or_404, redirect
from .models import Expense
from .forms import ExpenseForm

@login_required
@permission_required_with_redirect('customers.change_expense')
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            return redirect('expense_dashboard')  # change this to your main expense page name
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'expenses/edit_expense.html', {'form': form, 'expense': expense})

