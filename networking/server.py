import socket
from dataclasses import dataclass, field
import threading


@dataclass
class ConnectionManager:
    s: socket.socket
    IP: str
    PORT: int
    clients: list = field(default_factory=list)
    running: bool = True


def start_daemon_thread(func, args):
    thread = threading.Thread(target=func, args=args)
    thread.daemon = True
    thread.start()


def connection_listener(socket_manager: ConnectionManager):
    print("Started client listener thread")
    while socket_manager.running:
        socket_manager.s.listen(5)
        conn, addr = socket_manager.s.accept()
        socket_manager.clients.append(conn)
        print(f"Connected to client {conn}")
        start_daemon_thread(recv_thread, [socket_manager, conn])


def recv_thread(connection_manager, client):
    print(f"Started recv thread for client {client}")
    while connection_manager.running:
        data_raw = client.recv(1024)
        if data_raw:
            data = data_raw.decode()
            print(data)
            send_to_all_clients(data.encode(), connection_manager)


def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    IP, PORT = "0.0.0.0", 5678

    if input("Use default connection settings? [Y/n]\n>").lower() != "y":
        IP = input("IP: ")
        PORT = int(input("PORT: "))

    socket_manager = ConnectionManager(s, IP, PORT)

    socket_manager.s.bind((IP, PORT))
    print(f"Socket bound to ({IP}, {PORT})")

    start_daemon_thread(connection_listener, [socket_manager])

    while socket_manager.running:
        inpt = input("\n> ")
        command = inpt.split()
        match command[0]:
            case "sendall":
                data = inpt[len(command[0]) + 1:].encode()
                send_to_all_clients(data, socket_manager)
                print("Sent!")
            case "clients":
                print(socket_manager.clients)
            case "explode":
                data = f"world_utils networked_explosion {command[1]} {command[2]} {command[3]}".encode()
                send_to_all_clients(data, socket_manager)
            case "stop":
                socket_manager.running = False


def send_to_all_clients(data, socket_manager: ConnectionManager):
    start_daemon_thread(_send_to_all_clients, [data, socket_manager])


def _send_to_all_clients(data, socket_manager: ConnectionManager):
    for client in socket_manager.clients:
        client.send(data)


if __name__ == "__main__":
    main()
