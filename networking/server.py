import socket
from dataclasses import dataclass
import threading


@dataclass
class ConnectionManager:
    s: socket.socket
    IP: str
    PORT: int
    running: bool = True


def start_daemon_thread(func, args):
    thread = threading.Thread(target=func, args=args)
    thread.daemon = True
    thread.start()


def connection_listener(socket_manager: ConnectionManager):
    print("Started client listener thread")
    while socket_manager.running:
        socket_manager.s.listen(5)
        client = socket_manager.s.accept()
        print(f"Connected to client {client}")


def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    IP, PORT = "0.0.0.0", 5678

    if input("Use default connection settings? [Y/n]\n>").lower() != "y":
        IP = input("IP: ")
        PORT = int(input("PORT: "))

    socket_manager = ConnectionManager(s, IP, PORT)

    s.bind((IP, PORT))
    print(f"Socket bound to ({IP}, {PORT})")

    start_daemon_thread(connection_listener, [socket_manager])

    while socket_manager.running:
        command = input("> ").split()
        match command[0]:
            case "sendall":
                data = (''.join(command[1:])).encode()
                socket_manager.s.sendall(data)
                print("Sent!")
            case "exit":
                socket_manager.running = False


if __name__ == "__main__":
    main()
