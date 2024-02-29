import socket
import threading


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
        self.s.connect((self.IP, self.PORT))
        print("Connected!")
        # self.s.send(b"Connected!")

    def encode_and_send(self, data):
        self.s.send(str(data).encode())

    def init_recv(self):
        thread = threading.Thread(target=self.recv_thread)
        thread.daemon = True
        thread.start()

    def recv_thread(self):
        while True:
            self.recv_and_print()

    def recv_and_print(self):
        data_raw = self.s.recv(1024)
        if data_raw:
            data = data_raw.decode()
            self._buffer.append(data)
            print(data)


if __name__ == "__main__":
    client = Client("127.0.0.1", 5678)
    client.connect()
    client.init_recv()
    while True:
        ...
        # client.recv_and_print()
