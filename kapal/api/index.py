"""
Vercel Serverless Function Entry Point
"""
import os
import sys

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kapal.settings')

# Import Django WSGI application
from django.core.wsgi import get_wsgi_application
app = get_wsgi_application()
