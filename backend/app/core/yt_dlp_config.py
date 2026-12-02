import os
import tempfile
import yt_dlp
from typing import Optional, Dict, Any

def get_yt_dlp_options(cookies_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Get yt-dlp options with optional cookies file support.
    Falls back gracefully if cookies file doesn't exist.
    """
    base_options = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(tempfile.gettempdir(), "%(id)s.%(ext)s"),
        "noplaylist": True,
        "max_downloads": 1,
        "socket_timeout": 15,
        "retries": 3,
        "fragment_retries": 3,
        "quiet": True,
        "no_warnings": True,
    }
    
    if cookies_path:
        # Check if file exists
        if os.path.exists(cookies_path):
            base_options["cookies"] = cookies_path
        else:
            # Fallback: continue without cookies, just log warning
            print(f"Aviso: Arquivo de cookies '{cookies_path}' não encontrado. Continuando sem cookies.")
    
    return base_options