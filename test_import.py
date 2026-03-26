import sys
import os

print(f"Python Version: {sys.version}")
print(f"Current Directory: {os.getcwd()}")
print(f"Executable: {sys.executable}")

try:
    from transformers import pipeline
    print("SUCCESS: transformers.pipeline imported")
except ImportError as e:
    print(f"FAILURE: transformers.pipeline import failed: {e}")

try:
    # Add current dir to path to import RagApp
    sys.path.append(os.getcwd())
    import django
    from django.conf import settings
    
    # Configure minimal django settings if not already configured
    if not settings.configured:
        settings.configure(
            INSTALLED_APPS=['RagApp'],
            DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': 'db.sqlite3'}},
        )
        django.setup()
    
    from RagApp import views
    print("SUCCESS: RagApp.views imported")
except ImportError as e:
    print(f"FAILURE: RagApp.views import failed: {e}")
except Exception as e:
    print(f"FAILURE: Error during RagApp.views import: {e}")
