# main/admin.py
from django.contrib import admin
from .models import Rute, Kapal, Pemesanan, Pelabuhan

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
