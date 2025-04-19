
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

from .services import LyricsService
from .models import SearchHistory, FavoriteLyric

def index(request):
    """Main page view"""
    return render(request, 'lyrics_app/index.html')

@csrf_exempt
def search_lyrics(request):
    """API endpoint for searching lyrics"""
    if request.method == 'POST':
        data = json.loads(request.body)
        query = data.get('query', '')
        
        if query:
            # Save search history
            SearchHistory.objects.create(query=query)
            
            # Search for lyrics
            lyrics_service = LyricsService()
            results = lyrics_service.search_songs(query)
            
            return JsonResponse({'results': results})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
def get_lyrics(request, song_id):
    """API endpoint for getting song lyrics"""
    lyrics_service = LyricsService()
    lyrics = lyrics_service.get_lyrics(song_id)
    
    return JsonResponse({'lyrics': lyrics})

@csrf_exempt
def save_favorite(request):
    """API endpoint for saving favorite lyrics"""
    if request.method == 'POST':
        data = json.loads(request.body)
        
        song_title = data.get('song_title', '')
        artist = data.get('artist', '')
        lyrics_snippet = data.get('lyrics_snippet', '')
        
        if song_title and artist and lyrics_snippet:
            favorite = FavoriteLyric.objects.create(
                song_title=song_title,
                artist=artist,
                lyrics_snippet=lyrics_snippet
            )
            
            return JsonResponse({'success': True, 'id': favorite.id})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

def get_search_history(request):
    """API endpoint for getting search history"""
    history = SearchHistory.objects.all()[:10]  # Get latest 10
    
    history_list = [{'query': item.query, 'timestamp': item.timestamp} for item in history]
    
    return JsonResponse({'history': history_list})

def get_favorites(request):
    """API endpoint for getting favorite lyrics"""
    favorites = FavoriteLyric.objects.all()
    
    favorites_list = [{
        'id': fav.id,
        'song_title': fav.song_title,
        'artist': fav.artist,
        'lyrics_snippet': fav.lyrics_snippet,
        'timestamp': fav.timestamp
    } for fav in favorites]
    
    return JsonResponse({'favorites': favorites_list})