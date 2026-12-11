from django.contrib import admin
from .models import Region, Tour, Review, Booking, ChatMessage

@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    list_display = ('name', 'region', 'days', 'price', 'is_active')
    list_filter = ('region', 'is_active')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('tour', 'user', 'rating', 'created')
    list_filter = ('rating',)

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('name', 'tour', 'date', 'people', 'user', 'created')
    list_filter = ('date',)

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('created', 'role', 'session_key', 'text')
    list_filter = ('role',)
