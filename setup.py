import os
import sys
import subprocess
import time

def check_python_version():
    """Check if Python version is 3.6+"""
    if sys.version_info < (3, 6):
        print("Error: Python 3.6 or higher is required.")
        sys.exit(1)

def setup_virtual_env():
    """Create and activate virtual environment"""
    print("Setting up virtual environment...")
    try:
        subprocess.run([sys.executable, "-m", "venv", "lyrics_env"], check=True)
        print("Virtual environment created successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error creating virtual environment: {e}")
        sys.exit(1)

def install_dependencies():
    """Install required dependencies"""
    print("Installing dependencies...")
    
    if os.name == 'nt':  # Windows
        pip_path = os.path.join("lyrics_env", "Scripts", "pip")
    else:  # Unix/Linux/Mac
        pip_path = os.path.join("lyrics_env", "bin", "pip")
    
    try:
        dependencies = [
            "django",
            "djangorestframework",
            "django-cors-headers",
            "requests",
            "SpeechRecognition",
            "PyAudio",
            "python-dotenv",
            "pyttsx3",
            "PyQt5",
            "PyQtWebEngine"
        ]
        
        for dep in dependencies:
            print(f"Installing {dep}...")
            subprocess.run([pip_path, "install", dep], check=True)
        
        print("All dependencies installed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        sys.exit(1)

def create_django_project():
    """Create Django project and app"""
    print("Creating Django project...")

    if os.name == 'nt':  # Windows
        python_path = os.path.join("lyrics_env", "Scripts", "python")
    else:  # Unix/Linux/Mac
        python_path = os.path.join("lyrics_env", "bin", "python")

    # Check if Django project already exists
    if os.path.exists("manage.py") or os.path.exists("lyrics_recognition"):
        print("Django project already exists. Skipping project creation.")
    else:
        try:
            subprocess.run([python_path, "-m", "django", "startproject", "lyrics_recognition", "."], check=True)
            print("Django project created successfully.")
        except subprocess.CalledProcessError as e:
            print(f"Error creating Django project: {e}")
            sys.exit(1)

    # Check if app already exists
    if os.path.exists("lyrics_app"):
        print("Django app 'lyrics_app' already exists. Skipping app creation.")
    else:
        try:
            subprocess.run([python_path, "manage.py", "startapp", "lyrics_app"], check=True)
            print("Django app 'lyrics_app' created successfully.")
        except subprocess.CalledProcessError as e:
            print(f"Error creating Django app: {e}")
            sys.exit(1)

def create_directory_structure():
    """Create directory structure for templates and static files"""
    print("Creating directory structure...")
    
    directories = [
        os.path.join("lyrics_app", "templates", "lyrics_app"),
        os.path.join("lyrics_app", "static", "lyrics_app", "js"),
        os.path.join("lyrics_app", "static", "lyrics_app", "css"),
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    print("Directory structure created successfully.")

def run_migrations():
    """Run Django migrations"""
    print("Running migrations...")

    if os.name == 'nt':  # Windows
        python_path = os.path.join("lyrics_env", "Scripts", "python")
    else:  # Unix/Linux/Mac
        python_path = os.path.join("lyrics_env", "bin", "python")

    try:
        subprocess.run([python_path, "manage.py", "makemigrations"], check=True)
        subprocess.run([python_path, "manage.py", "migrate"], check=True)
        print("Migrations completed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error running migrations: {e}")
        sys.exit(1)

def create_api_key_file():
    """Create .env file for API key"""
    print("Creating .env file...")

    env_content = """# Genius API Key
# Register at https://genius.com/api-clients to get your API key
GENIUS_API_KEY=your_api_key_here
"""

    with open(".env", "w") as f:
        f.write(env_content)

    print(".env file created. Please edit it to add your Genius API key.")

def main():
    """Main setup function"""
    print("===== Lyrics Finder App Setup =====")

    check_python_version()
    setup_virtual_env()
    install_dependencies()
    create_django_project()
    create_directory_structure()
    create_api_key_file()
    run_migrations()

    print("\nSetup completed successfully!")
    print("\nTo run the app:")
    if os.name == 'nt':
        print("1. Activate the virtual environment: .\\lyrics_env\\Scripts\\activate")
    else:
        print("1. Activate the virtual environment: source lyrics_env/bin/activate")
    print("2. Make sure to edit the .env file with your Genius API key")
    print("3. Run the desktop app: python desktop_app.py")
    print("\nEnjoy using the Lyrics Finder App!")

if __name__ == "__main__":
    main()
