
# TUI Chat Application

A lightweight, multi-threaded chat server and beautiful terminal-based user interface (TUI) client built with Python and Textual. The project allows multiple clients to connect simultaneously, broadcast messages in real-time, and handle abrupt disconnects gracefully.

## 🚀 Features

* **Modern TUI Client**: Built using the Textual framework for a rich, asynchronous terminal UI experience.
* **Multi-Threaded Server**: Utilizes standard library `threading` and socket programming to handle hundreds of concurrent connections.
* **Thread-Safe Broadcasting**: Uses `threading.Lock` mechanisms to ensure message delivery without data corruption.
* **Robust Connection Management**: Includes automated cleanup for dead sockets and immediate port reuse logic (`SO_REUSEADDR`) to prevent system lockouts.

## 🛠️ Prerequisites

* Python 3.10 or higher
* Linux, macOS, or Windows terminal

## ⚙️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd tui_chat
   ```

2. **Install Dependencies:**
   The server relies entirely on the Python standard library. However, the client application requires the `textual` framework. Install it using your preferred package manager:

   * **Using `uv` (Recommended / Faster):**
     ```bash
     uv pip install textual
     ```
   * **Using standard `pip`:**
     ```bash
     pip install textual
     ```

## 🖥️ Usage

Always start the central server before launching individual client interfaces.

### 1. Spin up the Server
Run the server script. By default, it binds to all available interfaces on port `8888`.
```bash
python3 server.py
```

### 2. Launch Client Instances
Open a new terminal window for each user and start the client application:
```bash
python3 client.py
```

## 📂 Project Structure

```text
tui_chat/
│
├── server.py        # Multi-threaded TCP socket server with broadcast capability
├── client.py        # Asynchronous Textual-powered TUI chat client
└── README.md        # Project documentation and guide
```

## 🔒 Threading & Architecture Overview

* **The Server Core**: The main thread runs an infinite `accept()` loop blocking for incoming clients. When a user connects, they are appended to a thread-safe list and a new dedicated daemon worker thread is spawned via `make_client_thread`.
* **The Broadcast Pattern**: When any single client thread receives payload packets using `recv()`, it iterates over the guarded global peer array using a Mutual Exclusion Lock (`with clients_lock:`) to cleanly route data via `sendall()` without causing list modification race conditions.

