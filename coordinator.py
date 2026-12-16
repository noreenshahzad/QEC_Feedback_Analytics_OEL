
import socket
import json
import struct
import sys
import time
import subprocess
from pathlib import Path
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


def report(counts, total):
    stop = {
        "the", "a", "an", "and", "is", "was", "were", "are",
        "to", "of", "in", "on", "for", "with", "it", "this",
        "that", "very", "not", "but", "be", "has", "have",
        "had", "i", "we", "our", "my"
    }

    words = [
        (word, count)
        for word, count in counts.items()
        if word not in stop
    ]

    words.sort(key=lambda x: (-x[1], x[0]))

    print(f"TOTAL={total} DISTINCT={len(counts)}")

    for word, count in words[:20]:
        print(f"{word} {count}")


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else "corpus"
    num_workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2

    if num_workers < 1:
        raise ValueError("Number of workers must be at least 1")

    files = sorted(str(p) for p in Path(directory).glob("*.txt"))

    if not files:
        raise RuntimeError("No .txt files found in corpus")

    # Divide files among workers
    assignments = [files[i::num_workers] for i in range(num_workers)]

    host = "127.0.0.1"

    connections = []
    processes = []

    worker_script = str(Path(__file__).with_name("worker.py"))

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, 0))
        server.listen(num_workers)

        port = server.getsockname()[1]

        # Start worker processes
        for _ in range(num_workers):
            p = subprocess.Popen([
                sys.executable, worker_script, host, str(port)
            ])
            processes.append(p)

        # Connect workers and assign their files
        for i in range(num_workers):
            conn, address = server.accept()
            connections.append(conn)

            send_json(conn, {"files": assignments[i]})

            response = receive_json(conn)
            if response.get("status") != "ready":
                raise RuntimeError("Worker did not become ready")

        # Start timing after workers have loaded their files
        start = time.perf_counter()

        for conn in connections:
            send_json(conn, {"command": "start"})

        global_counts = Counter()
        global_total = 0

        # Receive and combine worker results
        for conn in connections:
            result = receive_json(conn)
            global_counts.update(result["counts"])
            global_total += result["total"]

        elapsed = time.perf_counter() - start

        for conn in connections:
            conn.close()

        for p in processes:
            if p.wait() != 0:
                raise RuntimeError("A worker process failed")

    report(global_counts, global_total)
    print(f"{elapsed:.6f}", file=sys.stderr)


if __name__ == "__main__":
    main()
