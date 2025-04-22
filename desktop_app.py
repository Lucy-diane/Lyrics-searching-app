import sys
import os
import threading
import subprocess
import platform
import speech_recognition as sr
import requests
import json
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                           QLabel, QPushButton, QLineEdit, QSplitter, QSizePolicy, QScrollArea,
                           QTextBrowser)
from PyQt5.QtCore import Qt, QUrl, QTimer, pyqtSignal, pyqtSlot
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineProfile, QWebEnginePage
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtGui import QIcon, QFont

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class LyricsAPI:
    """A class to handle lyrics API requests"""
    
    def __init__(self):
        self.genius_api_key = os.getenv('GENIUS_API_KEY')
        self.base_url = "https://api.genius.com"
    
    def search_genius(self, query):
        """Search for lyrics using Genius API"""
        try:
            headers = {
                'Authorization': f'Bearer {self.genius_api_key}',
                'User-Agent': 'LyricsFinder/1.0'
            }
            params = {
                'q': query
            }
            
            response = requests.get(
                f'{self.base_url}/search',
                params=params,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data and 'response' in data and 'hits' in data['response'] and data['response']['hits']:
                    # Get the first hit
                    hit = data['response']['hits'][0]['result']
                    return {
                        'title': hit.get('title'),
                        'artist': hit.get('primary_artist', {}).get('name'),
                        'url': hit.get('url'),
                        'id': hit.get('id')
                    }
            return None
        except Exception as e:
            print(f"Error searching Genius: {e}")
            return None
    
    def fetch_lyrics(self, artist, song):
        """Fetch lyrics for a specific artist and song"""
        try:
            # First try to find the song using Genius API
            search_result = self.search_genius(f"{song} {artist}")
            
            if search_result:
                # If we found a match, try to get the lyrics
                lyrics = self.fetch_genius_lyrics(search_result['url'])
                if lyrics:
                    return lyrics
            
            # Fallback to lyrics.ovh if Genius fails
            return self.fetch_lyrics_ovh(artist, song)
        except Exception as e:
            print(f"Error fetching lyrics: {e}")
            return self.fetch_lyrics_fallback(artist, song)
    
    def fetch_genius_lyrics(self, url):
        """Fetch lyrics from Genius URL using web scraping"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Genius stores lyrics in a div with class "Lyrics__Container"
                lyrics_div = soup.find('div', class_='Lyrics__Container')
                if lyrics_div:
                    # Clean up the lyrics by removing unwanted tags and attributes
                    for br in lyrics_div.find_all('br'):
                        br.replace_with('\n')
                    
                    lyrics = lyrics_div.get_text(separator='\n')
                    return lyrics.strip()
        except Exception as e:
            print(f"Error scraping Genius lyrics: {e}")
        return None
    
    def fetch_lyrics_ovh(self, artist, song):
        """Fetch lyrics from lyrics.ovh as a fallback"""
        try:
            response = requests.get(
                f"https://api.lyrics.ovh/v1/{artist}/{song}",
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('lyrics')
        except Exception as e:
            print(f"Error fetching from lyrics.ovh: {e}")
        return None
    
    def fetch_lyrics_fallback(self, artist, song):
        """Final fallback method for lyrics"""
        return f"""Could not fetch lyrics for "{song}" by {artist}.

Possible reasons:
- Song or artist name might be misspelled
- Lyrics might not be available in the databases
- API limits might have been reached

Try searching again with a more specific query."""
class LyricsFinderApp(QMainWindow):
    server_ready = pyqtSignal(str)
    server_error = pyqtSignal(str)
    voice_search_signal = pyqtSignal(str)
    lyrics_ready_signal = pyqtSignal(str, str, str)  # song, artist, lyrics
    
    def __init__(self):
        super().__init__()
        self.server_process = None
        self.server_url = "http://127.0.0.1:8000"
        self.recognizer = sr.Recognizer()
        self.lyrics_api = LyricsAPI()
        self.initUI()
        self.server_ready.connect(self.on_server_ready)
        self.server_error.connect(self.on_server_error)
        self.voice_search_signal.connect(self.perform_search)
        self.lyrics_ready_signal.connect(self.update_lyrics_display)
        self.is_recording = False
        self.current_song = ""
        self.current_artist = ""
        
    def initUI(self):
        self.setWindowTitle('Lyrics Finder - Desktop App')
        self.setGeometry(100, 100, 1200, 800)
        
        # Main layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Status area
        status_layout = QHBoxLayout()
        self.status_label = QLabel('Starting Django server...')
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("font-weight: bold; color: #444;")
        status_layout.addWidget(self.status_label)
        
        # Search area
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Enter song title or artist...")
        self.search_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #ccc;
                border-radius: 4px;
                font-size: 14px;
            }
        """)
        self.search_button = QPushButton("Search")
        self.search_button.setCursor(Qt.PointingHandCursor)
        self.search_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        
        self.voice_button = QPushButton("🎤")
        self.voice_button.setToolTip("Search by voice")
        self.voice_button.setCursor(Qt.PointingHandCursor)
        self.voice_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                padding: 8px 12px;
                border: none;
                border-radius: 4px;
                font-size: 18px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
        """)
        
        search_layout.addWidget(self.search_input, 7)
        search_layout.addWidget(self.search_button, 1)
        search_layout.addWidget(self.voice_button, 1)
        
        # Reload button
        self.reload_button = QPushButton("Reload App")
        self.reload_button.setCursor(Qt.PointingHandCursor)
        self.reload_button.setVisible(False)
        self.reload_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        
        # Content area with splitter
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Web view area
        web_container = QWidget()
        web_layout = QVBoxLayout(web_container)
        web_layout.setContentsMargins(0, 0, 0, 0)
        
        # Configure web view with less restrictive settings
        profile = QWebEngineProfile("lyrics_finder_profile")
        page = QWebEnginePage(profile)
        
        self.web_view = QWebEngineView()
        self.web_view.setPage(page)
        self.web_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Add a label above web view
        web_header = QLabel("Song Information")
        web_header.setStyleSheet("font-size: 18px; font-weight: bold; color: #333;")
        web_layout.addWidget(web_header)
        web_layout.addWidget(self.web_view)
        
        # Lyrics display area with scroll
        lyrics_container = QWidget()
        lyrics_layout = QVBoxLayout(lyrics_container)
        
        lyrics_header_layout = QHBoxLayout()
        lyrics_header = QLabel("Lyrics")
        lyrics_header.setStyleSheet("font-size: 18px; font-weight: bold; color: #333;")
        lyrics_header_layout.addWidget(lyrics_header)
        
        # Add song title and artist display
        self.song_info_label = QLabel("")
        self.song_info_label.setStyleSheet("font-size: 14px; color: #666; font-style: italic;")
        self.song_info_label.setAlignment(Qt.AlignRight)
        lyrics_header_layout.addWidget(self.song_info_label, 1)
        
        lyrics_layout.addLayout(lyrics_header_layout)
        
        # Use QTextBrowser instead of QLabel for better text rendering
        self.lyrics_display = QTextBrowser()
        self.lyrics_display.setOpenExternalLinks(True)
        self.lyrics_display.setStyleSheet("""
            QTextBrowser {
                background-color: white;
                padding: 15px;
                border: 1px solid #ddd;
                border-radius: 5px;
                font-size: 14px;
                line-height: 1.6;
            }
        """)
        lyrics_layout.addWidget(self.lyrics_display)
        
        # Add both panels to splitter
        self.splitter.addWidget(web_container)
        self.splitter.addWidget(lyrics_container)
        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 3)
        
        # Add all layouts to main layout
        main_layout.addLayout(status_layout)
        main_layout.addLayout(search_layout)
        main_layout.addWidget(self.reload_button)
        main_layout.addWidget(self.splitter, 1)
        
        # Connect signals
        self.search_button.clicked.connect(self.on_search_clicked)
        self.search_input.returnPressed.connect(self.on_search_clicked)
        self.voice_button.clicked.connect(self.toggle_voice_recording)
        self.reload_button.clicked.connect(self.reload_web_view)
        
        # Apply global stylesheet
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QLabel {
                color: #333;
            }
        """)
        
        # Start the Django server in a separate thread
        threading.Thread(target=self.start_django_server, daemon=True).start()
    
    def start_django_server(self):
        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            
            # Choose the correct path based on the operating system
            if platform.system() == "Windows":
                python_exec = os.path.join(script_dir, "lyrics_env", "Scripts", "python.exe")
            else:  # macOS or Linux
                python_exec = os.path.join(script_dir, "lyrics_env", "bin", "python")
            
            # Check if the virtual environment exists
            if not os.path.exists(python_exec):
                # Try using system Python if virtual env not found
                python_exec = "python" if platform.system() == "Windows" else "python3"
                print(f"Virtual environment not found, using system Python: {python_exec}")
            
            # Check if manage.py exists
            manage_py_path = os.path.join(script_dir, "manage.py")
            if not os.path.exists(manage_py_path):
                error_msg = f"Django manage.py not found at: {manage_py_path}"
                print(error_msg)
                self.server_error.emit(error_msg)
                # Try to proceed without Django
                self.server_ready.emit("http://localhost:8000")
                return
            
            # Start the Django server
            self.server_process = subprocess.Popen(
                [python_exec, 'manage.py', 'runserver'],
                cwd=script_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Read the server output
            server_started = False
            for line in iter(self.server_process.stdout.readline, ""):
                print(line, end='')
                
                # Check for different variations of server start messages
                if any(x in line for x in ["Starting development server", "Watching for file changes", "Django version"]):
                    server_started = True
                
                # Extract the server URL if different from default
                if "Starting development server at" in line:
                    import re
                    match = re.search(r'Starting development server at (http://[^\s]+)', line)
                    if match:
                        self.server_url = match.group(1)
                
                # Once we've seen enough to confirm server is running
                if server_started and ("Quit the server with" in line or "Watching for file changes" in line):
                    self.server_ready.emit(self.server_url)
                    break
                
                if "Error" in line or "exception" in line.lower() or "failed" in line.lower():
                    self.server_error.emit(f'Django server error: {line.strip()}')
            
            # If we get here without finding the expected messages
            if self.server_process.poll() is not None:
                self.server_error.emit(f'Django server exited with code {self.server_process.returncode}')
                # Try to proceed without Django
                self.server_ready.emit("http://localhost:8000")
                
            # Continue reading output to keep the pipe from filling up
            while self.server_process.poll() is None:
                line = self.server_process.stdout.readline()
                if line:
                    print(line, end='')
        
        except Exception as e:
            error_msg = f'Error starting server: {str(e)}'
            print(error_msg)
            self.server_error.emit(error_msg)
            # Try to proceed without Django
            self.server_ready.emit("http://localhost:8000")
    
    @pyqtSlot(str)
    def on_server_ready(self, url):
        self.status_label.setText(f'Ready to search for lyrics')
        # Initialize the web view with a custom HTML page
        self.initialize_web_view()
        
    def initialize_web_view(self):
        # Create a welcome HTML page
        welcome_html = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Lyrics Finder</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    margin: 20px;
                    color: #333;
                }
                h1 {
                    color: #2196F3;
                }
                .search-tips {
                    background: #f5f5f5;
                    padding: 15px;
                    border-radius: 5px;
                    margin-top: 20px;
                }
                .search-tips h3 {
                    margin-top: 0;
                    color: #4CAF50;
                }
                .example {
                    color: #666;
                    font-style: italic;
                }
            </style>
        </head>
        <body>
            <h1>Welcome to Lyrics Finder</h1>
            <p>Search for song lyrics by typing in the search box or using voice search.</p>
            
            <div class="search-tips">
                <h3>Search Tips:</h3>
                <ul>
                    <li>Use format: <span class="example">Song name by Artist</span></li>
                    <li>Or: <span class="example">Artist - Song name</span></li>
                    <li>Be specific to get the best results</li>
                </ul>
                
                <h3>Popular searches:</h3>
                <ul>
                    <li>Shape of You by Ed Sheeran</li>
                    <li>Billie Jean by Michael Jackson</li>
                    <li>Queen - Bohemian Rhapsody</li>
                </ul>
            </div>
        </body>
        </html>
        """
        
        # Load the HTML directly
        self.web_view.setHtml(welcome_html)
        
    @pyqtSlot(str)
    def on_server_error(self, error_msg):
        self.status_label.setText(error_msg)
        self.reload_button.setVisible(True)
        # Continue with limited functionality
        self.initialize_web_view()
    
    def reload_web_view(self):
        try:
            # Reset the web view
            self.initialize_web_view()
            self.status_label.setText("App reloaded")
            self.reload_button.setVisible(False)
            
            # Try to restart server if it's not running
            if self.server_process is None or self.server_process.poll() is not None:
                threading.Thread(target=self.start_django_server, daemon=True).start()
        except Exception as e:
            self.status_label.setText(f"Error reloading: {str(e)}")
    
    def on_search_clicked(self):
        query = self.search_input.text().strip()
        if query:
            self.perform_search(query)
    
    def perform_search(self, query):
        # Update status
        self.status_label.setText(f"Searching for: {query}")
        
        # Start lyrics fetching in a separate thread
        threading.Thread(target=self.process_search_query, args=(query,), daemon=True).start()
        
        # Update the web view with a loading message
        loading_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Searching...</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 20px;
                    line-height: 1.6;
                }}
                .loader {{
                    border: 5px solid #f3f3f3;
                    border-radius: 50%;
                    border-top: 5px solid #3498db;
                    width: 40px;
                    height: 40px;
                    animation: spin 2s linear infinite;
                    margin: 20px auto;
                }}
                @keyframes spin {{
                    0% {{ transform: rotate(0deg); }}
                    100% {{ transform: rotate(360deg); }}
                }}
            </style>
        </head> 
        <body>
            <h2>Searching for: {query}</h2>
            <div class="loader"></div>
            <p>Looking for lyrics and song information...</p>
        </body>
        </html>
        """
        self.web_view.setHtml(loading_html)
    
    def process_search_query(self, query):
        """Process the search query to find artist and song, then fetch lyrics"""
        try:
            # Parse the query
            artist, song = self.parse_query(query)
            
            if not artist and not song:
                # If parsing failed, use the whole query as the song
                song = query
                artist = "Unknown"
            
            # Fetch the lyrics
            lyrics = self.lyrics_api.fetch_lyrics(artist, song)
            
            # Update the UI with the results
            self.lyrics_ready_signal.emit(song, artist, lyrics)
            
            # Create a web page with the search results
            self.create_search_results_page(song, artist)
            
        except Exception as e:
            error_message = f"Error processing search: {str(e)}"
            print(error_message)
            self.lyrics_ready_signal.emit("Error", "", f"Error searching for lyrics: {str(e)}\nPlease try another search.")
            self.status_label.setText("Search error")
    
    def parse_query(self, query):
        """Parse query to extract artist and song"""
        # Check if query contains "by" to separate artist and song
        if " by " in query.lower():
            parts = query.lower().split(" by ", 1)
            song = parts[0].strip().title()
            artist = parts[1].strip().title()
            return artist, song
        # Check if query contains "-" to separate artist and song
        elif " - " in query:
            parts = query.split(" - ", 1)
            artist = parts[0].strip().title()
            song = parts[1].strip().title()
            return artist, song
        else:
            # Try to make a best guess
            words = query.split()
            if len(words) >= 3:
                # Simple heuristic: assume last word or two might be artist
                song = " ".join(words[:-1]).title()
                artist = words[-1].title()
                return artist, song
            else:
                # Not enough information to parse
                return None, query.title()
    
    def create_search_results_page(self, song, artist):
        """Create a HTML page with song information"""
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{song} by {artist}</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 20px;
                    line-height: 1.6;
                }}
                .song-info {{
                    background-color: #f9f9f9;
                    padding: 15px;
                    border-radius: 5px;
                    margin-bottom: 20px;
                }}
                .song-title {{
                    font-size: 24px;
                    color: #2196F3;
                    margin: 0;
                }}
                .artist-name {{
                    font-size: 18px;
                    color: #666;
                    margin-top: 5px;
                }}
                .info-section {{
                    margin-top: 20px;
                }}
                .info-section h3 {{
                    color: #4CAF50;
                    border-bottom: 1px solid #ddd;
                    padding-bottom: 5px;
                }}
                .search-links {{
                    margin-top: 20px;
                }}
                .search-links a {{
                    display: inline-block;
                    margin-right: 10px;
                    color: #2196F3;
                    text-decoration: none;
                }}
                .search-links a:hover {{
                    text-decoration: underline;
                }}
            </style>
        </head>
        <body>
            <div class="song-info">
                <h1 class="song-title">{song}</h1>
                <p class="artist-name">by {artist}</p>
            </div>
            
            <div class="info-section">
                <h3>About This Song</h3>
                <p>This section would display information about "{song}" by {artist}.</p>
                <p>In a full implementation, this would include details like:</p>
                <ul>
                    <li>Release date</li>
                    <li>Album information</li>
                    <li>Genre</li>
                    <li>Chart positions</li>
                </ul>
            </div>
            
            <div class="search-links">
                <h3>More Information:</h3>
                <a href="https://www.google.com/search?q={song.replace(' ', '+')}+{artist.replace(' ', '+')}+song" target="_blank">Google Search</a>
                <a href="https://www.youtube.com/results?search_query={song.replace(' ', '+')}+{artist.replace(' ', '+')}+official" target="_blank">YouTube</a>
                <a href="https://genius.com/search?q={song.replace(' ', '+')}+{artist.replace(' ', '+')}" target="_blank">Genius Lyrics</a>
            </div>
        </body>
        </html>
        """
        
        # Update the web view with song information
        QTimer.singleShot(0, lambda: self.web_view.setHtml(html_content))
    
    @pyqtSlot(str, str, str)
    def update_lyrics_display(self, song, artist, lyrics):
        """Update the lyrics display with formatted lyrics"""
        # Update song info label
        if song and artist and artist != "Unknown":
            self.song_info_label.setText(f"{song} by {artist}")
        elif song:
            self.song_info_label.setText(f"{song}")
        else:
            self.song_info_label.setText("")
        
        # Format lyrics for display
        formatted_lyrics = lyrics.replace('\n', '<br>')
        
        # Update the lyrics display
        self.lyrics_display.setHtml(formatted_lyrics)
        
        # Update status
        if lyrics and "not found" not in lyrics.lower():
            self.status_label.setText(f"Found lyrics for: {song} by {artist}")
        else:
            self.status_label.setText(f"Could not find exact lyrics for: {song}")
        
        # Store current song and artist
        self.current_song = song
        self.current_artist = artist
    
    def toggle_voice_recording(self):
        if self.is_recording:
            self.voice_button.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    padding: 8px 12px;
                    border: none;
                    border-radius: 4px;
                    font-size: 18px;
                }
            """)
            self.is_recording = False
            self.status_label.setText("Voice recording stopped")
        else:
            self.voice_button.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    padding: 8px 12px;
                    border: none;
                    border-radius: 4px;
                    font-size: 18px;
                }
            """)
            self.is_recording = True
            self.status_label.setText("Listening... Speak now")
            threading.Thread(target=self.record_audio, daemon=True).start()
    
    def record_audio(self):
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source)
                audio = self.recognizer.listen(source, timeout=5)
                
                try:
                    text = self.recognizer.recognize_google(audio)
                    self.voice_search_signal.emit(text)
                    self.is_recording = False
                    QTimer.singleShot(0, lambda: self.voice_button.setStyleSheet("""
                        QPushButton {
                            background-color: #2196F3;
                            color: white;
                            padding: 8px 12px;
                            border: none;
                            border-radius: 4px;
                            font-size: 18px;
                        }
                    """))
                except sr.UnknownValueError:
                    self.status_label.setText("Could not understand audio")
                    self.is_recording = False
                    QTimer.singleShot(0, lambda: self.voice_button.setStyleSheet("""
                        QPushButton {
                            background-color: #2196F3;
                            color: white;
                            padding: 8px 12px;
                            border: none;
                            border-radius: 4px;
                            font-size: 18px;
                        }
                    """))
                except sr.RequestError as e:
                    self.status_label.setText(f"Error with speech recognition service: {e}")
                    self.is_recording = False
                    QTimer.singleShot(0, lambda: self.voice_button.setStyleSheet("""
                        QPushButton {
                            background-color: #2196F3;
                            color: white;
                            padding: 8px 12px;
                            border: none;
                            border-radius: 4px;
                            font-size: 18px;
                        }
                    """))
                except Exception as e:
                    self.status_label.setText(f"Speech recognition error: {str(e)}")
                    self.is_recording = False
                    QTimer.singleShot(0, lambda: self.voice_button.setStyleSheet("""
                        QPushButton {
                            background-color: #2196F3;
                            color: white;
                            padding: 8px 12px;
                            border: none;
                            border-radius: 4px;
                            font-size: 18px;
                        }
                    """))
        except Exception as e:
            self.status_label.setText(f"Voice recording error: {str(e)}")
            self.is_recording = False
            QTimer.singleShot(0, lambda: self.voice_button.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    padding: 8px 12px;
                    border: none;
                    border-radius: 4px;
                    font-size: 18px;
                }
            """))
    
    def closeEvent(self, event):
        if self.server_process:
            try:
                if platform.system() == "Windows":
                    # Use taskkill on Windows
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.server_process.pid)])
                else:
                    # Use SIGTERM on Unix
                    self.server_process.terminate()
                    self.server_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
            except Exception as e:
                print(f"Error shutting down server: {e}")
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = LyricsFinderApp()
    window.show()
    sys.exit(app.exec_())