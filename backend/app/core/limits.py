"""Process-local admission limits for the single-worker web service."""
from hashlib import sha256
from threading import Lock
from time import monotonic

from fastapi import HTTPException


class MinuteLimits:
    def __init__(self):
        self.lock = Lock()
        self.counts = {}
        self.window = -1

    def check(self, group, identity, maximum):
        now = int(monotonic())
        key = (group, sha256(str(identity).encode()).digest())
        with self.lock:
            if self.window != now // 60:
                self.counts.clear()
                self.window = now // 60
            count = self.counts.get(key, 0)
            if count >= maximum or (count == 0 and len(self.counts) >= 16000):
                raise HTTPException(429, "Too many requests. Please try again shortly.",
                                    headers={"Retry-After": str(60 - now % 60)})
            self.counts[key] = count + 1


limits = MinuteLimits()
