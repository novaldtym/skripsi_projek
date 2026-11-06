"""
=============================================================================
CLOUDFLARE / NGROK TUNNEL ADAPTER (PERMANENT STATIC DOMAIN)
Modul ini bertindak sebagai jembatan cerdas yang mengalihkan tunnel ke
Ngrok Static Domain (https://refinish-deduce-feline.ngrok-free.dev)
bebas rate-limit dan tidak pernah ganti domain.
=============================================================================
"""

import os
import atexit
from Ngrok_Tunnel import (
    start_ngrok_tunnel,
    get_public_url as ngrok_get_public_url,
    is_tunnel_alive as ngrok_is_tunnel_alive,
    cleanup_tunnel as ngrok_cleanup_tunnel,
    kill_existing_ngrok
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
URL_FILE = os.path.join(BASE_DIR, "public_url.txt")

def is_tunnel_alive():
    return ngrok_is_tunnel_alive()

def cleanup_tunnel():
    ngrok_cleanup_tunnel()

def kill_existing_cloudflared():
    kill_existing_ngrok()

def start_cloudflare_tunnel(port=5000, wait_seconds=6):
    """
    Menjalankan tunnel (menggunakan Ngrok Static Domain bergaransi tanpa rate-limit)
    """
    return start_ngrok_tunnel(port=port, wait_seconds=wait_seconds)

def get_public_url():
    return ngrok_get_public_url()

atexit.register(cleanup_tunnel)
