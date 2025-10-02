import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext
from PIL import Image, ImageTk
import os
import serial.tools.list_ports
from src.controllers.main_controller import MainController
from src.server.dual_tcp_server import *
from src.services.tcp_command_sender import *


class Gui:
    def __init__(self, root):
        self.root = root
        self.root.title("factory_software")
        self.root.geometry("900x750")
        self.root.configure(bg="#f0f4f7")
        self.log_folder = os.path.join(os.getcwd(), "logs")  # pasta padrão

        self.status_labels = []

        # Controlador principal
        self.controller = MainController(
            update_status_callback=self.update_status,
            update_traffic_callback=self.update_serial_traffic,
            update_tcp_traffic_callback=self.update_tcp_traffic,
            update_progress_callback=self.update_progress,
            highlight_command_callback=self.highlight_current_command,
        )

        # Cria todos os widgets
        self.create_widgets()

        # Atualiza as portas COM
        self.update_com_ports()

        # Função de log
        self.append_log = self._append_to_log_widget

        # Inicia os servidores
        start_servers(log_callback=self.append_log)

    def create_widgets(self):
        # ---------- Estilos ----------
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TLabel", background="#f0f4f7", font=("Segoe UI", 10))
        style.configure("TCombobox", padding=5)
        style.configure("CurrentCommand.TLabel", background="#cfe2f3", font=("Segoe UI", 9, "bold"))

        # ---------- Painel lateral ----------
        side_frame = tk.Frame(self.root, bg="#004d61", width=220)
        side_frame.pack(side="left", fill="y")

        image = Image.open(os.path.join("assets", "_Cint_Logo_White.webp"))
        image = image.resize((180, 70))
        image_tk = ImageTk.PhotoImage(image)
        image_label = tk.Label(side_frame, image=image_tk, bg="#004d61")
        image_label.image = image_tk
        image_label.pack(pady=30)

        # ---------- Painel principal ----------
        main_frame = tk.Frame(self.root, bg="#f0f4f7")
        main_frame.pack(side="right", fill="both", expand=True)

        # ---------- Topo ----------
        top_frame = tk.Frame(main_frame, bg="#f0f4f7")
        top_frame.pack(pady=15, padx=25, fill="x")

        com_port_label = ttk.Label(top_frame, text="COM Port:")
        com_port_label.pack(side="left", padx=(0, 8))

        self.com_port_dropdown = ttk.Combobox(top_frame, state="readonly", width=14)
        self.com_port_dropdown.pack(side="left")
        self.com_port_dropdown.bind("<<ComboboxSelected>>", self.set_com_port)

        refresh_button = ttk.Button(top_frame, text="Refresh", command=self.update_com_ports)
        refresh_button.pack(side="left", padx=10)

        self.listen_button = ttk.Button(top_frame, text="Listen Mode")
        self.listen_button.pack(side="left", padx=10)

        self.stop_button = ttk.Button(top_frame, text="Stop", command=self.controller.stop_connection)
        self.stop_button.pack(side="left", padx=10)

        # ---------- Status e progresso ----------
        self.status_label = tk.Label(
            main_frame,
            text="Waiting for device connection...",
            bg="#cfe2f3",
            font=("Segoe UI", 11),
            anchor="center"
        )
        self.status_label.pack(pady=8, fill="x")

        self.progress_bar = ttk.Progressbar(
            main_frame, orient="horizontal", length=500, mode="determinate"
        )
        self.progress_bar.pack(pady=12)

        # ---------- Painéis Serial e TCP ----------
        panels_frame = tk.Frame(main_frame, bg="#f0f4f7")
        panels_frame.pack(padx=25, pady=8, fill="both", expand=True)

        # --- Serial ---
        serial_frame = tk.LabelFrame(panels_frame, text="Tráfego Serial")
        serial_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        self.serial_traffic_box = scrolledtext.ScrolledText(
            serial_frame, wrap=tk.WORD, height=20, font=("Courier New", 10),
            bg="#000000", fg="#10c219"
        )
        self.serial_traffic_box.pack(fill="both", expand=True, pady=4)

        # Campo e botão para enviar comando Serial
        serial_cmd_frame = tk.Frame(serial_frame, bg="#f0f4f7")
        serial_cmd_frame.pack(fill="x", pady=5)

        self.command_entry = ttk.Entry(serial_cmd_frame, width=40)
        self.command_entry.pack(side="left", padx=5)

        send_button = ttk.Button(
            serial_cmd_frame, text="Enviar Serial",
            command=lambda: self.controller.send_manual_command(self.command_entry.get())
        )
        send_button.pack(side="left", padx=5)

        # --- TCP ---
        tcp_frame = tk.LabelFrame(panels_frame, text="Tráfego TCP")
        tcp_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        self.tcp_traffic_box = scrolledtext.ScrolledText(
            tcp_frame, wrap=tk.WORD, height=20, font=("Courier New", 10),
            bg="#077bff", fg="#f0f4f7"
        )
        self.tcp_traffic_box.pack(fill="both", expand=True, pady=4)

        # Campo e botão para enviar comando TCP
        tcp_cmd_frame = tk.Frame(tcp_frame, bg="#f0f4f7")
        tcp_cmd_frame.pack(fill="x", pady=5)

        self.tcp_sender = TcpCommandSender(
            tcp_cmd_frame, send_callback=self._append_to_log_widget
        )

    # ---------- Funções auxiliares ----------
    def select_log_folder(self):
        folder = filedialog.askdirectory(title="Selecione a pasta de destino dos logs")
        if folder:
            self.controller.set_log_folder(folder)
            self.update_status(f"Pasta de logs definida: {folder}", "#005bc5")

    def set_log_folder(self, path):
        self.log_folder = path

    def set_com_port(self, event):
        port = self.com_port_dropdown.get()
        self.controller.set_com_port(port)
        self.listen_button.config(command=self.controller.start_listening)

    def update_com_ports(self):
        com_ports = list_ports()
        self.com_port_dropdown["values"] = com_ports
        if com_ports:
            self.com_port_dropdown.set(com_ports[0])
            self.controller.set_com_port(com_ports[0])
            self.listen_button.config(command=self.controller.start_listening)
        else:
            self.com_port_dropdown.set("")
            self.update_status("Nenhuma porta COM encontrada", "red")

    def update_status(self, msg, color):
        self.status_label.config(text=msg, fg=color)

    def update_serial_traffic(self, text):
        self.serial_traffic_box.insert(tk.END, text)
        self.serial_traffic_box.see(tk.END)

    def update_tcp_traffic(self, text):
        self.tcp_traffic_box.insert(tk.END, text)
        self.tcp_traffic_box.see(tk.END)

    def update_progress(self, value, maximum=None):
        if maximum is not None:
            self.progress_bar["maximum"] = maximum
        self.progress_bar["value"] = value

    def _append_to_log_widget(self, message):
        self.update_tcp_traffic(message + "\n")
        if hasattr(self.controller, "save_command_to_excel"):
            self.controller.save_command_to_excel(message)

    def update_hercules_area(self, text):
        self.hercules_box.insert(tk.END, text + "\n")
        self.hercules_box.see(tk.END)

    def highlight_current_command(self, index):
        for i, label in enumerate(self.status_labels):
            if i == index:
                label.configure(style="CurrentCommand.TLabel")
            else:
                label.configure(style="TLabel")


# ---------- Função para listar portas COM ----------
def list_ports():
    ports = serial.tools.list_ports.comports()
    return [port.device for port in ports]


# ---------- Inicialização ----------
if __name__ == "__main__":
    root = tk.Tk()
    gui = Gui(root)
    root.mainloop()
