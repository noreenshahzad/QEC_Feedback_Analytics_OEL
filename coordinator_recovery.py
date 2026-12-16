import socket
import json
import struct
import sys
import time
import select
import subprocess
import os
from pathlib import Path
from collections import Counter, deque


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
    num_workers = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    test_failure = "--test-failure" in sys.argv

    files = sorted(str(p) for p in Path(directory).glob("*.txt"))
    if not files:
        raise RuntimeError("No text files found")

    pending = deque(files)
    counts = Counter()
    total = 0
    connections = []
    processes = []
    busy = {}
    completed = set()
    failed_once = False
    start = time.perf_counter()

    host = "127.0.0.1"
    worker_script = str(Path(__file__).with_name("worker_recovery.py"))

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((host, 0))
            server.listen(num_workers)
            server.settimeout(15)
            port = server.getsockname()[1]

            for i in range(num_workers):
                p = subprocess.Popen([
                    sys.executable, worker_script, host, str(port)
                ])
                processes.append(p)

            for _ in range(num_workers):
                conn, _ = server.accept()
                conn.setblocking(True)
                msg = receive_json(conn)
                if msg.get("type") != "ready":
                    raise RuntimeError("Worker did not become ready")
                connections.append(conn)

            active = set(connections)

            def assign(sock):
                if pending:
                    path = pending.popleft()
                    send_json(sock, {"command": "process", "file": path})
                    busy[sock] = path
                    print(f"Assigned: {Path(path).name}")
                    return True
                send_json(sock, {"command": "wait"})
                return False

            for sock in list(active):
                assign(sock)

            # Test mode: deliberately terminate the first worker.
            if test_failure and processes:
                print("FAILURE TEST: terminating worker 1")
                processes[0].terminate()

            while len(completed) < len(files):
                readable, _, _ = select.select(list(active), [], [], 0.5)

                for sock in readable:
                    try:
                        result = receive_json(sock)

                        if result.get("type") != "result":
                            continue

                        path = result["file"]

                        if path not in busy.values():
                            raise RuntimeError("Unexpected worker result")

                        counts.update(result["counts"])
                        total += result["total"]
                        completed.add(path)
                        busy.pop(sock, None)

                        print(f"Completed: {Path(path).name}")

                        assign(sock)

                    except (ConnectionError, OSError, ValueError):
                        path = busy.pop(sock, None)
                        if path and path not in completed:
                            pending.appendleft(path)
                            print(f"Requeued after worker failure: {Path(path).name}")

                        active.discard(sock)
                        sock.close()

                # Detect workers whose connections have closed.
                for sock in list(active):
                    if sock.fileno() < 0:
                        active.discard(sock)

                if not active and len(completed) < len(files):
                    raise RuntimeError("All workers failed; recovery impossible")

                # Give idle workers more tasks when available.
                for sock in list(active):
                    if sock not in busy and pending:
                        assign(sock)

            for sock in list(active):
                try:
                    send_json(sock, {"command": "stop"})
                except OSError:
                    pass
                sock.close()

    finally:
        for p in processes:
            if p.poll() is None:
                p.terminate()
            p.wait()

    elapsed = time.perf_counter() - start
    report(counts, total)
    print(f"Completed files: {len(completed)}/{len(files)}")
    print(f"Execution time: {elapsed:.6f} seconds")


if __name__ == "__main__":
    main()
