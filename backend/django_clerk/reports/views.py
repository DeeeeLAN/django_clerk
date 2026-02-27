import csv
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from lcr_mirror.models import FinancialTransaction


def _parse_date_start(value):
    if not value:
        return None
    try:
        date_value = datetime.strptime(value, '%Y-%m-%d')
        return timezone.make_aware(date_value)
    except ValueError:
        return None


def _parse_date_end(value):
    if not value:
        return None
    try:
        date_value = datetime.strptime(value, '%Y-%m-%d') + timedelta(days=1)
        return timezone.make_aware(date_value)
    except ValueError:
        return None


def _extract_donor_name_from_data(raw_data):
    if not isinstance(raw_data, dict):
        return ''

    donor = raw_data.get('donationSlipLine', {}).get('slip', {}).get('donor', {})
    if isinstance(donor, dict):
        donor_names = donor.get('names', {})
        donor_name = (
            donor.get('name')
            or donor.get('displayName')
            or (donor_names.get('localUnitDisplayName') if isinstance(donor_names, dict) else None)
            or (donor_names.get('displayName') if isinstance(donor_names, dict) else None)
            or (donor_names.get('preferredName') if isinstance(donor_names, dict) else None)
            or (donor_names.get('fullName') if isinstance(donor_names, dict) else None)
        )
        if donor_name:
            return str(donor_name)

    donor_name = raw_data.get('donorName')
    if donor_name:
        return str(donor_name)

    return ''


def _get_donor_name(transaction):
    if transaction.donor:
        return transaction.donor.name
    return _extract_donor_name_from_data(transaction.data)


@staff_member_required
def financial_transactions_report(request):
    sortable_fields = {
        'id': 'id',
        'postedDate': 'postedDate',
        'donor': 'donor__name',
        'type': 'type',
        'amount': 'amount',
    }

    sort = request.GET.get('sort', 'postedDate')
    direction = request.GET.get('direction', 'desc')

    if sort not in sortable_fields:
        sort = 'postedDate'
    if direction not in {'asc', 'desc'}:
        direction = 'desc'

    filters = {
        'id': request.GET.get('id', '').strip(),
        'donor': request.GET.get('donor', '').strip(),
        'type': request.GET.get('type', '').strip(),
        'amount_min': request.GET.get('amount_min', '').strip(),
        'amount_max': request.GET.get('amount_max', '').strip(),
        'posted_from': request.GET.get('posted_from', '').strip(),
        'posted_to': request.GET.get('posted_to', '').strip(),
    }

    transactions = FinancialTransaction.objects.select_related('donor').all()

    if filters['id']:
        transactions = transactions.filter(id=filters['id'])

    if filters['donor']:
        transactions = transactions.filter(
            Q(donor__name__icontains=filters['donor'])
            | Q(donor__isnull=True, data__donorName__icontains=filters['donor'])
            | Q(donor__isnull=True, data__donationSlipLine__slip__donor__name__icontains=filters['donor'])
            | Q(donor__isnull=True, data__donationSlipLine__slip__donor__displayName__icontains=filters['donor'])
        )

    if filters['type']:
        transactions = transactions.filter(type__icontains=filters['type'])

    if filters['amount_min']:
        try:
            amount_min = Decimal(filters['amount_min'])
            transactions = transactions.filter(amount__gte=amount_min)
        except InvalidOperation:
            pass

    if filters['amount_max']:
        try:
            amount_max = Decimal(filters['amount_max'])
            transactions = transactions.filter(amount__lte=amount_max)
        except InvalidOperation:
            pass

    posted_from = _parse_date_start(filters['posted_from'])
    if posted_from:
        transactions = transactions.filter(postedDate__gte=posted_from)

    posted_to = _parse_date_end(filters['posted_to'])
    if posted_to:
        transactions = transactions.filter(postedDate__lt=posted_to)

    order_field = sortable_fields[sort]
    if direction == 'desc':
        order_field = f'-{order_field}'
    transactions = transactions.order_by(order_field)

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="financial_transactions.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Posted Date', 'Donor', 'Type', 'Amount'])

        for transaction in transactions:
            writer.writerow([
                transaction.id,
                timezone.localtime(transaction.postedDate).strftime('%Y-%m-%d %H:%M:%S') if timezone.is_aware(transaction.postedDate) else transaction.postedDate.strftime('%Y-%m-%d %H:%M:%S'),
                _get_donor_name(transaction),
                transaction.type,
                transaction.amount,
            ])
        return response

    base_params = request.GET.copy()
    base_params.pop('sort', None)
    base_params.pop('direction', None)
    base_params.pop('export', None)

    sort_links = {}
    for header in sortable_fields:
        header_params = base_params.copy()
        header_params['sort'] = header
        header_params['direction'] = 'asc' if sort != header or direction == 'desc' else 'desc'
        sort_links[header] = f'?{header_params.urlencode()}'

    export_params = request.GET.copy()
    export_params['export'] = 'csv'

    transaction_rows = list(transactions)
    for transaction in transaction_rows:
        transaction.donor_display_name = _get_donor_name(transaction)

    return render(
        request,
        'reports/financial_transactions_report.html',
        {
            'transactions': transaction_rows,
            'sort': sort,
            'direction': direction,
            'sort_links': sort_links,
            'filters': filters,
            'export_url': f'?{export_params.urlencode()}',
        },
    )
