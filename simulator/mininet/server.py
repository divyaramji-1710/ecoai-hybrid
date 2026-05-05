# simulator/mininet/server.py

import sys
import threading
import time
from flask import Flask, jsonify, request
from flask_cors import CORS

# Fix path (IMPORTANT: include OneDrive)
sys.path.insert(0, "/mnt/c/Users/17div/OneDrive/Documents/ecoai-hybrid")

from topology import create_topology
from traffic import simulate_traffic_update, get_traffic_state, get_path_quality

app = Flask(__name__)
CORS(app)

# ─────────────────────────────────────────────────────────────────
# Global state
# ─────────────────────────────────────────────────────────────────
_net = None
_hosts = None
_switches = None
_started = False


def start_mininet():
    global _net, _hosts, _switches, _started

    print("[Mininet Server] Starting Mininet topology...")

    _net, _hosts, _switches = create_topology()

    _started = True

    print("[Mininet Server] Mininet started. Hosts:", [h.name for h in _hosts])

    # Start traffic simulation thread
    traffic_thread = threading.Thread(
        target=simulate_traffic_update,
        args=(_net, _hosts),
        daemon=True
    )
    traffic_thread.start()

    print("[Mininet Server] Traffic simulation running.")


# ─────────────────────────────────────────────────────────────────
# API Endpoints
# ─────────────────────────────────────────────────────────────────

@app.route("/topology", methods=["GET"])
def get_topology():
    if not _started:
        return jsonify({"error": "Mininet not started yet"}), 503

    nodes = []
    for i, h in enumerate(_hosts):
        node_id = f"node-{i+1}"
        switch_name = "s1" if i < 4 else "s2"

        nodes.append({
            "id": node_id,
            "host": h.name,
            "ip": h.IP(),
            "switch": switch_name,
        })

    switches = [
        {"id": "s1", "type": "core"},
        {"id": "s2", "type": "edge"},
    ]

    links = [
        {"source": "node-1", "target": "s1", "bandwidth_mbps": 1000, "delay_ms": 1},
        {"source": "node-2", "target": "s1", "bandwidth_mbps": 1000, "delay_ms": 1},
        {"source": "node-3", "target": "s1", "bandwidth_mbps": 500, "delay_ms": 2},
        {"source": "node-4", "target": "s1", "bandwidth_mbps": 500, "delay_ms": 2},
        {"source": "node-5", "target": "s2", "bandwidth_mbps": 100, "delay_ms": 5},
        {"source": "s1", "target": "s2", "bandwidth_mbps": 1000, "delay_ms": 1},
    ]

    return jsonify({
        "nodes": nodes,
        "switches": switches,
        "links": links,
        "status": "running",
    })


@app.route("/traffic", methods=["GET"])
def get_traffic():
    if not _started:
        return jsonify({"error": "Mininet not started yet"}), 503

    return jsonify(get_traffic_state())


@app.route("/status", methods=["GET"])
def get_status():
    if not _started:
        return jsonify({"status": "starting", "host_count": 0, "switch_count": 0})

    return jsonify({
        "status": "running",
        "host_count": len(_hosts),
        "switch_count": len(_switches),
    })


@app.route("/path", methods=["GET"])
def get_path():
    source = request.args.get("source", "node-1")
    target = request.args.get("target", "node-2")

    result = get_path_quality(source, target)
    return jsonify(result)


# ─────────────────────────────────────────────────────────────────
# Cleanup
# ─────────────────────────────────────────────────────────────────

import atexit

@atexit.register
def cleanup():
    global _net
    if _net:
        print("[Mininet Server] Cleaning up Mininet...")
        _net.stop()


# ─────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    start_mininet()

    print("[Mininet Server] Starting Flask server on port 9000...")
    app.run(host="0.0.0.0", port=9000, debug=False)