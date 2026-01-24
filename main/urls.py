# main/urls.py
from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.beranda, name='beranda'),
    path('about/', views.about, name='about'),
    path('jadwal/', views.jadwal, name='jadwal'),
    path("pemesanan/", views.pemesanan_view, name="pemesanan"),
    path("tiket/<int:pk>/", views.cetak_tiket, name="cetak_tiket"),
    path('cek-tiket/', views.cek_tiket_view, name='cek_tiket'),

    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("accounts/login/", views.login_view),

    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-dashboard/export/", views.admin_export_csv, name="admin_export_csv"),

    path("admin-dashboard/kapal/", views.kapal_list, name="kapal_list"),
    path("admin-dashboard/kapal/<int:pk>/edit/", views.kapal_edit, name="kapal_edit"),
    path("admin-dashboard/kapal/<int:pk>/delete/", views.kapal_delete, name="kapal_delete"),

    
    path("admin-dashboard/pelabuhan/", views.pelabuhan_list, name="pelabuhan_list"),
    path("admin-dashboard/pelabuhan/<int:pk>/edit/", views.pelabuhan_edit, name="pelabuhan_edit"),
    path("admin-dashboard/pelabuhan/<int:pk>/delete/", views.pelabuhan_delete, name="pelabuhan_delete"),

    path("pay/<int:pk>/", views.payment_pay, name="payment_pay"),
    path("payment/finish/<int:pk>/", views.payment_finish, name="payment_finish"),
    path("midtrans/notify/", views.midtrans_notify, name="midtrans_notify"),

    path("orders/", views.order_history, name="order_history"),
]
