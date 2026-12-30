"""Client for the f2devkit TCP channel (127.0.0.1:27999).

    python f2.py ping
    python f2.py r 006F3080 4
    python f2.py bot clients
    python f2.py reload
"""
import socket
import sys


def query(line, timeout=15):
    s = socket.create_connection(("127.0.0.1", 27999), timeout=timeout)
    s.sendall((line + "\n").encode())
    buf = b""
    while not buf.endswith(b"\n.\n"):
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
    s.close()
    return buf[:-3].decode(errors="replace")


if __name__ == "__main__":
    print(query(" ".join(sys.argv[1:])))
