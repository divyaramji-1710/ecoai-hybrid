# simulator/simpy/state.py

import threading
from datetime import datetime

_lock = threading.Lock()

# ─────────────────────────────────────────────────────────────────
# Internal state storage
# ─────────────────────────────────────────────────────────────────
_state = {
    "nodes": [],
    "workloads": {},
    "last_updated": None,
}

def initialize(nodes):
    """Called once at startup with the list of Node objects."""
    with _lock:
        _state["nodes"] = [n.to_dict() for n in nodes]
        _state["last_updated"] = datetime.utcnow().isoformat()

def update_nodes(nodes):
    """Called by state_updater every SimPy tick to refresh node data."""
    with _lock:
        _state["nodes"] = [n.to_dict() for n in nodes]
        _state["last_updated"] = datetime.utcnow().isoformat()

def add_workload(workload):
    """Registers a new workload in the state."""
    with _lock:
        _state["workloads"][workload.id] = workload.to_dict()

def update_workload(workload):
    """Updates the state of an existing workload."""
    with _lock:
        if workload.id in _state["workloads"]:
            _state["workloads"][workload.id] = workload.to_dict()

def get_snapshot() -> dict:
    """Returns a safe snapshot of the current state."""
    with _lock:
        recent_workloads = dict(
            sorted(
                _state["workloads"].items(),
                key=lambda item: item[1].get("queued_at", ""),
                reverse=True
            )[:50]
        )

        return {
            "nodes": list(_state["nodes"]),
            "workloads": list(recent_workloads.values()),
            "last_updated": _state["last_updated"],
        }

def reassign_workload(workload_id: str, target_node_id: str, nodes: list) -> bool:
    """Attempts to reassign a queued workload."""
    with _lock:
        if workload_id not in _state["workloads"]:
            return False

        wl = _state["workloads"][workload_id]

        if wl["status"] != "queued":
            return False

        _state["workloads"][workload_id]["assigned_node"] = target_node_id
        _state["workloads"][workload_id]["status"] = "reassigned"

        return True