from src.server.tcp_server import TCPServerEmulator
from src.services.services import SerialConnection
from src.models.models import CommandManager
from datetime import datetime
import pandas as pd
import os
import threading
import time
import serial.tools.list_ports
from src.server.dual_tcp_server import *
import openpyxl
import re


class MainController:
    def __init__(
        self,
        update_status_callback=None,
        update_traffic_callback=None,
        update_tcp_traffic_callback=None,     # callback for TCP traffic
        update_progress_callback=None,
        highlight_command_callback=None,
        
    ):
        self.serial_connection = None
        self.command_manager = CommandManager()
        self.folder_selected = None
        self.log_folder = None  # New variable to save log folder path
        self.selected_port = None
        self.stop_signal = False
        self.excel_file_path = None
        self.excel_data = []

        # GUI Callbacks
        self.update_status = update_status_callback
        self.update_traffic = update_traffic_callback          # Serial traffic
        self.update_tcp_traffic = update_tcp_traffic_callback  # TCP traffic
        self.update_progress = update_progress_callback
        self.highlight_command_callback = highlight_command_callback

        from src.server.dual_tcp_server import start_servers
        self.tcp_server = None
        self.reading_thread = None

    def set_com_port(self, port):
        self.selected_port = port
        self.update_status(f"Selected port: {self.selected_port}", "#005bc5")

    def is_port_available(self, port_name):
        ports = [port.device for port in serial.tools.list_ports.comports()]
        return port_name in ports

    def set_command_file(self, file_path):
        self.folder_selected = os.path.dirname(file_path)
        try:
            self.command_manager.load_commands(file_path)
            self.update_status("Command file loaded successfully!", "#4CAF50")
        except Exception as e:
            self.update_status(f"Error loading commands: {e}", "#f44336")
            print(f"[ERROR] {e}")

    def set_log_folder(self, folder_path):
        self.log_folder = folder_path
        if self.update_status:
            self.update_status(f"Selected folder: {folder_path}", "#005bc5")

    def get_log_path(self, filename):
        if not self.log_folder:
            os.makedirs("logs", exist_ok=True)
            return os.path.join("logs", filename)
        return os.path.join(self.log_folder, filename)

    def start_connection(self):
        if not self.selected_port:
            self.update_status("[ERROR] No COM port selected.", "#f44336")
            return

        if not self.is_port_available(self.selected_port):
            self.update_status(f"[ERROR] Port {self.selected_port} not available on the system.", "#f44336")
            return

        if self.serial_connection is not None:
            try:
                self.serial_connection.close()
                print(f"[INFO] Port {self.selected_port} closed successfully before new connection.")
            except Exception as e:
                print(f"[ERROR] Error closing previous port: {e}")

        try:
            print(f"[DEBUG] Trying to open port: {self.selected_port}")
            self.serial_connection = SerialConnection(
                port=self.selected_port,
                hercules_callback=self.update_hercules_area
            )
            self.serial_connection.start_hercules_mode()
            self.update_status(f"[OK] Connected to port {self.selected_port}", "#4CAF50")
        except Exception as e:
            self.update_status(f"[ERROR] Failed to connect to port {self.selected_port}: {e}", "#f44336")
            print(f"[ERROR] {e}")

    def start_listening(self):
        if not self.selected_port:
            self.update_status("No COM port selected.", "#f44336")
            return

        if not self.serial_connection:
            self.serial_connection = SerialConnection(port=self.selected_port)

        from src.server.dual_tcp_server import start_servers
        start_servers(log_callback=self.update_tcp_traffic)

        self.send_commands_before_listening()
        self.serial_connection.send_command("tcOpMode=1")

        self.update_status("Listening to serial data...", "#4CAF50")
        self.start_reading_serial()

    def send_commands_before_listening(self):
        config_commands = [

            # "tcSetSN=202527000006",
            # "tcSetAPN=m2m.arqia.br",
            # "tcSetAPNUserName=arqia",
            # "tcSetAPNPWD=arqia", 
                       
            "tcSetTcpServer=201.13.62.141,19000",
            "tcSetIgnitionDetPeriod=5",           
            "tcSetReportPeriodNotInTrip=300",
            "tcSetLogLevel=4",
                             
        ]

        total_cmds = len(config_commands)
        self.update_status("Sending configuration commands...", "#4CAF50")
        if self.update_progress:
            self.update_progress(0, total_cmds)

        for idx, cmd in enumerate(config_commands):
            if self.stop_signal:
                break

            if self.highlight_command_callback:
                self.highlight_command_callback(idx)

            print(f"[CONFIG] Sending {idx + 1}/{total_cmds}: {cmd}")
            response = self.serial_connection.send_command(cmd)

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_entry = f"[{timestamp}] [TO DEVICE] [{cmd}]\n[{timestamp}] [FROM DEVICE] [{response}]\n\n"
            self.update_traffic(log_entry)
            self.save_serial_log_to_txt(log_entry)
            self.save_command_to_excel(log_entry)

            if self.update_progress:
                self.update_progress(idx + 1)

    def send_manual_command(self, cmd: str):
        """
        Sends a manually entered command to the device via the serial port.
        """
        if not self.serial_connection:
            self.update_status("[ERROR] No active serial connection.", "#f44336")
            return

        try:
            # Send to device
            response = self.serial_connection.send_command(cmd)

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_entry = (
                f"[{timestamp}] [TO DEVICE] [{cmd}]\n"
                f"[{timestamp}] [FROM DEVICE] [{response}]\n\n"
            )

            # Update serial traffic area
            if self.update_traffic:
                self.update_traffic(log_entry)

            # Save logs
            self.save_serial_log_to_txt(log_entry)
            self.save_command_to_excel(log_entry)

            self.update_status(f"Command sent: {cmd}", "#4CAF50")

        except Exception as e:
            self.update_status(f"[ERROR] Failed to send command: {e}", "#f44336")
            print(f"[ERROR - send_manual_command] {e}")

    
    def start_reading_serial(self):
        if self.reading_thread and self.reading_thread.is_alive():
            return

        self.stop_signal = False
        self.reading_thread = threading.Thread(target=self.listen_serial_data, daemon=True)
        self.reading_thread.start()

    def listen_serial_data(self):
        while not self.stop_signal:
            if self.serial_connection and self.serial_connection.ser.in_waiting > 0:
                try:
                    line = self.serial_connection.ser.readline().decode(errors="ignore").strip()
                    if line:
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        log_entry = f"[{timestamp}] [FROM DEVICE] [{line}]\n"
                        self.update_traffic(log_entry)
                        print(log_entry)
                        self.save_serial_log_to_txt(log_entry)
                        self.save_command_to_excel(log_entry)
                except Exception as e:
                    print(f"[ERROR - listen_serial_data] {e}")
            time.sleep(0.05)

    def update_hercules_area(self, text):
        if self.update_traffic:
            self.update_traffic(text)

    def save_serial_log_to_txt(self, text):
        if not self.log_folder:
            os.makedirs("logs", exist_ok=True)
            self.log_folder = "logs"

        os.makedirs(self.log_folder, exist_ok=True)
        log_path = os.path.join(self.log_folder, "serial_traffic_log.txt")

        with open(log_path, "a", encoding="utf-8") as f:
            f.write(text)

    def save_command_to_excel(self, log_message):
        try:
            # Ex: "[FROM DEVICE] [2025-07-17 14:15:41,T21,1,...]"
            pattern = r"\[(FROM DEVICE|TO DEVICE|FROM CONTROL)\]\s+\[(.*?)\]"
            match = re.search(pattern, log_message)

            if match:
                origin = match.group(1)
                content = match.group(2)

                # if it is a command Txx or Sxx
                if content.startswith("T") or content.startswith("S") or ",T" in content or ",S" in content:
                    timestamp_raw = content.split(",")[0]

                    # Check if the timestamp seems valid (AAAA-MM-DD HH:MM:SS)
                    if re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", timestamp_raw):
                        timestamp_formatted = timestamp_raw.split(" ")[1]  # Só a hora
                    else:
                        timestamp_formatted = datetime.now().strftime("%H:%M:%S")

                    self.excel_data.append({
                        "Timestamp": timestamp_formatted,
                        "Origin": origin,
                        "Command": content
                    })

                    self._export_to_excel()

        except Exception as e:
            print(f"Error saving to Excel: {e}")

    def _export_to_excel(self):
        df = pd.DataFrame(self.excel_data)

        # Create the folder if it doesn't exist
        if not os.path.exists("logs"):
            os.makedirs("logs")

        if not self.excel_file_path:
            today = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            self.excel_file_path = f"logs/traffic_T_S_{today}.xlsx"

        df.to_excel(self.excel_file_path, index=False)

    def stop_connection(self):
        self.stop_signal = True
        if self.serial_connection:
            try:
                self.serial_connection.close()
            except Exception as e:
                print(f"[ERROR] Error closing serial connection: {e}")
        if self.tcp_server:
            self.tcp_server.stop()
        self.update_status("Connection stopped!", "#f44336")
