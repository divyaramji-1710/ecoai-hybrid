# simulator/simpy/scenarios.py

import simpy
import random
from simulator.simpy.workloads import Workload

def apply_scenario(scenario_name: str, env, nodes, scheduler, generator):
    if scenario_name == "compute_overload":
        _scenario_compute_overload(env, nodes, scheduler, generator)
    elif scenario_name == "memory_pressure":
        _scenario_memory_pressure(env, scheduler)
    elif scenario_name == "idle_imbalance":
        _scenario_idle_imbalance(env, nodes)
    elif scenario_name == "node_offline":
        _scenario_node_offline(nodes)
    else:
        print(f"[Scenarios] Unknown scenario: {scenario_name}")

def _scenario_compute_overload(env, nodes, scheduler, generator):
    print("[Scenario] compute_overload triggered")
    generator.switch_to_burst()

    for _ in range(30):
        wl = Workload(workload_type="batch_job", priority=1)
        scheduler.submit(wl)

    def revert():
        yield env.timeout(30)
        generator.switch_to_normal()
        print("[Scenario] compute_overload resolved — back to normal")

    env.process(revert())

def _scenario_memory_pressure(env, scheduler):
    print("[Scenario] memory_pressure triggered")

    for _ in range(20):
        wl = Workload(
            workload_type=random.choice(["data_pipeline", "ml_inference"]),
            priority=2
        )
        wl.ram_required = random.uniform(4.0, 8.0)
        scheduler.submit(wl)

def _scenario_idle_imbalance(env, nodes):
    print("[Scenario] idle_imbalance triggered")

    if len(nodes) >= 4:
        nodes[2].status = "idle"
        nodes[3].status = "idle"

    def revert():
        yield env.timeout(20)
        for n in nodes:
            if n.status == "idle" and len(n.active_workloads) == 0:
                n.status = "active"
        print("[Scenario] idle_imbalance resolved")

    env.process(revert())

def _scenario_node_offline(nodes):
    print("[Scenario] node_offline triggered")

    if not nodes:
        print("[Scenario] node_offline skipped — no nodes available")
        return

    active_nodes = [n for n in nodes if n.status != "offline"]
    if not active_nodes:
        print("[Scenario] No active nodes available")
        return

    target = max(active_nodes, key=lambda n: len(n.active_workloads))
    target.status = "offline"

    print(f"[Scenario] Node {target.id} taken offline")