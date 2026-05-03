# test_simpy.py — quick smoke test, run from project root

import sys
sys.path.insert(0, ".")

#Debug: check which engine file is being used
import simulator.simpy.engine
print("Engine file being used:", simulator.simpy.engine.__file__)

# Import engine AFTER debug
from simulator.simpy.engine import engine

import time

print("Starting simulation...")

# Debug: check available methods
print("Available methods in engine:", dir(engine))

# Start simulation
engine.start()

# Let it run for a few seconds
time.sleep(5)

# Get current state
state = engine.get_state()

print(f"\nNodes ({len(state['nodes'])}):")
for node in state['nodes']:
    print(f" {node['id']}: CPU={node['cpu_utilization_pct']}% RAM={node['ram_used']}GB status={node['status']}")

print(f"\nRecent workloads ({len(state['workloads'])}):")
for wl in state['workloads'][:5]:
    print(f" {wl['id']} ({wl['type']}) -> {wl['status']} on {wl['assigned_node']}")

# Stop simulation
engine.stop()

print("\nDone.")