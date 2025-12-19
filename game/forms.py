from django import forms
from .models import Game, CustomCard


class CreateGameForm(forms.ModelForm):
    class Meta:
        model = Game
        fields = ["title", "difficulty", "use_custom_images"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Lotería de la banda"}),
            "difficulty": forms.Select(attrs={"class": "form-select"}),
            "use_custom_images": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class JoinGameForm(forms.Form):
    code = forms.CharField(
        max_length=10,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Código (ej: A1B2C3D4)"})
    )


class ChooseNameForm(forms.Form):
    display_name = forms.CharField(
        max_length=40,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Tu nombre (ej: Zahir)"})
    )


class CustomCardForm(forms.ModelForm):
    class Meta:
        model = CustomCard
        fields = ["friend_name", "image"]
        widgets = {
            "friend_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "¿Quién es esta carta?"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }
