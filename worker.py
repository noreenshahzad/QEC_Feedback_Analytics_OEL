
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

        # Receive assigned files
        task = receive_json(sock)
        files = task["files"]

        # Read files before counting starts
        buffers = []
        for path in files:
            with open(path, "rb") as f:
                buffers.append(f.read())

        send_json(sock, {"status": "ready"})

        # Wait for coordinator's start signal
        receive_json(sock)

        counts = Counter()
        total = 0

        # Count words assigned to this worker
        for data in buffers:
            words = re.findall(rb"[A-Za-z]+", data.lower())
            for word in words:
                counts[word.decode("ascii")] += 1
            total += len(words)

        result = {
            "counts": dict(counts),
            "total": total
        }

        send_json(sock, result)


if __name__ == "__main__":
    main()
