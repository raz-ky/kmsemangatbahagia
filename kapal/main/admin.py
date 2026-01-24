# main/admin.py
from django.contrib import admin
from .models import Rute, Kapal, Pemesanan, Pelabuhan, Payment

@admin.register(Rute)
class RuteAdmin(admin.ModelAdmin):
    list_display = ("asal", "tujuan",)
    search_fields = ("asal", "tujuan",)
    

@admin.register(Pelabuhan)
class PelabuhanAdmin(admin.ModelAdmin):
    list_display = ("nama", "kota", "kode", "tarif")
    list_editable = ("tarif",)

@admin.register(Kapal)
class KapalAdmin(admin.ModelAdmin):
    list_display = ("nama", "operator", "tarif")
    search_fields = ("nama", "operator", "tarif")
    list_editable = ("tarif",)

@admin.register(Pemesanan)
class PemesananAdmin(admin.ModelAdmin):
    list_display = ("nama", "berangkat", "tujuan", "kapal", "tanggal", "dibuat")
    list_filter = ("tanggal", "kapal", "berangkat", "tujuan")
    search_fields = ("nama",)
    readonly_fields = ("dibuat",)
    date_hierarchy = "tanggal"
    ordering = ("-dibuat",)
    list_per_page = 25

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order_id", "pemesanan", "gross_amount", "status", "payment_type", "created_at")
    list_filter = ("status", "payment_type", "created_at")
    search_fields = ("order_id", "transaction_id", "pemesanan__nama")
    readonly_fields = ("order_id", "transaction_id", "snap_token", "snap_redirect_url", "raw_notification", "created_at", "updated_at")
    ordering = ("-created_at",)
    list_per_page = 25

