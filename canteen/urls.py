"""
URL configuration for canteen app.
"""
from django.urls import path
from . import views

app_name = 'canteen'

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    path('dashboard/', views.dashboard, name='dashboard_alt'),

    # Students
    path('students/', views.students_list, name='students_list'),
    path('students/<uuid:student_id>/', views.student_detail, name='student_detail'),

    # Reports
    path('reports/', views.reports, name='reports'),
    path('reports/export/students/', views.export_students_csv, name='export_students'),
    path('reports/export/subscriptions/', views.export_subscriptions_csv, name='export_subscriptions'),
    path('reports/export/payments/', views.export_payments_csv, name='export_payments'),
    path('reports/export/extra-orders/', views.export_extra_orders_csv, name='export_extra_orders'),
    path('reports/export/revenue-summary/', views.export_revenue_summary_csv, name='export_revenue_summary'),

    # API Endpoints
    path('api/kpis/', views.api_kpis, name='api_kpis'),
    path('api/revenue/daily/', views.api_revenue_daily, name='api_revenue_daily'),
    path('api/packages/distribution/', views.api_packages_distribution, name='api_packages_distribution'),
    path('api/expiring-soon/', views.api_expiring_soon, name='api_expiring_soon'),
]
