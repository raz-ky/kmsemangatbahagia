from django.shortcuts import render, redirect, get_object_or_404
from .forms import PemesananForm
from django.http import HttpResponse
from .models import Pemesanan
from reportlab.pdfgen import canvas
from io import BytesIO
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from .forms import UserRegisterForm, CustomLoginForm, PemesananForm
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from datetime import date, timedelta
from io import StringIO
import csv
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.dateparse import parse_date
from .models import Pemesanan, Kapal, Rute
from datetime import date as _date
from django.db.models import Count
from .models import Kapal, Pelabuhan
from .forms import KapalForm, PelabuhanForm
from django.contrib import messages
import time, json, requests, hashlib
from django.urls import reverse
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.conf import settings
from .models import Pemesanan, Payment, Pelabuhan, Kapal
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator


#ONLY FRONT_END
PRICELIST_MATRIX = {
    "Rasau Jaya": {
        "Kubu": 70000, "Batu Ampar": 75000, "Cabang Ruan": 90000,
        "Karang Anyar": 90000, "Kerawang": 90000, "Paket 5": 90000, "Durian Sebatang": 90000,
    },
    "Kubu": {
        "Rasau Jaya": 70000, "Batu Ampar": 75000, "Cabang Ruan": 90000,
        "Karang Anyar": 90000, "Kerawang": 90000, "Paket 5": 90000, "Durian Sebatang": 90000,
    },
    "Batu Ampar": {
        "Rasau Jaya": 75000, "Kubu": 75000, "Cabang Ruan": 40000,
        "Karang Anyar": 50000, "Kerawang": 70000, "Paket 5": 70000, "Durian Sebatang": 70000,
    },
    "Cabang Ruan": {
        "Rasau Jaya": 90000, "Kubu": 90000, "Batu Ampar": 40000,
        "Karang Anyar": 20000, "Kerawang": 40000, "Paket 5": 60000, "Durian Sebatang": 60000,
    },
    "Karang Anyar": {
        "Rasau Jaya": 90000, "Kubu": 90000, "Batu Ampar": 50000,
        "Cabang Ruan": 20000, "Kerawang": 20000, "Paket 5": 55000, "Durian Sebatang": 55000,
    },
    "Kerawang": {
        "Rasau Jaya": 90000, "Kubu": 90000, "Batu Ampar": 70000,
        "Cabang Ruan": 40000, "Karang Anyar": 20000, "Paket 5": 50000, "Durian Sebatang": 50000,
    },
    "Paket 5": {
        "Rasau Jaya": 90000, "Kubu": 90000, "Batu Ampar": 70000,
        "Cabang Ruan": 60000, "Karang Anyar": 55000, "Kerawang": 50000, "Durian Sebatang": 40000,
    },
    "Durian Sebatang": {
        "Rasau Jaya": 90000, "Kubu": 90000, "Batu Ampar": 70000,
        "Cabang Ruan": 60000, "Karang Anyar": 55000, "Kerawang": 50000, "Paket 5": 40000,
    }
}


def beranda(request):
    return render(request, 'main/beranda.html')

def about(request):
    return render(request, 'main/about.html')

def jadwal(request):
    return render(request, 'main/jadwal.html')

