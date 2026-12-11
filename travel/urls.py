from django.urls import path
from . import views
urlpatterns = [
    path('', views.home, name='home'),
    path('tours/', views.tours, name='tours'),
    path('tours/search/', views.search, name='search'),
    path('tours/<str:key>/', views.region, name='region'),
    path('tours/<str:key>/<slug:slug>/', views.tour, name='tour'),
    path('review/<int:pk>/', views.review_add, name='review_add'),
    path('services/', views.services, name='services'),
    path('about/', views.about, name='about'),
    path('register/', views.register, name='register'),
    path('booking/', views.BookingCreate.as_view(), name='booking'),
    path('bookings/', views.BookingList.as_view(), name='my_bookings'),
    path('bookings/<int:pk>/edit/', views.BookingUpdate.as_view(), name='booking_edit'),
    path('bookings/<int:pk>/delete/', views.BookingDelete.as_view(), name='booking_delete'),
    path('chat/', views.chat, name='chat'),
]
