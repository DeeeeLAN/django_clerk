from django.urls import path

from reports.views import financial_transactions_report

urlpatterns = [
    path('financial-transactions/', financial_transactions_report, name='financial-transactions-report'),
]
