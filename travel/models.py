from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Avg


class Region(models.Model):
    slug = models.SlugField('Slug', unique=True)
    name = models.CharField('Нэр', max_length=60)
    color = models.CharField('Өнгө', max_length=7, default='#cccccc')
    pts = models.TextField('Газрын зургийн хилийн цэгүүд')
    lab_x = models.PositiveSmallIntegerField(default=50)
    lab_y = models.PositiveSmallIntegerField(default=25)
    pin_x = models.PositiveSmallIntegerField(default=50)
    pin_y = models.PositiveSmallIntegerField(default=25)
    stops = models.TextField('Зогсоолууд (мөр бүрт нэг)', blank=True)
    order = models.PositiveSmallIntegerField('Эрэмбэ', default=0)

    class Meta:
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    @property
    def key(self): return self.slug
    @property
    def lab(self): return (self.lab_x, self.lab_y)
    @property
    def pin(self): return (self.pin_x, self.pin_y)
    @property
    def stop_list(self): return [s.strip() for s in self.stops.splitlines() if s.strip()]


class Tour(models.Model):
    region = models.ForeignKey(Region, on_delete=models.CASCADE, related_name='tours', verbose_name='Бүс нутаг')
    slug = models.SlugField('Slug')
    name = models.CharField('Нэр', max_length=100)
    days = models.PositiveSmallIntegerField('Өдөр', default=5)
    price = models.PositiveIntegerField('Үнэ (₮)')
    description = models.TextField('Тайлбар', blank=True)
    image = models.ImageField('Зураг', upload_to='tours/', blank=True)
    is_active = models.BooleanField('Идэвхтэй', default=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['region__order', 'name']
        unique_together = [('region', 'slug')]

    def __str__(self):
        return f'{self.name} · {self.region.name}'

    @property
    def region_name(self): return self.region.name
    @property
    def price_fmt(self): return f'{self.price:,}₮'
    @property
    def itinerary(self):
        s = self.region.stop_list
        if not s: return []
        mid = [s[1 + i % (len(s) - 1)] if len(s) > 1 else s[0] for i in range(max(self.days, 2) - 2)]
        return ['Улаанбаатар → ' + s[0]] + mid + ['Улаанбаатар']
    def rating(self):
        return self.reviews.aggregate(a=Avg('rating'), n=models.Count('id'))


class Review(models.Model):
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField('Үнэлгээ', validators=[MinValueValidator(1), MaxValueValidator(5)])
    text = models.TextField('Сэтгэгдэл')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return f'{self.user} → {self.tour.name} ({self.rating})'

    @property
    def stars(self): return '★' * self.rating


class Booking(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, verbose_name='Аялал')
    name = models.CharField('Нэр', max_length=100)
    email = models.EmailField('И-мэйл')
    phone = models.CharField('Утас', max_length=30)
    date = models.DateField('Эхлэх огноо')
    people = models.PositiveSmallIntegerField('Хүний тоо', default=2)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return f'{self.name} · {self.tour.name}'


class ChatMessage(models.Model):
    ROLES = [('user', 'Хэрэглэгч'), ('bot', 'AI')]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    session_key = models.CharField(max_length=40, db_index=True)
    role = models.CharField(max_length=4, choices=ROLES)
    text = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created']

    def __str__(self):
        return f'[{self.role}] {self.text[:40]}'
