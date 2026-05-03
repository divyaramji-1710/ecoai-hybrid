# simulator/simpy/nodes.py

class Node:
    """
    Represents a single compute node in the simulated infrastructure.
    """

    def __init__(self, node_id: str, cpu_capacity: float = 100.0, ram_capacity: float = 16.0):
        self.id = node_id
        self.type = "compute"

        # Capacities
        self.cpu_capacity = cpu_capacity
        self.ram_capacity = ram_capacity

        # Current usage
        self.cpu_used = 0.0
        self.ram_used = 0.0
        self.queue_length = 0

        # Physical state
        self.temperature = 35.0
        self.power = 50.0

        # Status
        self.status = "active"

        # Active workloads
        self.active_workloads = []

    @property
    def cpu_free(self) -> float:
        return max(0.0, self.cpu_capacity - self.cpu_used)

    @property
    def ram_free(self) -> float:
        return max(0.0, self.ram_capacity - self.ram_used)

    @property
    def cpu_utilization(self) -> float:
        return self.cpu_used / self.cpu_capacity if self.cpu_capacity > 0 else 0.0

    def update_status(self):
        if self.cpu_utilization > 0.90 or (self.ram_used / self.ram_capacity) > 0.90:
            self.status = "overloaded"
        elif self.cpu_utilization < 0.05 and len(self.active_workloads) == 0:
            self.status = "idle"
        else:
            self.status = "active"

    def update_thermals(self):
        import random

        # Temperature: 35°C → 85°C
        self.temperature = 35.0 + (self.cpu_utilization * 50.0)
        self.temperature += random.uniform(-1.0, 1.0)

        # Power: 50W → 250W
        self.power = 50.0 + (self.cpu_utilization * 200.0)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "cpu_capacity": self.cpu_capacity,
            "cpu_used": round(self.cpu_used, 2),
            "cpu_free": round(self.cpu_free, 2),
            "cpu_utilization_pct": round(self.cpu_utilization * 100, 1),
            "ram_capacity": self.ram_capacity,
            "ram_used": round(self.ram_used, 2),
            "ram_free": round(self.ram_free, 2),
            "ram_utilization_pct": round((self.ram_used / self.ram_capacity) * 100, 1),
            "queue_length": self.queue_length,
            "temperature": round(self.temperature, 1),
            "power": round(self.power, 1),
            "status": self.status,
            "active_workload_count": len(self.active_workloads),
        }