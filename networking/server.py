import socket
from dataclasses import dataclass, field
import threading
import builtins
import random


@dataclass
class ConnectionManager:
    s: socket.socket
    IP: str
    PORT: int
    clients: list = field(default_factory=list)
    running: bool = True
    echo: bool = False
    get_input: bool = False
    current_client_id: int = 0


def start_daemon_thread(func, args):
    thread = threading.Thread(target=func, args=args)
    thread.daemon = True
    thread.start()


def connection_listener(socket_manager: ConnectionManager):
    print("Started client listener thread")
    while socket_manager.running:
        print("Listening...")
        socket_manager.s.listen(5)
        conn, addr = socket_manager.s.accept()
        socket_manager.clients.append(conn)
        print(f"Connected to client {conn}")
        conn.send(f"cvar id {socket_manager.current_client_id} int".encode())
        socket_manager.current_client_id += 1
        start_daemon_thread(recv_thread, [socket_manager, conn])
        send_to_all_clients(f"networking generate_terrain {random.randint(0, 1000)}".encode(), socket_manager)


def recv_thread(connection_manager, client: socket.socket):
    print(f"Started recv thread for client {client}")
    while connection_manager.running:
        try:
            data_raw = client.recv(1024)
            if data_raw:
                data = data_raw.decode()
                data_split = data.split()
                if data_split[0] == "svar":
                    var = data_split[1]
                    val = data_split[2]
                    val_mod = data_split[3]
                    connection_manager.__dict__[var] = getattr(builtins, val_mod)(val)
                    print(f"Set server var {var} to {val} using {val_mod}")
                    continue
                if connection_manager.echo:
                    # print(f"echoed {data_raw}")
                    send_to_all_clients(data_raw, connection_manager)
        except ConnectionResetError as e:
            print(f"Client connection lost {client}")
            print(e)
            connection_manager.clients.remove(client)
            break


def main(get_input=False):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    IP, PORT = "0.0.0.0", 5678

    # if input("Use default connection settings? [Y/n]\n>").lower() != "y":
    #     IP = input("IP: ")
    #     PORT = int(input("PORT: "))

    socket_manager = ConnectionManager(s, IP, PORT)
    socket_manager.get_input = get_input

    socket_manager.s.bind((IP, PORT))
    print(f"Socket bound to ({IP}, {PORT})")

    start_daemon_thread(connection_listener, [socket_manager])

    while socket_manager.running:
        if socket_manager.get_input:
            inpt = input("\n> ")
            n_inpt = inpt.replace("RAND", str(random.randint(0, 1000)))
            if n_inpt != inpt:
                print("replaced RAND with random number.")
                inpt = n_inpt
            command = inpt.split()
            match command[0]:
                case "sendall":
                    data = inpt[len(command[0]) + 1:].encode()
                    send_to_all_clients(data, socket_manager)
                    print("Sent!")
                case "netcmd":
                    data = ("networking " + inpt[len(command[0]) + 1:]).encode()
                    send_to_all_clients(data, socket_manager)
                    print("Sent!")
                case "svar":
                    var = command[1]
                    val = command[2]
                    val_mod = command[3]
                    socket_manager.__dict__[var] = getattr(builtins, val_mod)(val)
                    print(f"Set server var {var} to {val} using {val_mod}")
                case "send":
                    data = (inpt[len(command[0]) + len(command[1]) + 1:]).encode()
                    client = int(command[1])
                    socket_manager.clients[client].send(data)
                    print("Sent!")
                case "clients":
                    print(socket_manager.clients)
                case "explode":
                    data = f"networking explosion {command[1]} {command[2]} {command[3]}".encode()
                    send_to_all_clients(data, socket_manager)
                case "stop":
                    socket_manager.running = False
                case _:
                    print("Command not recognised")


def send_to_all_clients(data, socket_manager: ConnectionManager):
    start_daemon_thread(_send_to_all_clients, [data, socket_manager])


def _send_to_all_clients(data, socket_manager: ConnectionManager):
    for client in socket_manager.clients:
        try:
            client.send(data)
        except ConnectionResetError as e:
            print("Attempted to send data to an unconnected client. Removing from client list.")
            print(e)
            socket_manager.clients.remove(client)


if __name__ == "__main__":
    main(get_input=True)