def register_view(request):
    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            login(request, user)
            return redirect("pemesanan")
    else:
        form = UserRegisterForm()
    return render(request, "main/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("pemesanan")
    else:
        form = CustomLoginForm()
    return render(request, "main/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def pemesanan_view(request):
    if request.method == "POST":
        form = PemesananForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user 
            # hitung harga dari master Pelabuhan + Kapal
            obj.harga = calc_harga(obj.berangkat, obj.tujuan, obj.kapal)
            obj.save()
            return redirect("payment_pay", pk=obj.id)  # lanjut ke pembayaran
    else:
        form = PemesananForm()

    # (opsional) kirim mapping tarif untuk preview harga di UI
    port_prices = dict(Pelabuhan.objects.values_list("nama", "tarif"))
    ship_prices = dict(Kapal.objects.values_list("id", "tarif"))
    return render(request, "main/pemesanantiket.html", {
        "form": form,
        "port_prices": port_prices,
        "ship_prices": ship_prices,
        "pricelist": PRICELIST_MATRIX,
    })

@login_required
def cetak_tiket(request, pk):
    pms = get_object_or_404(Pemesanan, pk=pk)

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    margin = 15 * mm

    # Header
    c.setFont("Helvetica-Bold", 18)
    c.drawString(margin, height - margin, "KM SEMANGAT BAHAGIA")
    c.setFont("Helvetica", 10)
    c.drawString(margin, height - margin - 14, "E-Ticket / Boarding Pass")

    # Kotak tiket
    box_top = height - margin - 36
    box_left = margin
    box_width = width - 2 * margin
    box_height = 90 * mm
    c.roundRect(box_left, box_top - box_height, box_width, box_height, 6, stroke=1, fill=0)

    # Isi tiket (kolom kiri)
    x = box_left + 12 * mm
    y = box_top - 16
    line = 16

    code = f"TK-{pms.tanggal:%Y%m%d}-{pms.id:05d}"

    c.setFont("Helvetica", 11)
    c.drawString(x, y,            f"Kode Tiket     : {code}")
    c.drawString(x, y - 1*line,   f"Nama Penumpang : {pms.nama}")
    c.drawString(x, y - 2*line,   f"Berangkat      : {pms.berangkat}")
    c.drawString(x, y - 3*line,   f"Tujuan         : {pms.tujuan}")
    c.drawString(x, y - 4*line,   f"Kapal          : {pms.kapal.nama}")
    c.drawString(x, y - 5*line,   f"Tanggal        : {pms.tanggal:%d-%m-%Y}")

    # QR Code (kolom kanan)
    payload = f"{code}|{pms.nama}|{pms.berangkat}|{pms.tujuan}|{pms.kapal.nama}|{pms.tanggal.isoformat()}"
    qr_widget = qr.QrCodeWidget(payload)
    b = qr_widget.getBounds()
    w, h = b[2] - b[0], b[3] - b[1]
    size = 40 * mm
    d = Drawing(size, size, transform=[size / w, 0, 0, size / h, 0, 0])
    d.add(qr_widget)
    renderPDF.draw(d, c, box_left + box_width - size - 12 * mm, box_top - size - 12 * mm)

    # Footer catatan
    c.setFont("Helvetica-Oblique", 8)
    c.setFillColor(colors.grey)
    c.drawRightString(width - margin, margin,
                      "Harap tiba di pelabuhan 60 menit sebelum keberangkatan. Bawa identitas asli.")
    c.setFillColor(colors.black)

    c.showPage()
    c.save()

    pdf = buffer.getvalue()
    buffer.close()

    # inline atau download
    response = HttpResponse(content_type="application/pdf")
    disposition = "attachment" if request.GET.get("download") == "1" else "inline"
    response["Content-Disposition"] = f'{disposition}; filename="tiket_{pms.id}.pdf"'
    response.write(pdf)
    return response

def cek_tiket_view(request):
    """
    View baru untuk halaman validasi tiket (cek keaslian).
    """
    context = {
        'kode_tiket_input': '', # Menyimpan apa yang diketik user
        'pemesanan': None,     # Objek pemesanan jika ditemukan
        'error': None,         # Pesan error jika gagal
        'payment_status': None,
        'status_color': 'gray'
    }

    if request.method == 'POST':
        kode_tiket = request.POST.get('kode_tiket', '').strip().upper()
        context['kode_tiket_input'] = kode_tiket

        if not kode_tiket:
            context['error'] = "Silakan masukkan kode tiket untuk divalidasi."
        
        # 1. Validasi format kode
        elif not kode_tiket.startswith("TK-") or kode_tiket.count("-") != 2:
            context['error'] = "Format kode tiket tidak valid. Contoh: TK-20251101-00005"
        
        else:
            try:
                # 2. Ambil ID dari kode tiket
                tiket_id = int(kode_tiket.split("-")[-1])
                
                # 3. Cek ke database
                pms = Pemesanan.objects.select_related('kapal', 'payment').get(id=tiket_id)
                
                # SUKSES: Tiket ditemukan
                context['pemesanan'] = pms
                
                # Dapatkan status pembayaran untuk validasi
                pay = getattr(pms, 'payment', None)
                
                if pay and pay.status in ('settlement', 'capture'):
                    context['payment_status'] = 'LUNAS (Tiket Valid)'
                    context['status_color'] = 'green'
                elif pay and pay.status == 'pending':
                    context['payment_status'] = 'PENDING (Menunggu Pembayaran)'
                    context['status_color'] = 'yellow'
                else:
                    context['payment_status'] = 'BELUM BAYAR / KADALUARSA'
                    context['status_color'] = 'red'

            except (ValueError, IndexError):
                context['error'] = "Format kode tiket tidak valid."
            except Pemesanan.DoesNotExist:
                context['error'] = "DATA TIDAK DITEMUKAN. Tiket ini tidak asli atau telah dihapus."
    
    # Render halaman baru, kirim konteks (hasil pencarian atau error)
    return render(request, 'main/validasi_tiket.html', context)


# def _apply_filters(request):
#     """Bangun queryset + state filter dari parameter GET."""
#     qs = Pemesanan.objects.select_related("kapal").all()

#     # ambil parameter
#     start_s = request.GET.get("start")
#     end_s = request.GET.get("end")
#     berangkat = request.GET.get("berangkat") or ""
#     tujuan = request.GET.get("tujuan") or ""
#     kapal_id = request.GET.get("kapal") or ""
#     q = request.GET.get("q") or ""

#     # default range: 14 hari terakhir
#     today = date.today()
#     start = parse_date(start_s) if start_s else (today - timedelta(days=13))
#     end = parse_date(end_s) if end_s else today

#     if start:
#         qs = qs.filter(tanggal__gte=start)
#     if end:
#         qs = qs.filter(tanggal__lte=end)

#     if berangkat:
#         qs = qs.filter(berangkat=berangkat)
#     if tujuan:
#         qs = qs.filter(tujuan=tujuan)
#     if kapal_id:
#         qs = qs.filter(kapal_id=kapal_id)
#     if q:
#         qs = qs.filter(nama__icontains=q)

#     # pilihan dropdown (ambil dari Rute jika ada; jika kosong, dari data Pemesanan)
#     origins = list(Rute.objects.values_list("asal", flat=True).distinct())
#     dests = list(Rute.objects.values_list("tujuan", flat=True).distinct())
#     if not origins:
#         origins = list(Pemesanan.objects.values_list("berangkat", flat=True).distinct())
#     if not dests:
#         dests = list(Pemesanan.objects.values_list("tujuan", flat=True).distinct())

#     kapal_list = Kapal.objects.all().order_by("nama")

#     selected = {
#         "start": start,
#         "end": end,
#         "berangkat": berangkat,
#         "tujuan": tujuan,
#         "kapal": int(kapal_id) if str(kapal_id).isdigit() else "",
#         "q": q,
#     }
#     return qs, origins, dests, kapal_list, selected

def _apply_filters(request):
    """Bangun queryset + state filter dari parameter GET."""
    
    # 1. Pastikan query mengambil SEMUA object, jangan ada .filter(user=request.user)
    qs = Pemesanan.objects.select_related("kapal").all().order_by('-tanggal')

    # ambil parameter
    start_s = request.GET.get("start")
    end_s = request.GET.get("end")
    berangkat = request.GET.get("berangkat") or ""
    tujuan = request.GET.get("tujuan") or ""
    kapal_id = request.GET.get("kapal") or ""
    q = request.GET.get("q") or ""

    # === PERBAIKAN DI SINI ===
    # Hapus default 14 hari. Jika kosong, biarkan None (artinya ambil semua data dari awal)
    start = parse_date(start_s) if start_s else None
    end = parse_date(end_s) if end_s else None 
    # =========================

    # Terapkan filter HANYA JIKA user memilih tanggal
    if start:
        qs = qs.filter(tanggal__gte=start)
    if end:
        qs = qs.filter(tanggal__lte=end)

    if berangkat:
        qs = qs.filter(berangkat=berangkat)
    if tujuan:
        qs = qs.filter(tujuan=tujuan)
    if kapal_id:
        qs = qs.filter(kapal_id=kapal_id)

    # --- LOGIKA PENCARIAN (Sama seperti sebelumnya) ---
    if q:
        if q.startswith("TK-") and q.count("-") == 2:
            try:
                tiket_id_str = q.split("-")[-1]
                tiket_id = int(tiket_id_str)
                qs = qs.filter(id=tiket_id)
            except (ValueError, IndexError):
                qs = qs.filter(nama__icontains=q)
        else:
            qs = qs.filter(nama__icontains=q)
    
    # --- Data untuk Dropdown (Sama seperti sebelumnya) ---
    origins = list(Rute.objects.values_list("asal", flat=True).distinct())
    dests = list(Rute.objects.values_list("tujuan", flat=True).distinct())
    if not origins:
        origins = list(Pemesanan.objects.values_list("berangkat", flat=True).distinct())
    if not dests:
        dests = list(Pemesanan.objects.values_list("tujuan", flat=True).distinct())

    kapal_list = Kapal.objects.all().order_by("nama")

    selected = {
        "start": start,
        "end": end,
        "berangkat": berangkat,
        "tujuan": tujuan,
        "kapal": int(kapal_id) if str(kapal_id).isdigit() else "",
        "q": q,
    }
    return qs, origins, dests, kapal_list, selected


@staff_member_required
def admin_dashboard(request):
    # 1. Ambil data dengan filter
    qs, origins, dests, kapal_list, selected = _apply_filters(request)
    
    # Exclude tanggal kosong
    qs = qs.exclude(tanggal__isnull=True)

    # 2. Hitung Metrics & Charts (Tetap menggunakan 'qs' agar akurat sesuai filter)
    today = _date.today()
    total = qs.count()
    today_count = qs.filter(tanggal=today).count()
    month_count = qs.filter(tanggal__year=today.year, tanggal__month=today.month).count()

    top_routes = (
        qs.values("berangkat", "tujuan")
          .annotate(jumlah=Count("id"))
          .order_by("-jumlah")[:5]
    )

    by_ship = (
        qs.values("kapal__nama")
          .annotate(jumlah=Count("id"))
          .order_by("-jumlah")
    )
    ship_labels = [row["kapal__nama"] or "—" for row in by_ship]
    ship_values = [row["jumlah"] for row in by_ship]

    daily_raw = (
        qs.values("tanggal")
          .annotate(jumlah=Count("id"))
          .order_by("tanggal")
    )

    daily_labels, daily_values = [], []
    for r in daily_raw:
        d = r["tanggal"]
        if isinstance(d, str):
            try:
                d = _date.fromisoformat(d[:10])
            except Exception:
                daily_labels.append(str(d))
                daily_values.append(r["jumlah"])
                continue
        daily_labels.append(d.strftime("%d-%m"))
        daily_values.append(r["jumlah"])

    # === PERUBAHAN UTAMA DI SINI (Pagination) ===
    # Kita urutkan data terbaru
    data_list = qs.order_by("-dibuat")
    
    # Tampilkan 20 data per halaman (bisa diubah angkanya)
    paginator = Paginator(data_list, 20) 
    
    page_number = request.GET.get('page')
    
    # Variabel 'recent' sekarang berisi Page Object, bukan list biasa.
    # Namun loop {% for p in recent %} di HTML TETAP AKAN BERJALAN normal.
    recent = paginator.get_page(page_number) 
    # ============================================

    context = {
        "origins": origins,
        "dests": dests,
        "kapal_list": kapal_list,
        "selected": selected,
        "metrics": {"total": total, "today": today_count, "month": month_count},
        "top_routes": top_routes,
        "recent": recent, # Ini sekarang objek halaman
        "ship_labels": ship_labels,
        "ship_values": ship_values,
        "daily_labels": daily_labels,
        "daily_values": daily_values,
    }
    return render(request, "main/admin_dashboard.html", context)


@staff_member_required
def admin_export_csv(request):
    # 1. Ambil data
    qs, *_ = _apply_filters(request)
    qs = qs.select_related('payment', 'kapal').order_by('-tanggal')

    # 2. Siapkan Response
    response = HttpResponse(content_type='text/csv')
    filename = f"Laporan_Keuangan_{date.today().strftime('%d-%m-%Y')}.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write(u'\ufeff'.encode('utf8')) # BOM untuk Excel

    writer = csv.writer(response)

    # 3. Header
    writer.writerow([
        "ID TIKET", 
        "TANGGAL", 
        "NAMA PENUMPANG", 
        "RUTE ASAL",
        "RUTE TUJUAN",
        "KAPAL", 
        "HARGA TIKET",  # Header
        "STATUS BAYAR", 
        "METODE BAYAR",
        "WAKTU TRANSAKSI"
    ])

    total_pendapatan_bersih = 0
    total_transaksi_sukses = 0

    # 4. Loop Data
    for p in qs:
        pay = getattr(p, "payment", None)
        status_bayar = pay.status if pay else "Belum Bayar"
        tipe_bayar = pay.payment_type if pay else "-"
        
        tgl_berangkat = p.tanggal.strftime("%d-%m-%Y") if p.tanggal else "-"
        waktu_transaksi = p.dibuat.strftime("%H:%M")
        
        # === PERBAIKAN HARGA 0 DI SINI ===
        # Cek apakah harga tersimpan di database?
        nominal = getattr(p, 'harga', 0)
        
        # Jika database 0 atau None, HITUNG ULANG pakai rumus rute
        if not nominal or nominal == 0:
            nominal = calc_harga(p.berangkat, p.tujuan, p.kapal)
        # =================================

        # Hitung Total Omzet (Hanya yang LUNAS/SETTLEMENT)
        if status_bayar == 'settlement' or status_bayar == 'capture':
            total_pendapatan_bersih += nominal
            total_transaksi_sukses += 1
            label_status = "LUNAS"
        elif status_bayar == 'pending':
            label_status = "MENUNGGU"
        elif status_bayar == 'expire':
            label_status = "KADALUARSA"
        else:
            label_status = status_bayar.upper()

        writer.writerow([
            f"TK-{p.id}",
            tgl_berangkat,
            p.nama,
            p.berangkat,
            p.tujuan,
            p.kapal.nama if p.kapal else "-",
            nominal,  # Nilai yang sudah diperbaiki
            label_status,
            tipe_bayar,
            waktu_transaksi
        ])

    # 5. Footer Laporan
    writer.writerow([])
    writer.writerow([])
    writer.writerow(["RINGKASAN LAPORAN KEUANGAN"])
    writer.writerow(["Total Tiket Terjual (Lunas)", f"{total_transaksi_sukses} Tiket"])
    writer.writerow(["TOTAL PENDAPATAN", total_pendapatan_bersih])
    writer.writerow([])
    writer.writerow(["Dicetak Oleh", request.user.username])
    writer.writerow(["Tanggal Cetak", date.today().strftime("%d %B %Y")])

    return response

@staff_member_required
def kapal_list(request):
    items = Kapal.objects.all().order_by("nama")
    form = KapalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Kapal berhasil ditambahkan.")
        return redirect("kapal_list")
    return render(request, "main/kapal_list.html", {"items": items, "form": form})

@staff_member_required
def kapal_edit(request, pk):
    obj = get_object_or_404(Kapal, pk=pk)
    form = KapalForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Kapal berhasil diperbarui.")
        return redirect("kapal_list")
    return render(request, "main/kapal_form.html", {"form": form, "title": f"Ubah Kapal: {obj.nama}"})

@staff_member_required
def kapal_delete(request, pk):
    obj = get_object_or_404(Kapal, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Kapal berhasil dihapus.")
        return redirect("kapal_list")
    return render(request, "main/confirm_delete.html", {"title": f"Hapus Kapal: {obj.nama}"})


# ========== PELABUHAN ==========
@staff_member_required
def pelabuhan_list(request):
    items = Pelabuhan.objects.all()
    form = PelabuhanForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Pelabuhan berhasil ditambahkan.")
        return redirect("pelabuhan_list")
    return render(request, "main/pelabuhan_list.html", {"items": items, "form": form})

@staff_member_required
def pelabuhan_edit(request, pk):
    obj = get_object_or_404(Pelabuhan, pk=pk)
    form = PelabuhanForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Pelabuhan berhasil diperbarui.")
        return redirect("pelabuhan_list")
    return render(request, "main/pelabuhan_form.html", {"form": form, "title": f"Ubah Pelabuhan: {obj}"})


@staff_member_required
def pelabuhan_delete(request, pk):
    obj = get_object_or_404(Pelabuhan, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Pelabuhan berhasil dihapus.")
        return redirect("pelabuhan_list")
    return render(request, "main/confirm_delete.html", {"title": f"Hapus Pelabuhan: {obj}"})

# def calc_harga(berangkat_nama: str, tujuan_nama: str, kapal_obj: Kapal) -> int:
#     asal   = Pelabuhan.objects.filter(nama=berangkat_nama).first()
#     tujuan = Pelabuhan.objects.filter(nama=tujuan_nama).first()
#     total = 0
#     if asal:   total += asal.tarif
#     if tujuan: total += tujuan.tarif
#     if kapal_obj: total += (kapal_obj.tarif or 0)
#     if total == 0:  # fallback
#         total = 1000
#     # jaga sandbox range 50–90
#     return max(1000, min(1000, int(total)))

# Di file views.py
# HAPUS fungsi calc_harga LAMA, dan GANTI dengan yang ini:



def calc_harga(berangkat_nama: str, tujuan_nama: str, kapal_obj: Kapal) -> int:
    """
    Menghitung harga berdasarkan logika hard-coded (sesuai Pricelist KM Semangat Bahagia)
    menggunakan serangkaian if/elif.

    Fungsi ini TIDAK LAGI mengambil tarif dari database (model Pelabuhan/Kapal).
    """

    # 1. Handle jika berangkat dan tujuan sama
    if berangkat_nama == tujuan_nama:
        return 0

    # --- PRICELIST ---

    # Rute dari: Rasau Jaya
    if berangkat_nama == "Rasau Jaya":
        if tujuan_nama == "Kubu": return 70000
        if tujuan_nama == "Batu Ampar": return 75000
        if tujuan_nama == "Cabang Ruan": return 90000
        if tujuan_nama == "Karang Anyar": return 90000
        if tujuan_nama == "Kerawang": return 90000
        if tujuan_nama == "Paket 5": return 90000
        if tujuan_nama == "Durian Sebatang": return 90000

    # Rute dari: Kubu
    elif berangkat_nama == "Kubu":
        if tujuan_nama == "Rasau Jaya": return 70000
        if tujuan_nama == "Batu Ampar": return 75000
        if tujuan_nama == "Cabang Ruan": return 90000
        if tujuan_nama == "Karang Anyar": return 90000
        if tujuan_nama == "Kerawang": return 90000
        if tujuan_nama == "Paket 5": return 90000
        if tujuan_nama == "Durian Sebatang": return 90000

    # Rute dari: Batu Ampar
    elif berangkat_nama == "Batu Ampar":
        if tujuan_nama == "Rasau Jaya": return 75000
        if tujuan_nama == "Kubu": return 75000
        if tujuan_nama == "Cabang Ruan": return 40000
        if tujuan_nama == "Karang Anyar": return 50000
        if tujuan_nama == "Kerawang": return 70000
        if tujuan_nama == "Paket 5": return 70000
        if tujuan_nama == "Durian Sebatang": return 70000

    # Rute dari: Cabang Ruan
    elif berangkat_nama == "Cabang Ruan":
        if tujuan_nama == "Rasau Jaya": return 90000
        if tujuan_nama == "Kubu": return 90000
        if tujuan_nama == "Batu Ampar": return 40000
        if tujuan_nama == "Karang Anyar": return 20000
        if tujuan_nama == "Kerawang": return 40000
        if tujuan_nama == "Paket 5": return 60000
        if tujuan_nama == "Durian Sebatang": return 60000

    # Rute dari: Karang Anyar
    elif berangkat_nama == "Karang Anyar":
        if tujuan_nama == "Rasau Jaya": return 90000
        if tujuan_nama == "Kubu": return 90000
        if tujuan_nama == "Batu Ampar": return 50000
        if tujuan_nama == "Cabang Ruan": return 20000
        if tujuan_nama == "Kerawang": return 20000
        if tujuan_nama == "Paket 5": return 55000
        if tujuan_nama == "Durian Sebatang": return 55000

    # Rute dari: Kerawang
    elif berangkat_nama == "Kerawang":
        if tujuan_nama == "Rasau Jaya": return 90000
        if tujuan_nama == "Kubu": return 90000
        if tujuan_nama == "Batu Ampar": return 70000
        if tujuan_nama == "Cabang Ruan": return 40000
        if tujuan_nama == "Karang Anyar": return 20000
        if tujuan_nama == "Paket 5": return 50000
        if tujuan_nama == "Durian Sebatang": return 50000

    # Rute dari: Paket 5
    elif berangkat_nama == "Paket 5":
        if tujuan_nama == "Rasau Jaya": return 90000
        if tujuan_nama == "Kubu": return 90000
        if tujuan_nama == "Batu Ampar": return 70000
        if tujuan_nama == "Cabang Ruan": return 60000
        if tujuan_nama == "Karang Anyar": return 55000
        if tujuan_nama == "Kerawang": return 50000
        if tujuan_nama == "Durian Sebatang": return 40000

    # Rute dari: Durian Sebatang
    elif berangkat_nama == "Durian Sebatang":
        if tujuan_nama == "Rasau Jaya": return 90000
        if tujuan_nama == "Kubu": return 90000
        if tujuan_nama == "Batu Ampar": return 70000
        if tujuan_nama == "Cabang Ruan": return 60000
        if tujuan_nama == "Karang Anyar": return 55000
        if tujuan_nama == "Kerawang": return 50000
        if tujuan_nama == "Paket 5": return 40000

    # 2. Fallback jika rute tidak ditemukan (atau ada typo)
    print(f"WARNING: Rute tidak ditemukan di logika if/elif: {berangkat_nama} -> {tujuan_nama}")
    return 50000  # Harga default jika rute tidak ada

def _snap_base():
    return "https://app.midtrans.com" if settings.MIDTRANS["is_production"] \
           else "https://app.sandbox.midtrans.com"

MIDTRANS_SNAP_URL = f"{_snap_base()}/snap/v1/transactions"
SNAP_JS_URL = f"{_snap_base()}/snap/snap.js"

def _effective_gross(amount: int) -> int:
    # beberapa channel menolak nominal terlalu kecil
    return max(int(amount), 1000)

@login_required
def payment_pay(request, pk):
    pms = get_object_or_404(Pemesanan, pk=pk)

    # 1) Hitung harga dari aturan (bukan field)
    harga = calc_harga(pms.berangkat, pms.tujuan, pms.kapal)
    gross = _effective_gross(harga)

    # 2) Ambil/buat Payment
    pay = getattr(pms, "payment", None)
    if not pay:
        order_id = f"{'PROD' if settings.MIDTRANS['is_production'] else 'SBX'}-ORD-{pms.id}-{int(time.time())}"
        pay = Payment.objects.create(
            pemesanan=pms,
            order_id=order_id,
            gross_amount=gross,
            status="pending",
        )

    # 3) Buat Snap token jika belum ada (atau kalau mau, bisa paksa refresh token lama)
    if not pay.snap_token:
        payload = {
            "transaction_details": {
                "order_id": pay.order_id,
                "gross_amount": gross,
            },
            "customer_details": {"first_name": pms.nama},
            "item_details": [{
                "id": "tiket",
                "price": gross,
                "quantity": 1,
                "name": f"Tiket {pms.berangkat}-{pms.tujuan}",
            }],
            "callbacks": {
                "finish": request.build_absolute_uri(
                    reverse("payment_finish", args=[pms.id])
                )
            },
        }
        headers = {"Content-Type": "application/json"}
        # Basic Auth: username=server_key, password=kosong
        auth = (settings.MIDTRANS["server_key"], "")

        resp = requests.post(
            MIDTRANS_SNAP_URL,
            headers=headers,
            auth=auth,
            data=json.dumps(payload),
            timeout=20,
        )
        if resp.status_code >= 400:
            return HttpResponseBadRequest(f"Gagal membuat transaksi Midtrans: {resp.text}")

        data = resp.json()
        pay.snap_token = data.get("token", "")
        pay.snap_redirect_url = data.get("redirect_url", "")
        pay.save(update_fields=["snap_token", "snap_redirect_url"])

    # 4) Kirim konteks ke template (termasuk SNAP_JS_URL agar cocok env)
    context = {
        "pemesanan": pms,
        "payment": pay,
        "client_key": settings.MIDTRANS["client_key"],
        "snap_js": SNAP_JS_URL,
        "harga": harga,
    }
    return render(request, "main/bayar.html", context)


@login_required
def payment_finish(request, pk):
    """
    Dipanggil setelah Snap ditutup. 
    FIX: Melakukan pengecekan aktif ke API Midtrans (Get Status) 
    untuk menghindari race condition webhook.
    """
    pms = get_object_or_404(Pemesanan, pk=pk)
    pay = getattr(pms, "payment", None)

    if not pay:
        messages.error(request, "Data pembayaran tidak ditemukan.")
        return redirect("pemesanan")

    # === LOGIC TAMBAHAN: Force Check ke Midtrans API ===
    if pay.status == "pending":
        try:
            # Tentukan URL API (Bukan URL Snap!)
            host = "https://api.midtrans.com" if settings.MIDTRANS["is_production"] else "https://api.sandbox.midtrans.com"
            url = f"{host}/v2/{pay.order_id}/status"
            
            # Auth menggunakan Server Key
            auth = (settings.MIDTRANS["server_key"], "")
            headers = {"Content-Type": "application/json", "Accept": "application/json"}
            
            # Request ke Midtrans
            resp = requests.get(url, auth=auth, headers=headers, timeout=10)
            
            if resp.status_code == 200:
                data = resp.json()
                new_status = data.get("transaction_status")
                fraud_status = data.get("fraud_status", "")

                # Logic mapping status Midtrans ke logic aplikasi Anda
                # Settlement = Uang masuk (Sukses)
                # Capture + Challenge = Pending (perlu manual approve di dashboard)
                # Capture + Accept = Sukses (Kartu Kredit)
                
                is_paid = False
                if new_status == "capture":
                    if fraud_status == "challenge":
                        # Status tetap pending/challenge
                        pass 
                    elif fraud_status == "accept":
                        is_paid = True
                elif new_status == "settlement":
                    is_paid = True
                
                # Jika terkonfirmasi bayar, update status database
                if is_paid:
                    pay.status = "settlement" # Normalisasi jadi settlement agar tiket bisa dicetak
                    pay.save()
                elif new_status != pay.status:
                    # Update status lain (expire/cancel/deny)
                    pay.status = new_status
                    pay.save()

        except Exception as e:
            print(f"Error checking Midtrans status: {e}")
            # Lanjut ke pengecekan database lokal jika API error
    # === END LOGIC ===

    # Cek status terakhir (setelah update di atas)
    if pay.status in ("settlement", "capture"):
        messages.success(request, "Pembayaran berhasil. Tiket siap dicetak.")
        return redirect("cetak_tiket", pk=pms.id)
    
    elif pay.status == "pending":
        messages.info(request, "Pembayaran masih diproses/pending. Silakan refresh halaman ini beberapa saat lagi.")
        # Redirect kembali ke view ini sendiri agar user bisa refresh manual
        # Atau kembali ke halaman bayar
        return redirect("payment_pay", pk=pms.id)
        
    elif pay.status in ("expire", "cancel", "deny"):
        messages.error(request, f"Transaksi gagal ({pay.status}). Silakan buat pesanan ulang.")
        return redirect("pemesanan")

    messages.info(request, "Status pembayaran belum tersedia.")
    return redirect("payment_pay", pk=pms.id)


@csrf_exempt
def midtrans_notify(request):
    """
    Webhook dari Midtrans. Validasi signature_key lalu simpan status Payment.
    Set URL ini di Midtrans: https://<domain-kamu>/midtrans/notify/
    """
    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        return HttpResponseBadRequest("Invalid JSON")

    order_id = data.get("order_id")
    status_code = data.get("status_code")
    gross_amount = data.get("gross_amount")  # string dari Midtrans
    signature_key = data.get("signature_key")

    # Validasi basic
    if not (order_id and status_code and gross_amount and signature_key):
        return HttpResponseBadRequest("Missing fields")

    # Validasi signature: sha512(order_id + status_code + gross_amount + SERVER_KEY)
    raw = f"{order_id}{status_code}{gross_amount}{settings.MIDTRANS['server_key']}"
    expected = hashlib.sha512(raw.encode("utf-8")).hexdigest()
    if expected != signature_key:
        return HttpResponse(status=403)

    pay = Payment.objects.filter(order_id=order_id).first()
    if not pay:
        return HttpResponse(status=404)

    # Update status
    pay.status = data.get("transaction_status", pay.status)
    pay.transaction_id = data.get("transaction_id", pay.transaction_id)
    pay.payment_type = data.get("payment_type", pay.payment_type)
    pay.fraud_status = data.get("fraud_status", pay.fraud_status)
    pay.raw_notification = data
    pay.save()

    return HttpResponse("OK")

@login_required
def order_history(request):
    qs = (Pemesanan.objects
          .filter(user=request.user)
          .select_related("kapal")       # akses kapal.nama
          .select_related("payment")     # reverse OneToOne: pembayaran
          .order_by("-created_at", "-id"))

    # bikin paginator biar ringan
    paginator = Paginator(qs, 10)
    page = request.GET.get("page")
    page_obj = paginator.get_page(page)

    # siapkan data status/gross yg aman meski belum ada Payment
    items = []
    for p in page_obj:
      pay = getattr(p, "payment", None)
      status = getattr(pay, "status", "belum bayar")
      gross  = getattr(pay, "gross_amount", None)
      items.append({
        "obj": p,
        "status": status,
        "gross": gross,
        "order_id": getattr(pay, "order_id", None),
      })

    return render(request, "main/orders.html", {
        "page_obj": page_obj,
        "items": items,
    })