from django import forms
from .models import Pemesanan
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from .models import Kapal, Pelabuhan, Pemesanan, Rute 

class KapalForm(forms.ModelForm):
    class Meta:
        model = Kapal
        fields = ["nama", "operator"]
        widgets = {
            "nama": forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg"}),
            "operator": forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg"}),
        }

class PelabuhanForm(forms.ModelForm):
    class Meta:
        model = Pelabuhan
        fields = ["nama", "kota", "kode"]
        widgets = {
            "nama": forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg"}),
            "kota": forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg"}),
            "kode": forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg"}),
        }


class PemesananForm(forms.ModelForm):
    berangkat = forms.ChoiceField()
    tujuan = forms.ChoiceField()
    kapal = forms.ModelChoiceField(queryset=Kapal.objects.none())

    class Meta:
        model = Pemesanan
        fields = ["nama", "berangkat", "tujuan", "kapal", "tanggal"]  
        widgets = {
            "nama": forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg", "placeholder": "Nama penumpang"}),
            "tanggal": forms.DateInput(attrs={"type": "date", "class": "w-full border p-2 rounded-lg"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        origins = list(Pelabuhan.objects.values_list("nama", flat=True))
        dests   = list(Pelabuhan.objects.values_list("nama", flat=True))
        if not origins: origins = ["Pontianak", "Jakarta", "Surabaya", "Batam"]
        if not dests:   dests   = ["Jakarta", "Surabaya", "Batam", "Semarang"]

        self.fields["berangkat"].choices = [("", "Pilih pelabuhan asal")] + [(o, o) for o in origins]
        self.fields["tujuan"].choices    = [("", "Pilih pelabuhan tujuan")] + [(d, d) for d in dests]
        self.fields["berangkat"].widget.attrs.update({"class": "w-full border p-2 rounded-lg"})
        self.fields["tujuan"].widget.attrs.update({"class": "w-full border p-2 rounded-lg"})

        self.fields["kapal"].queryset = Kapal.objects.all().order_by("nama")
        self.fields["kapal"].widget.attrs.update({"class": "w-full border p-2 rounded-lg"})

    def clean(self):
        cleaned = super().clean()
        b, t = cleaned.get("berangkat"), cleaned.get("tujuan")
        if b and t and b == t:
            self.add_error("tujuan", "Tujuan harus berbeda dari pelabuhan berangkat.")
        return cleaned


class UserRegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        "class": "w-full border p-2 rounded-lg",
        "placeholder": "Password"
    }))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={
        "class": "w-full border p-2 rounded-lg",
        "placeholder": "Konfirmasi Password"
    }))

    class Meta:
        model = User
        fields = ["username", "email"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg"}),
            "email": forms.EmailInput(attrs={"class": "w-full border p-2 rounded-lg"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get("password")
        p2 = cleaned_data.get("confirm_password")
        if p1 and p2 and p1 != p2:
            self.add_error("confirm_password", "Password tidak sama")
        return cleaned_data


class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={"class": "w-full border p-2 rounded-lg"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"class": "w-full border p-2 rounded-lg"}))