import socket
import threading
import time
import re
import serial


class SerialConnection:
    def __init__(self, port, baudrate=115200, timeout=1, hercules_callback=None):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = serial.Serial(port, baudrate, timeout=timeout)
        self.listening = False
        self.hercules_callback = hercules_callback  # Atualiza a GUI com o tráfego serial

    def start_hercules_mode(self):
        self.listening = True
        thread = threading.Thread(target=self.hercules_listen_loop, daemon=True)
        thread.start()

    def stop_hercules_mode(self):
        self.listening = False

    def hercules_listen_loop(self):
        while self.listening:
            if self.ser.in_waiting > 0:
                line = self.ser.readline().decode(errors="ignore").strip()
                if line:
                    if self.hercules_callback:
                        self.hercules_callback(f"[RX] {line}")

                    # Simula resposta automática para comandos tipo S7, S12, etc.
                    match = re.search(r"S(\d+)", line)
                    if match:
                        number = match.group(1)
                        response = f"T{number}\r\n"
                        self.ser.write(response.encode())
                        if self.hercules_callback:
                            self.hercules_callback(f"[TX] {response.strip()}")
            time.sleep(0.1)

    def send_command(self, command, timeout=3):
        if self.ser and self.ser.is_open:
            self.ser.reset_input_buffer()
            full_command = command + "\r\n"
            self.ser.write(full_command.encode())
            print(f"[CMD SENT] {command}")

            end_time = time.time() + timeout
            response = ""
            while time.time() < end_time:
                if self.ser.in_waiting > 0:
                    line = self.ser.readline().decode(errors="ignore").strip()
                    if line:
                        response += line + "\n"
                        if line.lower() in ["ok", "error", "success", "fail", "failed", "executed"]:
                            break
                else:
                    time.sleep(0.05)
            return response.strip()
        else:
            print("[ERROR] Serial port not open.")
            return ""

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()


class TCPServerEmulator:
    def __init__(self, host='0.0.0.0', port=19000, log_callback=None):
        self.host = host
        self.port = port
        self.server_socket = None
        self.client_socket = None
        self.is_running = False
        self.log_callback = log_callback  # Para mostrar o tráfego TCP na GUI

    def start(self):
        self.is_running = True
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(1)
        threading.Thread(target=self.accept_client, daemon=True).start()
        self.log(f"[TCP SERVER] Listening on {self.host}:{self.port}...")
        self.server_socket.settimeout(1)  # 1 segundo, ajustável

    def accept_client(self):
        while self.is_running:
            try:
                client, addr = self.server_socket.accept()
                self.client_socket = client
                self.log(f"[TCP SERVER] Cliente conectado: {addr}")

                # Depois de aceitar, começa a escutar o cliente
                threading.Thread(target=self.handle_client, daemon=True).start()

            except socket.timeout:
                continue
            except Exception as e:
                self.log(f"[ERROR - TCP accept] {e}")



    def handle_client(self):
        if not self.client_socket:
            return

        self.client_socket.settimeout(1)

        try:
            while self.is_running:
                try:
                    data = self.client_socket.recv(1024)
                    if not data:
                        break

                    message = data.decode(errors="ignore").strip()
                    self.log(f"[TCP RX] {message}")

                    # Exemplo de resposta genérica
                    response = f"Server received: {message}\r\n"
                    self.client_socket.sendall(response.encode())
                    self.log(f"[TCP TX] {response.strip()}")

                except socket.timeout:
                    continue
                except Exception as e:
                    self.log(f"[ERROR - TCP handle] {e}")
                    break

        finally:
            self.log("[TCP SERVER] Client disconnected.")
            try:
                self.client_socket.close()
            except:
                pass
            self.client_socket = None

    def stop(self):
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
            self.log("[TCP SERVER] Server stopped.")
        except Exception as e:
            self.log(f"[ERROR - TCP stop] {e}")


    def log(self, text):
        print(text)
        if self.log_callback:
            self.log_callback(text)
