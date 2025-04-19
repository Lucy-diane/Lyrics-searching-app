

import speech_recognition as sr
import pyttsx3
import threading
import queue

class VoiceAssistant:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.engine = pyttsx3.init()
        self.command_queue = queue.Queue()
        self.listening = False
    
    def speak(self, text):
        """Convert text to speech"""
        def speak_thread():
            self.engine.say(text)
            self.engine.runAndWait()
        
        # Run in a separate thread to avoid blocking
        thread = threading.Thread(target=speak_thread)
        thread.daemon = True
        thread.start()
    
    def listen(self):
        """Listen for voice commands"""
        self.listening = True
        
        def listen_thread():
            while self.listening:
                try:
                    with sr.Microphone() as source:
                        self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                        print("Listening...")
                        audio = self.recognizer.listen(source)
                        
                        try:
                            text = self.recognizer.recognize_google(audio)
                            print(f"Recognized: {text}")
                            self.command_queue.put(text)
                        except sr.UnknownValueError:
                            print("Could not understand audio")
                        except sr.RequestError as e:
                            print(f"Could not request results; {e}")
                except Exception as e:
                    print(f"Error in voice recognition: {e}")
        
        # Run in a separate thread to avoid blocking
        thread = threading.Thread(target=listen_thread)
        thread.daemon = True
        thread.start()
    
    def stop_listening(self):
        """Stop listening for commands"""
        self.listening = False
    
    def get_command(self):
        """Get the next command from the queue if available"""
        try:
            return self.command_queue.get_nowait()
        except queue.Empty:
            return None