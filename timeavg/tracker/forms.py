# -*- coding: utf-8 -*-
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser, ROLE_CHOICES, BEHAVIOR_CATEGORY_CHOICES


_INPUT_ATTRS = {'autocomplete': 'off'}


class RegisterForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('username',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Никнейм'
        self.fields['username'].help_text = ''
        self.fields['username'].widget.attrs.update(_INPUT_ATTRS)
        self.fields['password1'].label = 'Пароль'
        self.fields['password2'].label = 'Повторите пароль'


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Никнейм'
        self.fields['password'].label = 'Пароль'
        self.fields['username'].widget.attrs.update(_INPUT_ATTRS)


class AvatarForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('avatar',)


class ProfileEditForm(forms.ModelForm):
    current_mmr = forms.IntegerField(
        label='Текущий рейтинг (MMR)',
        min_value=0, max_value=20000,
        required=False,
        widget=forms.NumberInput(attrs={'placeholder': 'Ваш актуальный MMR'}),
    )
    current_behavior = forms.IntegerField(
        label='Текущая порядочность',
        min_value=0, max_value=12000,
        required=False,
        widget=forms.NumberInput(attrs={'placeholder': '0 – 12000'}),
    )

    class Meta:
        model = CustomUser
        fields = ('current_mmr', 'current_behavior')


class UserNewsForm(forms.Form):
    title = forms.CharField(
        max_length=200,
        label='Заголовок',
        widget=forms.TextInput(attrs={'placeholder': 'Кратко о чём...'}),
    )
    text = forms.CharField(
        label='Текст',
        widget=forms.Textarea(attrs={'placeholder': 'Расскажи подробнее...', 'rows': '4'}),
    )


class SearchEntryForm(forms.Form):
    mmr = forms.IntegerField(
        label='Рейтинг (MMR)',
        min_value=0, max_value=20000,
        widget=forms.NumberInput(attrs={'placeholder': 'Например: 3250'}),
    )
    behavior_score = forms.IntegerField(
        label='Порядочность',
        min_value=0, max_value=12000,
        widget=forms.NumberInput(attrs={'placeholder': '0 – 12000'}),
    )
    roles = forms.MultipleChoiceField(
        label='Роли',
        choices=ROLE_CHOICES,
        widget=forms.CheckboxSelectMultiple(),
    )
    local_time = forms.TimeField(
        label='Время начала поиска',
        widget=forms.TimeInput(attrs={'type': 'time'}),
    )
    duration_minutes = forms.IntegerField(
        label='Минуты',
        min_value=0, max_value=180,
        widget=forms.NumberInput(attrs={'placeholder': 'мин'}),
    )
    duration_seconds_field = forms.IntegerField(
        label='Секунды',
        min_value=0, max_value=59,
        widget=forms.NumberInput(attrs={'placeholder': 'сек'}),
    )
    is_party = forms.BooleanField(label='Игра искалась в пати', required=False)

    party_size = forms.IntegerField(
        label='Игроков в пати',
        min_value=2, max_value=5,
        required=False,
        widget=forms.NumberInput(attrs={'placeholder': '2 – 5'}),
    )
    party_mmr = forms.IntegerField(
        label='Примерный рейтинг пати (MMR)',
        min_value=0, max_value=20000,
        required=False,
        widget=forms.NumberInput(attrs={'placeholder': 'Примерный MMR'}),
    )
    party_behavior_category = forms.ChoiceField(
        label='Порядочность пати',
        choices=[('', '— выберите —')] + list(BEHAVIOR_CATEGORY_CHOICES),
        required=False,
    )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('is_party'):
            if not cleaned.get('party_size'):
                self.add_error('party_size', 'Укажите количество игроков')
            if cleaned.get('party_mmr') is None:
                self.add_error('party_mmr', 'Укажите примерный рейтинг пати')
            if not cleaned.get('party_behavior_category'):
                self.add_error('party_behavior_category', 'Укажите порядочность пати')
        return cleaned


BG_CHOICES = [
    # Free (4)
    ('', 'По умолчанию'),
    ('warm-rose', 'Тёплая роза'),
    ('night-sky', 'Ночное небо'),
    ('ember', 'Угли'),
    ('forest', 'Лес'),
    # Premium animated (12)
    ('premium-fire', 'Огонь'),
    ('premium-gold', 'Золото'),
    ('premium-neon', 'Неон'),
    ('premium-aurora', 'Аврора'),
    ('premium-plasma', 'Плазма'),
    ('premium-hex', 'Гексагоны'),
    ('premium-stars', 'Звёзды'),
    ('premium-circuit', 'Схема'),
    ('premium-vortex', 'Вихрь'),
    ('premium-prism', 'Призма'),
    ('premium-void', 'Пустота'),
    ('premium-matrix', 'Матрица'),
]


class ProfileCustomizeForm(forms.ModelForm):
    username = forms.CharField(
        label='Никнейм',
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Новый никнейм'}),
    )
    profile_bg = forms.ChoiceField(
        label='Фон профиля',
        choices=BG_CHOICES,
        required=False,
    )
    nick_color = forms.CharField(
        label='Цвет ника (HEX)',
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '#ec4899', 'type': 'color'}),
    )

    class Meta:
        model = CustomUser
        fields = ('username', 'profile_bg', 'nick_color')
