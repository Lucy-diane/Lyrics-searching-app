

import requests
import os
from dotenv import load_dotenv

load_dotenv()

class LyricsService:
    def __init__(self):
        # Using Genius API as an example
        # In a real app, you'd register for API keys at https://genius.com/api-clients
        self.base_url = "https://api.genius.com"
        self.headers = {
            "Authorization": f"Bearer {os.getenv('GENIUS_API_KEY', 'YOUR_API_KEY')}"
        }
    
    def search_songs(self, query):
        """Search for songs based on a query"""
        endpoint = f"{self.base_url}/search"
        params = {"q": query}
        
        try:
            response = requests.get(endpoint, headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("response", {}).get("hits", [])
        except requests.exceptions.RequestException as e:
            print(f"Error searching for songs: {e}")
            return []
    
    def get_lyrics(self, song_id):
        """Get lyrics for a specific song by ID"""
        endpoint = f"{self.base_url}/songs/{song_id}"
        
        try:
            response = requests.get(endpoint, headers=self.headers)
            response.raise_for_status()
            data = response.json()
            
            # Note: The Genius API doesn't provide lyrics directly in the API
            # In a real app, you might need to scrape the page or use another service
            song_url = data.get("response", {}).get("song", {}).get("url")
            
            # This is a simplified example - in a real app you'd parse the HTML
            lyrics = f"Visit {song_url} to view full lyrics"
            return lyrics
        except requests.exceptions.RequestException as e:
            print(f"Error getting lyrics: {e}")
            return "Lyrics not available"