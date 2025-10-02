import socket
import tkinter as tk
from tkinter import ttk
import threading

class TcpCommandSender:
    def __init__(self, master, send_callback=None):
        self.master = master
        self.send_callback = send_callback

        self.entry = tk.Entry(master, font=("Courier New", 10), width=50)
        self.entry.pack(pady=5)

        self.send_button = ttk.Button(master, text="Enviar TCP", command=self.send_command)
        self.send_button.pack(pady=5)

        self.target_ip = "127.0.0.1"
        self.target_port = 6000


    def send_command(self):
        command = self.entry.get().strip()
        if command:
            threading.Thread(target=self._send_tcp_command_thread, args=(command,), daemon=True).start()

    def _send_tcp_command_thread(self, command):
        try:
            target_ip = "127.0.0.1"   # Altere para o IP correto, se for diferente
            target_port = 6000        # Altere para a porta correta (ex: porta de controle)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((target_ip, target_port))
                s.sendall((command + "\r\n").encode('utf-8'))  # Inclui terminador, se necessário
                response = s.recv(1024).decode('utf-8')

            self.send_callback(f"[TO TCP DEVICE] {command}")
            self.send_callback(f"[FROM TCP DEVICE] {response}")
        except Exception as e:
            self.send_callback(f"[TCP ERROR] {e}")


    def get_timestamp(self):
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
