// lyrics_app/static/lyrics_app/js/app.js

document.addEventListener('DOMContentLoaded', function() {
    // Get CSRF token
    const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]').value;
    
    // DOM elements
    const searchInput = document.getElementById('search-input');
    const searchButton = document.getElementById('search-button');
    const voiceButton = document.getElementById('voice-button');
    const voiceStatus = document.getElementById('voice-status');
    const searchResults = document.getElementById('search-results');
    const lyricsDisplay = document.getElementById('lyrics-display');
    const lyricsContent = document.getElementById('lyrics-content');
    const backButton = document.getElementById('back-button');
    const saveFavoriteButton = document.getElementById('save-favorite');
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');
    const historyList = document.getElementById('history-list');
    const favoritesList = document.getElementById('favorites-list');
    
    // Current song data
    let currentSong = null;
    
    // Voice recognition
    let recognition = null;
    let isListening = false;
    
    // Check if browser supports speech recognition
    if ('webkitSpeechRecognition' in window) {
        recognition = new webkitSpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;
        
        recognition.onstart = function() {
            isListening = true;
            voiceButton.classList.add('active');
            voiceStatus.textContent = 'Listening...';
        };
        
        recognition.onresult = function(event) {
            const transcript = event.results[0][0].transcript;
            searchInput.value = transcript;
            voiceStatus.textContent = `Recognized: "${transcript}"`;
            
            // Automatically search after voice input
            searchLyrics(transcript);
        };
        
        recognition.onerror = function(event) {
            console.error('Speech recognition error', event.error);
            voiceStatus.textContent = `Error: ${event.error}`;
            stopListening();
        };
        
        recognition.onend = function() {
            stopListening();
        };
    } else {
        voiceButton.style.display = 'none';
        voiceStatus.textContent = 'Voice recognition not supported in this browser';
    }
    
    // Event listeners
    searchButton.addEventListener('click', () => {
        const query = searchInput.value.trim();
        if (query) {
            searchLyrics(query);
        }
    });
    
    searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            const query = searchInput.value.trim();
            if (query) {
                searchLyrics(query);
            }
        }
    });
    
    voiceButton.addEventListener('click', toggleVoiceRecognition);
    
    backButton.addEventListener('click', showResults);
    
    saveFavoriteButton.addEventListener('click', saveFavorite);
    
    // Tab switching
    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            // Remove active class from all buttons and contents
            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabContents.forEach(content => content.classList.remove('active'));
            
            // Add active class to clicked button and corresponding content
            button.classList.add('active');
            const tabName = button.getAttribute('data-tab');
            document.getElementById(`${tabName}-tab`).classList.add('active');
            
            // Load tab data if needed
            if (tabName === 'history') {
                loadSearchHistory();
            } else if (tabName === 'favorites') {
                loadFavorites();
            }
        });
    });
    
    // Functions
    function toggleVoiceRecognition() {
        if (!recognition) return;
        
        if (isListening) {
            stopListening();
        } else {
            recognition.start();
        }
    }
    
    function stopListening() {
        if (!recognition) return;
        
        isListening = false;
        voiceButton.classList.remove('active');
        voiceStatus.textContent = 'Microphone off';
        
        if (recognition) {
            try {
                recognition.stop();
            } catch (e) {
                // Ignore errors when stopping recognition
            }
        }
    }
    
    function searchLyrics(query) {
        searchResults.innerHTML = '<p>Searching...</p>';
        
        fetch('/api/search/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrftoken
            },
            body: JSON.stringify({ query: query })
        })
        .then(response => response.json())
        .then(data => {
            displaySearchResults(data.results);
        })
        .catch(error => {
            console.error('Error searching lyrics:', error);
            searchResults.innerHTML = '<p>Error searching. Please try again.</p>';
        });
    }
    
    function displaySearchResults(results) {
        if (!results || results.length === 0) {
            searchResults.innerHTML = '<p>No results found. Try a different search.</p>';
            return;
        }
        
        let html = '';
        results.forEach(result => {
            const song = result.result;
            html += `
                <div class="song-item" data-id="${song.id}">
                    <div class="song-title">${song.title}</div>
                    <div class="song-artist">by ${song.primary_artist.name}</div>
                    <button class="view-lyrics-button">View Lyrics</button>
                </div>
            `;
        });
        
        searchResults.innerHTML = html;
        
        // Add event listeners to song items
        document.querySelectorAll('.view-lyrics-button').forEach(button => {
            button.addEventListener('click', function(e) {
                e.stopPropagation();
                const songItem = this.closest('.song-item');
                const songId = songItem.getAttribute('data-id');
                getLyrics(songId);
                
                // Store current song for favorite saving
                currentSong = {
                    id: songId,
                    title: songItem.querySelector('.song-title').textContent,
                    artist: songItem.querySelector('.song-artist').textContent.replace('by ', '')
                };
            });
        });
    }
    
    function getLyrics(songId) {
        lyricsContent.innerHTML = 'Loading lyrics...';
        lyricsDisplay.classList.remove('hidden');
        searchResults.classList.add('hidden');
        saveFavoriteButton.classList.remove('hidden');
        
        fetch(`/api/lyrics/${songId}/`)
            .then(response => response.json())
            .then(data => {
                lyricsContent.innerHTML = formatLyrics(data.lyrics);
            })
            .catch(error => {
                console.error('Error getting lyrics:', error);
                lyricsContent.innerHTML = 'Error loading lyrics. Please try again.';
            });
    }
    
    function formatLyrics(lyrics) {
        // Simple formatting for lyrics
        return lyrics.replace(/\n/g, '<br>');
    }
    
    function showResults() {
        lyricsDisplay.classList.add('hidden');
        searchResults.classList.remove('hidden');
        saveFavoriteButton.classList.add('hidden');
    }
    
    function saveFavorite() {
        if (!currentSong) return;
        
        const lyricsSnippet = lyricsContent.innerText.substring(0, 300) + '...';
        
        fetch('/api/favorite/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrftoken
            },
            body: JSON.stringify({
                song_title: currentSong.title,
                artist: currentSong.artist,
                lyrics_snippet: lyricsSnippet
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Added to favorites!');
            } else {
                alert('Error saving favorite');
            }
        })
        .catch(error => {
            console.error('Error saving favorite:', error);
            alert('Error saving favorite');
        });
    }
    
    function loadSearchHistory() {
        fetch('/api/history/')
            .then(response => response.json())
            .then(data => {
                displaySearchHistory(data.history);
            })
            .catch(error => {
                console.error('Error loading search history:', error);
                historyList.innerHTML = '<li>Error loading history</li>';
            });
    }
    
    function displaySearchHistory(history) {
        if (!history || history.length === 0) {
            historyList.innerHTML = '<li>No search history yet</li>';
            return;
        }
        
        let html = '';
        history.forEach(item => {
            const date = new Date(item.timestamp);
            const formattedDate = date.toLocaleString();
            html += `
                <li data-query="${item.query}">
                    <strong>${item.query}</strong>
                    <span class="history-time">${formattedDate}</span>
                </li>
            `;
        });
        
        historyList.innerHTML = html;
        
        // Add event listeners to history items
        document.querySelectorAll('#history-list li').forEach(item => {
            item.addEventListener('click', function() {
                const query = this.getAttribute('data-query');
                searchInput.value = query;
                searchLyrics(query);
                
                // Switch to results tab
                document.querySelector('.tab-button[data-tab="results"]').click();
            });
        });
    }
    
    function loadFavorites() {
        fetch('/api/favorites/')
            .then(response => response.json())
            .then(data => {
                displayFavorites(data.favorites);
            })
            .catch(error => {
                console.error('Error loading favorites:', error);
                favoritesList.innerHTML = '<p>Error loading favorites</p>';
            });
    }
    
    function displayFavorites(favorites) {
        if (!favorites || favorites.length === 0) {
            favoritesList.innerHTML = '<p>No favorites saved yet</p>';
            return;
        }
        
        let html = '';
        favorites.forEach(favorite => {
            const date = new Date(favorite.timestamp);
            const formattedDate = date.toLocaleString();
            html += `
                <div class="favorite-item">
                    <div class="song-title">${favorite.song_title}</div>
                    <div class="song-artist">by ${favorite.artist}</div>
                    <div class="favorite-date">Saved on ${formattedDate}</div>
                    <div class="lyrics-snippet">${favorite.lyrics_snippet}</div>
                </div>
            `;
        });
        
        favoritesList.innerHTML = html;
    }
    
    // Initialize the app
    function init() {
        // Start with the results tab active
        document.querySelector('.tab-button[data-tab="results"]').click();
    }
    
    init();
});