import time


class Timer:
    def __init__(self, _cooldown: float):
        self._cooldown: float = _cooldown
        self._last_time = time.time()

    @property
    def ready(self):
        c_time = time.time()
        if c_time - self._last_time > self._cooldown:
            self._last_time = c_time
            return True
        return False
