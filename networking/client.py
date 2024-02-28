import socket
import threading


class Client:
    def __init__(self, ip: str, port: int):
        self.IP = ip
        self.PORT = port
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def connect(self):
        self.s.connect((self.IP, self.PORT))
        print("Connected!")
        self.s.send(b"Connected!")

    def init_recv(self):
        thread = threading.Thread(target=self.recv_thread)
        thread.daemon = True
        thread.start()

    def recv_thread(self):
        while True:
            self.recv_and_print()

    def recv_and_print(self):
        data = self.s.recv(1024).decode()
        print(data)


if __name__ == "__main__":
    client = Client("127.0.0.1", 5678)
    client.connect()
    # client.init_recv()
    while True:
        client.recv_and_print()