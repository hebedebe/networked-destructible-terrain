import socket
import sys
import threading
import time
from multiprocessing import Process
import builtins

import networking.server as server


class Client:
    def __init__(self, ip: str, port: int):
        self.IP = ip
        self.PORT = port
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._buffer = []
        self.id = 0
        self.recv_amount = 128  # 128 bytes = 128 characters
        self.gamedata = None

    @property
    def buffer(self):
        buffer = self._buffer.copy()
        self._buffer.clear()
        return buffer

    def connect(self):
        try:
            print(f"Connecting to server... ({self.IP}:{self.PORT})")
            self.s.connect((self.IP, self.PORT))
            print("Connected!")
            self.encode_and_send("svar echo True bool")
            print("Enabled server echo")
            # time.sleep(0.1)
            # self.gamedata.player.spawn(self.gamedata)
        except ConnectionRefusedError or TimeoutError as e:
            print("Connection failed.")
            print(e)
            print("Starting server process and reconnecting...")
            server_process = Process(target=server.main)
            server_process.daemon = True
            server_process.start()
            self.connect()
            # sys.exit()

    def encode_and_send(self, data):
        try:
            data = data + (" " * (self.recv_amount - len(data)))  # make sure the data fills the buffer (prevents errors when multiple packets are sent too quickly)
            encoded_data = str(data).encode()
            self.s.send(encoded_data)
        except ConnectionResetError as e:
            print("Attempted to send data while connection was closed.")
            print(e)
            sys.exit()

    def init_recv(self):
        thread = threading.Thread(target=self.recv_thread)
        thread.daemon = True
        thread.start()

    def recv_thread(self):
        while True:
            try:
                self.buffer_recv()
            except ConnectionResetError as e:
                print("Connection closed.")
                print(e)
                sys.exit()

    def buffer_recv(self):
        data_raw = self.s.recv(self.recv_amount)
        if data_raw:
            data = data_raw.decode()
            data_split = data.split()
            if data_split[0] == "cvar":
                var = data_split[1]
                val = data_split[2]
                val_mod = data_split[3]
                self.__dict__[var] = getattr(builtins, val_mod)(val)
                print(f"Set client var {var} to {val} using {val_mod}")
                return
            self._buffer.append(data)


if __name__ == "__main__":
    client = Client("192.168.20.120", 5678)
    client.connect()
    client.init_recv()
    while True:
        ...
        # client.recv_and_print()
