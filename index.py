"""Vercel entrypoint: reuses the request Handler from app.py."""
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import Handler  # noqa: E402


class handler(Handler, BaseHTTPRequestHandler):
    pass
