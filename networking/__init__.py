import time
from dataclasses import dataclass
from typing import Callable


@dataclass
class MessageData:
    sender: str
    type: str
    args: list
    time_sent: float = time.time()


def data_to_func(func_name):
    return ...  # convert string to function
