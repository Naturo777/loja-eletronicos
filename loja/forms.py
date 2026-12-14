from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Avaliacao, Feedback

UFS = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()


class CheckoutForm(forms.Form):
    cliente_nome = forms.CharField(label="Nome completo", max_length=100)
    email = forms.EmailField(label="E-mail")
    telefone = forms.CharField(label="Telefone / WhatsApp", max_length=20)
    endereco = forms.CharField(label="Endereço", max_length=200)
    cidade = forms.CharField(label="Cidade", max_length=80)
    uf = forms.ChoiceField(label="UF", choices=[(u, u) for u in UFS], initial="RJ")


class AvaliacaoForm(forms.ModelForm):
    nota = forms.TypedChoiceField(label="Nota", coerce=int, choices=[(n, f"{n} estrela{'s' if n > 1 else ''}") for n in range(5, 0, -1)])

    class Meta:
        model = Avaliacao
        fields = ["nome", "nota", "comentario"]
        labels = {"nome": "Seu nome", "comentario": "Comentário"}
        widgets = {"comentario": forms.Textarea(attrs={"rows": 3})}


class FeedbackForm(forms.ModelForm):
    nota = forms.TypedChoiceField(label="Como foi sua experiência?", coerce=int, choices=[(n, f"{n} estrela{'s' if n > 1 else ''}") for n in range(5, 0, -1)])

    class Meta:
        model = Feedback
        fields = ["nome", "email", "tipo", "nota", "mensagem"]
        labels = {"nome": "Seu nome", "email": "E-mail", "tipo": "Tipo", "mensagem": "Mensagem"}
        widgets = {"mensagem": forms.Textarea(attrs={"rows": 4})}


class RastreioForm(forms.Form):
    codigo = forms.CharField(label="Código do pedido", max_length=12)
    email = forms.EmailField(label="E-mail da compra")


class EntrarForm(AuthenticationForm):
    username = forms.CharField(label="E-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}))

    error_messages = {**AuthenticationForm.error_messages,
                      "invalid_login": "E-mail ou senha incorretos."}

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class CadastroForm(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=60)
    email = forms.EmailField(label="E-mail")

    class Meta:
        model = get_user_model()
        fields = ("first_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if get_user_model().objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Já existe uma conta com este e-mail. Entre com sua senha.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user
