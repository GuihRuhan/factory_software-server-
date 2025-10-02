# SERVER-CONNECT

*Read this in other languages:*
[🇧🇷 Portuguese](./translations/README-ptBR.md)

<!-- [🇪🇸 Spanish](README.es-ES.md) -->

---

## 📄 Description

**SERVER-CONNECT** is a Python-based tool designed to connect, send, and receive commands via TCP between a control interface and devices.
It allows real-time communication, logging, and response tracking for debugging and testing purposes.

With an integrated graphical interface, it is possible to send commands manually or receive data automatically from connected devices and control endpoints.

---

## ⚙️ Tools Used

![Python Logo](https://www.python.org/static/community_logos/python-logo.png)

The project was developed in Python using the following libraries:

### Installable libraries:

* `openpyxl` → Excel file generation and editing

### Standard Python libraries:

* `socket` → TCP communication
* `threading` → Multithreading
* `time` → Timers and delays
* `tkinter` → Graphical interface
* `os` → File and path handling
* `datetime` → Date and time logging

---

## 💡 Motivation

The main goal of this project is to provide a **stable and flexible TCP communication tool** for testing and controlling devices over a network.
Instead of relying on complex CLI commands or third-party software, **SERVER-CONNECT** offers a clean interface for sending and receiving messages, while keeping logs for later analysis.

---

## ⌛ Installation

You need to have **Python 3.10+** installed on your machine.
Then, install the required dependencies with the following command:

```bash
python -m pip install pyserial openpyxl pillow pandas
```

> The other libraries used are part of the Python Standard Library and do not require installation.

---

## 🚀 How to Use

1. Open the terminal in your project folder.

2. Run the program with:

```bash
python -m src.controllers.main
```

3. The TCP server will start automatically:

   * **Device Server** listens for device connections.
   * **Control Server** listens for control interface connections.

4. In the GUI, type the command you want to send in the **TCP Command** field and click **"Enviar TCP"**.

5. The sent command and any responses will appear in the log area of the interface.

6. All traffic will be recorded for later review.

---

## 🧪 How to Test

You can simulate a device or control client using tools like **netcat** or Python’s built-in socket module. Example with Python:

```python
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(("127.0.0.1", 6000))  # Control server port
s.sendall(b"[TEST,COMMAND]\r\n")
print(s.recv(1024).decode())
s.close()
```

---

## 📃 License

**Commercial** – Use is permitted for commercial purposes, with or without modifications.

---
