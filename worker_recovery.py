import socket
import json
import struct
import re
import sys
from collections import Counter


def send_json(sock, data):
    payload = json.dumps(data).encode("utf-8")
    sock.sendall(struct.pack("!Q", len(payload)) + payload)


def receive_exact(sock, size):
    chunks = []
    while size > 0:
        chunk = sock.recv(size)
        if not chunk:
            raise ConnectionError("Connection closed")
        chunks.append(chunk)
        size -= len(chunk)
    return b"".join(chunks)


def receive_json(sock):
    header = receive_exact(sock, 8)
    size = struct.unpack("!Q", header)[0]
    payload = receive_exact(sock, size)
    return json.loads(payload.decode("utf-8"))


def main():
    host = sys.argv[1]
    port = int(sys.argv[2])

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.connect((host, port))

        send_json(sock, {"type": "ready"})

        while True:
            task = receive_json(sock)
            command = task["command"]

            if command == "stop":
                break

            if command == "wait":
                continue

            if command == "process":
                path = task["file"]

                with open(path, "rb") as f:
                    data = f.read()

                words = re.findall(rb"[A-Za-z]+", data.lower())

                counts = Counter(
                    word.decode("ascii") for word in words
                )

                send_json(sock, {
                    "type": "result",
                    "file": path,
                    "counts": dict(counts),
                    "total": len(words)
                })


if __name__ == "__main__":
    main()
