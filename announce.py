#!/usr/bin/env python3
"""
URFD-NG announcement service.
Plays announcement.wav on a module when it has been free.
"""
import asyncio
import json
import os
import time
import wave
import websockets

# --- Configuration ---
URL = os.environ.get("URFD_URL", "ws://127.0.0.1:10102/service")
TOKEN = os.environ.get("URFD_TOKEN", "")
SERVICE_NAME = "announce"
MODULE = os.environ.get("URFD_MODULE", "A")          # change or set env var
WAV_FILE = os.environ.get("WAV_FILE", "announcement.wav")
MIN_GAP = int(os.environ.get("MIN_GAP", "30"))       # minimum seconds between announcements
# ---------------------

class AnnounceService:
    def __init__(self):
        self.ws = None
        self.module_free = False
        self.last_played = 0
        self.pcm = self.load_wav(WAV_FILE)
        self.call_number = None

    def load_wav(self, path):
        if not os.path.exists(path):
            print(f"Warning: {path} not found. Create an 8 kHz mono 16-bit WAV.")
            return b""
        with wave.open(path, "rb") as wf:
            if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() != 8000:
                print(f"Warning: {path} should be 8000 Hz, mono, 16-bit. Results may be wrong.")
            return wf.readframes(wf.getnframes())

    async def send(self, obj):
        await self.ws.send(json.dumps(obj))

    async def play_announcement(self):
        if not self.pcm:
            print("No audio loaded")
            return
        if time.time() - self.last_played < MIN_GAP:
            return
        if not self.module_free:
            print("Module not free")
            return

        print(f"Starting announcement on module {MODULE}")
        ref = int(time.time())
        await self.send({"type": "announce_start", "ref": ref, "module": MODULE, "analog": False})

        # Wait briefly for announce_state
        await asyncio.sleep(0.3)

        # Stream in 20 ms chunks (160 samples = 320 bytes)
        chunk_size = 320
        call = self.call_number or 1
        for i in range(0, len(self.pcm), chunk_size):
            chunk = self.pcm[i:i+chunk_size]
            if len(chunk) < chunk_size:
                chunk += b"\x00" * (chunk_size - len(chunk))
            msg = call.to_bytes(4, "little") + chunk
            await self.ws.send(msg)
            await asyncio.sleep(0.02)   # real-time pacing

        await self.send({"type": "announce_end", "call": call})
        self.last_played = time.time()
        print("Announcement finished")

    async def run(self):
        if not TOKEN:
            print("Error: set URFD_TOKEN environment variable")
            return

        async with websockets.connect(URL) as ws:
            self.ws = ws
            # Login
            await self.send({
                "type": "hello",
                "version": 1,
                "service": SERVICE_NAME,
                "token": TOKEN
            })
            print("Logged in")

            while True:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
                except asyncio.TimeoutError:
                    if self.module_free:
                        await self.play_announcement()
                    continue

                if isinstance(raw, str):
                    msg = json.loads(raw)
                    t = msg.get("type")
                    if t == "module_free":
                        self.module_free = msg.get("free", False)
                        print(f"Module {msg.get('module')} free={self.module_free}")
                        if self.module_free:
                            await self.play_announcement()
                    elif t == "announce_state":
                        print(f"Announce state: {msg}")
                        if msg.get("state") == "up" and "call" in msg:
                            self.call_number = msg["call"]
                    elif t == "error":
                        print(f"Error: {msg}")
                # binary frames can be ignored for this simple version

if __name__ == "__main__":
    svc = AnnounceService()
    asyncio.run(svc.run())
