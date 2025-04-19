# lyrics_app/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/search/', views.search_lyrics, name='search_lyrics'),
    path('api/lyrics/<int:song_id>/', views.get_lyrics, name='get_lyrics'),
    path('api/favorite/', views.save_favorite, name='save_favorite'),
    path('api/history/', views.get_search_history, name='get_search_history'),
    path('api/favorites/', views.get_favorites, name='get_favorites'),
]
