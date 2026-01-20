import socket
import threading
import time


class TCPServerEmulator:
    def __init__(self, host='127.0.0.1', port=19000, log_callback=None):
        self.host = host
        self.port = port
        self.server_socket = None
        self.client_socket = None
        self.is_running = False
        self.log_callback = log_callback  # Callback to display log in Tkinter interface, if desired

    def log(self, text, level="INFO"):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        full_text = f"[{timestamp}] [{level}] {text}"
        print(full_text)
        if self.log_callback:
            self.log_callback(full_text)
            
    def log_tcp(self, text):
        if self.update_tcp_traffic:
            self.update_tcp_traffic(text)
    
    def start(self):
        """Starts the TCP server in a separate thread."""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # Port reuse
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(1)
            self.server_socket.settimeout(1)  # Timeout on accept to allow stopping the server later

            self.is_running = True
            threading.Thread(target=self.accept_client, daemon=True).start()

            self.log(f"TCP Server listening on {self.host}:{self.port}")
        except Exception as e:
            self.log(f"Error starting TCP server: {e}", level="ERROR")

    def accept_client(self):
        """Accepts client connections continuously."""
        while self.is_running:
            try:
                client, addr = self.server_socket.accept()
                self.client_socket = client
                self.client_socket.settimeout(1)  # Timeout on read
                self.log(f"Client connected: {addr}")

                threading.Thread(target=self.handle_client, daemon=True).start()

            except socket.timeout:
                continue
            except Exception as e:
                self.log(f"[ERROR - Accept Client] {e}", level="ERROR")

    def handle_client(self):
        """Processes messages from the client and sends responses."""
        try:
            while self.is_running:
                try:
                    data = self.client_socket.recv(1024)
                    if not data:
                        self.log("Client disconnected.")
                        break

                    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                    message = data.decode(errors="ignore").strip()
                    self.log(f"[TCP RX] [{timestamp},{message}]")


                    # Generates a response based on the received content
                    response = self.generate_response(message)

                    self.client_socket.sendall(response.encode())
                    self.log(f"[TCP TX] [{timestamp},{response.strip()}]")

                except socket.timeout:
                    continue
                except Exception as e:
                    self.log(f"[ERROR - Handle Client] {e}", level="ERROR")
                    break

        finally:
            if self.client_socket:
                try:
                    self.client_socket.close()
                except:
                    pass
            self.client_socket = None

    def generate_response(self, message):
        """Generates a response based on the received command, simulating Hercules-like behavior."""
        if "S7" in message:
            return "T7\r\n"
        elif "S12" in message:
            return "T12\r\n"
        elif "PING" in message.upper():
            return "PONG\r\n"
        else:
            return "OK\r\n"

    def stop(self):
        """Stops the TCP server and closes the sockets."""
        self.is_running = False
        try:
            if self.client_socket:
                try:
                    self.client_socket.shutdown(socket.SHUT_RDWR)
                except:
                    pass
                self.client_socket.close()

            if self.server_socket:
                try:
                    self.server_socket.shutdown(socket.SHUT_RDWR)
                except:
                    pass
                self.server_socket.close()

            self.log("TCP Server stopped successfully.", level="INFO")

        except Exception as e:
            self.log(f"[ERROR - Stop Server] {e}", level="ERROR")
