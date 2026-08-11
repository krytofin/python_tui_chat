import argparse
import socket
import threading


def make_client_thread(clientsocket, clients, clients_lock):
    thread = threading.Thread(target=handle_client, args=(clientsocket, clients, clients_lock))
    thread.daemon = True 
    return thread

def handle_client(clientsocket, clients:list, clients_lock):
    print(f"[{threading.current_thread().name}] New connection established.")
    try:
        while True:
            data = clientsocket.recv(1024)
            if not data:
                break 
            with clients_lock:
                for client in clients:
                    # if client != clientsocket:
                    client.send(data)
            
    except ConnectionError:
        print(f"[{threading.current_thread().name}] Connection lost abruptly.")
    finally:
        clientsocket.close()
        with clients_lock:
            clients.remove(clientsocket)
        print(f"[{threading.current_thread().name}] Connection closed.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('port', help="port for server (default is 8888)", default=8888, type=int)
    port = parser.parse_args().port

    socket_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    socket_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    socket_server.bind(('', port))
    socket_server.listen(5)
    print('starting server')
    clients = []
    clients_lock = threading.Lock()
    try:
        while True:
            (clientsocket, address) = socket_server.accept()

            with clients_lock:
                clients.append(clientsocket)
            ct = make_client_thread(clientsocket, clients, clients_lock)
            ct.start()

    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        with clients_lock:
            for client in clients:
                client.close()
        socket_server.close()
        print("Server was closed safely.")

if __name__ == '__main__':
    main()
