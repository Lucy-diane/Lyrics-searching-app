
from django.db import models

class SearchHistory(models.Model):
    """Model to store search history"""
    query = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.query} - {self.timestamp}"
    
    class Meta:
        verbose_name_plural = "Search Histories"
        ordering = ['-timestamp']

class FavoriteLyric(models.Model):
    """Model to store favorite lyrics"""
    song_title = models.CharField(max_length=255)
    artist = models.CharField(max_length=255)
    lyrics_snippet = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.song_title} by {self.artist}"
    
    class Meta:
        ordering = ['-timestamp']