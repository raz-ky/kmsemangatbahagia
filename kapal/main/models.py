from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings

class Rute(models.Model):
    asal = models.CharField(max_length=100)
    tujuan = models.CharField(max_length=100)

    class Meta:
        unique_together = ("asal", "tujuan")

    def __str__(self):
        return f"{self.asal} - {self.tujuan}"
    
class Kapal(models.Model):
    nama = models.CharField(max_length=100, unique=True)
    operator = models.CharField(max_length=100, blank=True)
    # NEW
    tarif = models.PositiveIntegerField(
        default=10, validators=[MinValueValidator(0), MaxValueValidator(9000)],
        help_text="Komponen harga (0–90)"
    )
    def __str__(self):
        return self.nama

class Pelabuhan(models.Model):
    nama = models.CharField(max_length=100, unique=True)
    kota = models.CharField(max_length=100, blank=True)
    kode = models.CharField(max_length=10, blank=True)
    # NEW
    tarif = models.PositiveIntegerField(
        default=25, validators=[MinValueValidator(0), MaxValueValidator(9000)],
        help_text="Komponen harga (0–90)"
    )
    class Meta:
        ordering = ["nama"]
    def __str__(self):
        return f"{self.kode+' - ' if self.kode else ''}{self.nama}"

class Pemesanan(models.Model):
    nama = models.CharField(max_length=100)
    berangkat = models.CharField(max_length=100, null=True, blank=True)
    tujuan = models.CharField(max_length=100, null=True, blank=True)
    kapal = models.ForeignKey(Kapal, on_delete=models.PROTECT, null=True, blank=True)
    tanggal = models.DateField(null=True, blank=True)
    dibuat = models.DateTimeField(auto_now_add=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="pemesanan_user",
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    def __str__(self):
        return f"{self.nama} | {self.berangkat} → {self.tujuan} | {self.kapal} | {self.tanggal}"

class Payment(models.Model):
    pemesanan = models.OneToOneField("Pemesanan", on_delete=models.CASCADE, related_name="payment")
    order_id = models.CharField(max_length=64, unique=True)
    gross_amount = models.PositiveIntegerField()  # nilai rupiah (tanpa desimal)
    snap_token = models.CharField(max_length=100, blank=True)
    snap_redirect_url = models.URLField(blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=30, default="pending")  # pending/settlement/capture/expire/cancel/deny
    payment_type = models.CharField(max_length=30, blank=True)
    fraud_status = models.CharField(max_length=20, blank=True)
    raw_notification = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.order_id} - {self.status}"



