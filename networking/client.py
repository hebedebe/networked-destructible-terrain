import socket
import sys
import threading
from multiprocessing import Process

import networking.server


class Client:
    def __init__(self, ip: str, port: int):
        self.IP = ip
        self.PORT = port
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._buffer = []

    @property
    def buffer(self):
        buffer = self._buffer.copy()
        self._buffer.clear()
        return buffer

    def connect(self):
        try:
            print("Connecting...")
            self.s.connect((self.IP, self.PORT))
            print("Connected!")
            self.encode_and_send("svar echo True bool")
            print("Enabled server echo")
        except ConnectionRefusedError as e:
            print("Connection failed.")
            print(e)
            print("Starting server process and reconnecting...")
            server_process = Process(target=networking.server.main)
            server_process.start()
            self.connect()
            # sys.exit()

    def encode_and_send(self, data):
        try:
            self.s.send(str(data).encode())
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
                self.recv_and_print()
            except ConnectionResetError as e:
                print("Connection closed.")
                print(e)
                sys.exit()

    def recv_and_print(self):
        data_raw = self.s.recv(1024)
        if data_raw:
            data = data_raw.decode()
            self._buffer.append(data)
            print(data)


if __name__ == "__main__":
    client = Client("192.168.20.120", 5678)
    client.connect()
    client.init_recv()
    while True:
        ...
        # client.recv_and_print()
