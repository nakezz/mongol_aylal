from datetime import date
from django import forms
from .models import Booking, Review, Tour


def _style(form):
    for f in form.fields.values():
        f.widget.attrs.setdefault('class', 'form-select' if isinstance(f.widget, forms.Select) else 'form-control')


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['tour', 'name', 'email', 'phone', 'date', 'people']
        widgets = {'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields['tour'].queryset = Tour.objects.filter(is_active=True).select_related('region')
        _style(self)

    def clean_date(self):
        d = self.cleaned_data['date']
        if d < date.today():
            raise forms.ValidationError('Өнгөрсөн огноо сонгох боломжгүй.')
        return d

    def clean_people(self):
        p = self.cleaned_data['people']
        if not 1 <= p <= 30:
            raise forms.ValidationError('Хүний тоо 1-30 байх ёстой.')
        return p


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(label='Үнэлгээ', coerce=int, choices=[(i, '★' * i) for i in range(5, 0, -1)])

    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {'text': forms.Textarea(attrs={'rows': 4})}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        _style(self)

    def clean_text(self):
        t = self.cleaned_data['text'].strip()
        if len(t) < 10:
            raise forms.ValidationError('Сэтгэгдэл дор хаяж 10 тэмдэгттэй байх ёстой.')
        return t
