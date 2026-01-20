import socket
import threading
import time
import openpyxl
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

DEVICE_PORT = 19000
CONTROL_PORT = 6000

device_connections = {}
control_connections = []
shutdown_requested = False

# Start of worksheet
wb = Workbook()
ws = wb.active
ws.title = "Logs TCP"

# Headers
ws.append(["Timestamp", "Origin", "Type", "Message"])

# Lock for safe writing to the spreadsheet
excel_lock = threading.Lock()


def save_to_excel(timestamp, origin, type, message):
    with excel_lock:
        ws.append([timestamp, origin, type, message])
        wb.save("log_tcp.xlsx")


def forward_to_control(message):
    for conn in control_connections:
        try:
            conn.sendall(message.encode())
        except:
            pass


def forward_to_devices(message):
    for conn in device_connections.values():
        try:
            conn.sendall(message.encode())
        except:
            pass


def handle_device_connection(conn, addr, log_callback=None):
    device_id = f"{addr[0]}:{addr[1]}"
    device_connections[device_id] = conn
    conn.settimeout(300.0)
    connected = False

    try:
        while not shutdown_requested:
            try:
                data = conn.recv(4096)
                if not data:
                    break
                msg = data.decode(errors='ignore').strip()

                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                save_to_excel(timestamp, "DEVICE", "RECV", msg)

                if log_callback:
                    log_callback(f"[FROM DEVICE] {msg}")

                if msg.startswith('[') and msg.endswith(']'):
                    payload = msg[1:-1]
                    parts = payload.split(',')

                    if len(parts) < 2:
                        continue

                    msg_type = parts[1]

                    if msg_type == "T1":
                        imei = parts[5] if len(parts) >= 6 else "000000000000000"
                        s1 = f"[{parts[0]},S1,1]\r\n"
                        conn.sendall(s1.encode())

                        save_to_excel(timestamp, "SERVER", "SEND", s1.strip())

                        connected = True
                        if log_callback:
                            log_callback(f"[TO DEVICE] {s1.strip()}")

                    elif msg_type in ["T5", "T6"]:
                        forward_to_control(f"[{payload}]\r\n")
                    else:
                        ack = f"[{parts[0]},S{msg_type[1:]}]\r\n"
                        conn.sendall(ack.encode())

                        save_to_excel(timestamp, "SERVER", "SEND", ack.strip())

                        if log_callback:
                            log_callback(f"[TO DEVICE] {ack.strip()}")

            except socket.timeout:
                if connected:
                    break
    finally:
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except:
            pass
        conn.close()
        device_connections.pop(device_id, None)


def handle_control_connection(conn, addr, log_callback=None):
    control_connections.append(conn)
    try:
        while not shutdown_requested:
            data = conn.recv(4096)
            if not data:
                break
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            msg = data.decode(errors='ignore').strip()

            save_to_excel(timestamp, "CONTROL", "RECV", msg)

            if log_callback:
                log_callback(f"[FROM CONTROL] {msg}")

            if msg.startswith('[') and msg.endswith(']'):
                payload = msg[1:-1]
                parts = payload.split(',')
                if len(parts) >= 3 and parts[1].startswith('S'):
                    forward_to_devices(f"{msg}\r\n")

                    save_to_excel(timestamp, "SERVER", "SEND", msg)

                    if log_callback:
                        log_callback(f"[TO DEVICE] {msg}")
    finally:
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except:
            pass
        conn.close()
        control_connections.remove(conn)


def start_servers(log_callback=None, device_port=19000, control_port=6000):
    global DEVICE_PORT, CONTROL_PORT
    DEVICE_PORT = device_port
    CONTROL_PORT = control_port

    threading.Thread(target=start_device_server, args=(log_callback,), daemon=True).start()
    threading.Thread(target=start_control_server, args=(log_callback,), daemon=True).start()

def start_device_server(log_callback=None):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', DEVICE_PORT))
    s.listen()
    s.settimeout(1.0)
    if log_callback:
        log_callback(f"[DEVICE SERVER] Listening on port {DEVICE_PORT}")
    while not shutdown_requested:
        try:
            conn, addr = s.accept()
            threading.Thread(target=handle_device_connection, args=(conn, addr, log_callback), daemon=True).start()
        except socket.timeout:
            continue


def start_control_server(log_callback=None):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', CONTROL_PORT))
    s.listen()
    s.settimeout(1.0)
    if log_callback:
        log_callback(f"[CONTROL SERVER] Listening on port {CONTROL_PORT}")
    while not shutdown_requested:
        try:
            conn, addr = s.accept()
            threading.Thread(target=handle_control_connection, args=(conn, addr, log_callback), daemon=True).start()
        except socket.timeout:
            continue
