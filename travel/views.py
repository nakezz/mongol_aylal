import json
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from . import ai
from .forms import BookingForm, ReviewForm
from .models import Region, Tour, Review, Booking, ChatMessage


def home(r):
    return render(r, 'travel/home.html', {'reviews': Review.objects.select_related('user', 'tour')[:2]})

def tours(r):
    return render(r, 'travel/tours.html', {'step': 1})

def region(r, key):
    reg = get_object_or_404(Region, slug=key)
    return render(r, 'travel/region.html', {'step': 2, 'region': reg, 'tours': reg.tours.filter(is_active=True)})

def tour(r, key, slug):
    t = get_object_or_404(Tour.objects.select_related('region'), region__slug=key, slug=slug, is_active=True)
    rt = t.rating()
    return render(r, 'travel/tour.html', {'step': 3, 'region': t.region, 'tour': t, 'reviews': t.reviews.select_related('user'),
                                          'avg': rt['a'], 'count': rt['n'], 'review_form': ReviewForm()})

def search(r):
    q, reg, sort = r.GET.get('q', '').strip(), r.GET.get('region', ''), r.GET.get('sort', '')
    qs = Tour.objects.filter(is_active=True).select_related('region')
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(region__name__icontains=q))
    if reg:
        qs = qs.filter(region__slug=reg)
    order = {'price': ['price'], '-price': ['-price'], 'days': ['days']}.get(sort, ['region__order', 'name'])
    return render(r, 'travel/search.html', {'tours': qs.order_by(*order), 'q': q, 'reg': reg, 'sort': sort})

def services(r):
    return render(r, 'travel/services.html')

def about(r):
    return render(r, 'travel/about.html', {'reviews': Review.objects.select_related('user', 'tour')[:3]})

def register(r):
    form = UserCreationForm(r.POST or None)
    if r.method == 'POST' and form.is_valid():
        login(r, form.save()); return redirect('home')
    return render(r, 'registration/register.html', {'form': form})


@login_required
@require_POST
def review_add(r, pk):
    t = get_object_or_404(Tour, pk=pk)
    form = ReviewForm(r.POST)
    if form.is_valid():
        rv = form.save(commit=False); rv.tour, rv.user = t, r.user; rv.save()
        messages.success(r, 'Сэтгэгдэл нэмэгдлээ.')
    else:
        messages.error(r, ' '.join(e for errs in form.errors.values() for e in errs))
    return redirect('tour', t.region.slug, t.slug)


# ---- Захиалга: бүрэн CRUD (Class-based views) ----
class OwnBooking(LoginRequiredMixin):
    model = Booking
    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related('tour__region')

class BookingList(OwnBooking, ListView):
    template_name = 'travel/booking_list.html'
    context_object_name = 'bookings'

class BookingCreate(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model, form_class = Booking, BookingForm
    template_name = 'travel/booking.html'
    success_url = reverse_lazy('my_bookings')
    success_message = 'Захиалга амжилттай бүртгэгдлээ.'
    def get_initial(self):
        t = Tour.objects.filter(slug=self.request.GET.get('tour')).first()
        return {'tour': t.pk} if t else {}
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)
    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        form = ctx['form']
        ctx['sel'] = Tour.objects.filter(slug=self.request.GET.get('tour')).first()
        return ctx

class BookingUpdate(OwnBooking, SuccessMessageMixin, UpdateView):
    form_class = BookingForm
    template_name = 'travel/booking.html'
    success_url = reverse_lazy('my_bookings')
    success_message = 'Захиалга шинэчлэгдлээ.'
    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw); ctx['sel'] = self.object.tour; return ctx

class BookingDelete(OwnBooking, DeleteView):
    template_name = 'travel/booking_confirm_delete.html'
    success_url = reverse_lazy('my_bookings')
    def form_valid(self, form):
        messages.success(self.request, 'Захиалга устгагдлаа.')
        return super().form_valid(form)


@require_http_methods(['GET', 'POST'])
def chat(r):
    if not r.session.session_key:
        r.session.create()
    sk = r.session.session_key
    qs = ChatMessage.objects.filter(session_key=sk)
    if r.method == 'GET':
        last = list(qs.order_by('-created')[:20])[::-1]
        return JsonResponse({'messages': [{'role': m.role, 'text': m.text} for m in last]})
    try:
        msg = (json.loads(r.body).get('message') or '').strip()
    except (ValueError, AttributeError):
        return JsonResponse({'error': 'Буруу хүсэлт.'}, status=400)
    if not 1 <= len(msg) <= 500:
        return JsonResponse({'error': 'Мессеж 1-500 тэмдэгттэй байх ёстой.'}, status=400)
    if qs.filter(role='user', created__gte=timezone.now() - timedelta(hours=1)).count() >= 30:
        return JsonResponse({'error': 'Цагт 30 мессеж илгээх хязгаартай. Түр хүлээнэ үү.'}, status=429)
    history = list(qs.order_by('-created')[:6])[::-1]
    try:
        reply = ai.ask(history, msg)
    except ai.AIError as e:
        return JsonResponse({'error': str(e)}, status=503)
    u = r.user if r.user.is_authenticated else None
    ChatMessage.objects.create(user=u, session_key=sk, role='user', text=msg)
    ChatMessage.objects.create(user=u, session_key=sk, role='bot', text=reply)
    return JsonResponse({'reply': reply})
