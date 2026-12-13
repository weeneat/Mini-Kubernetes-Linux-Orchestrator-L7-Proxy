import random
import select
import socket
import struct
import sys
import time

from minikube_py.cli import connect
from minikube_py.controlplane.decision import initialize, publish
from minikube_py.controlplane.votes import grant, latest

PACKET = struct.Struct("!cQQ")

def run(db, sock, peers, me):
    if len(set(peers)) != 3 or len(peers) != 3 or me not in range(3):
        raise ValueError("need three distinct controller ports and an id from 0 to 2")
    initialize(db)
    deadline = time.monotonic() + random.uniform(0.35, 0.65)
    term = sent = nonce = 0
    while True:
        now = time.monotonic()
        if now >= deadline:
            epoch = latest(db) + 1
            term = epoch if grant(db, me, epoch, me) else 0
            deadline = now + random.uniform(0.35, 0.65)
        if term and now - sent >= 0.1:
            sent = now
            nonce = time.monotonic_ns()
            for i, peer in enumerate(peers):
                if i != me:
                    sock.sendto(PACKET.pack(b"?", term, nonce), peer)
        if not select.select([sock], [], [], 0.02)[0]:
            continue
        packet, peer = sock.recvfrom(128)
        if peer not in peers or peer == peers[me] or len(packet) != PACKET.size:
            continue
        kind, epoch, token = PACKET.unpack(packet)
        if kind == b"?" and grant(db, me, epoch, peers.index(peer)):
            term = 0
            sock.sendto(PACKET.pack(b"!", epoch, token), peer)
            deadline = time.monotonic() + random.uniform(0.35, 0.65)
        elif kind == b"!" and term and term == epoch and token == nonce:
            if publish(db, term, me):
                deadline = time.monotonic() + 0.5

if __name__ == "__main__":
    peers = [("127.0.0.1", int(p)) for p in sys.argv[3:]]
    with socket.socket(type=socket.SOCK_DGRAM) as sock:
        sock.bind(peers[int(sys.argv[2])])
        run(connect(sys.argv[1]), sock, peers, int(sys.argv[2]))
