# simulator/simpy/engine.py

import simpy
import threading
import time
from simulator.simpy.nodes import Node
from simulator.simpy.workloads import Workload, WorkloadGenerator
from simulator.simpy import state as sim_state

# ─────────────────────────────────────────────────────────────────
# Scheduler
# ─────────────────────────────────────────────────────────────────
class Scheduler:
    def __init__(self, env: simpy.Environment, nodes: list):
        self.env = env
        self.nodes = nodes
        self.pending_queue = []

    def submit(self, workload: Workload):
        node = self._find_best_node(workload)
        if node:
            self.env.process(self._run_workload(workload, node))
        else:
            workload.status = "queued"
            self.pending_queue.append(workload)

            node_to_queue = self._least_busy_node()
            if node_to_queue:
                node_to_queue.queue_length += 1

    def _find_best_node(self, workload: Workload):
        candidates = [
            n for n in self.nodes
            if n.cpu_free >= workload.cpu_required
            and n.ram_free >= workload.ram_required
            and n.status != "offline"
        ]
        if not candidates:
            return None

        candidates.sort(key=lambda n: n.cpu_free, reverse=True)
        return candidates[0]

    def _least_busy_node(self):
        active = [n for n in self.nodes if n.status != "offline"]
        if not active:
            return None
        return min(active, key=lambda n: n.queue_length)

    def _run_workload(self, workload: Workload, node: Node):
        from datetime import datetime

        workload.status = "running"
        workload.assigned_node = node.id
        workload.started_at = datetime.utcnow().isoformat()

        node.cpu_used = min(node.cpu_capacity, node.cpu_used + workload.cpu_required)
        node.ram_used = min(node.ram_capacity, node.ram_used + workload.ram_required)
        node.active_workloads.append(workload.id)

        sim_state.add_workload(workload)

        yield self.env.timeout(workload.duration)

        workload.status = "complete"
        workload.completed_at = datetime.utcnow().isoformat()

        node.cpu_used = max(0.0, node.cpu_used - workload.cpu_required)
        node.ram_used = max(0.0, node.ram_used - workload.ram_required)

        if workload.id in node.active_workloads:
            node.active_workloads.remove(workload.id)

        sim_state.update_workload(workload)

        self._drain_queue()

    def _drain_queue(self):
        still_pending = []
        for workload in self.pending_queue:
            node = self._find_best_node(workload)
            if node:
                node.queue_length = max(0, node.queue_length - 1)
                self.env.process(self._run_workload(workload, node))
            else:
                still_pending.append(workload)

        self.pending_queue = still_pending


# ─────────────────────────────────────────────────────────────────
# State updater
# ─────────────────────────────────────────────────────────────────
def state_updater(env: simpy.Environment, nodes: list):
    while True:
        yield env.timeout(1)

        for node in nodes:
            node.update_thermals()
            node.update_status()

        sim_state.update_nodes(nodes)


# ─────────────────────────────────────────────────────────────────
# Simulation Engine
# ─────────────────────────────────────────────────────────────────
class SimulationEngine:
    def __init__(self):
        self.env = simpy.Environment()
        self.nodes = []
        self.scheduler = None
        self.generator = None
        self._thread = None
        self._running = False

    def setup(self):
        self.nodes = [
            Node("node-1", cpu_capacity=100.0, ram_capacity=16.0),
            Node("node-2", cpu_capacity=100.0, ram_capacity=16.0),
            Node("node-3", cpu_capacity=80.0, ram_capacity=8.0),
            Node("node-4", cpu_capacity=80.0, ram_capacity=8.0),
            Node("node-5", cpu_capacity=60.0, ram_capacity=4.0),
        ]

        sim_state.initialize(self.nodes)

        self.scheduler = Scheduler(self.env, self.nodes)
        self.generator = WorkloadGenerator(self.env, self.scheduler, mode="normal")

        self.env.process(state_updater(self.env, self.nodes))

    def _run_forever(self):
        self._running = True
        while self._running:
            self.env.step()
            time.sleep(0.01)

    def start(self):
        self.setup()
        self._thread = threading.Thread(target=self._run_forever, daemon=True)
        self._thread.start()
        print("[SimPy] Simulation engine started.")

    def stop(self):
        self._running = False
        print("[SimPy] Simulation engine stopped.")

    def trigger_scenario(self, scenario_name: str):
        from simulator.simpy.scenarios import apply_scenario
        apply_scenario(scenario_name, self.env, self.nodes, self.scheduler, self.generator)

    def get_state(self) -> dict:
        return sim_state.get_snapshot()

    def reassign_workload(self, workload_id: str, target_node_id: str) -> bool:
        return sim_state.reassign_workload(workload_id, target_node_id, self.nodes)


# Singleton instance
engine = SimulationEngine()