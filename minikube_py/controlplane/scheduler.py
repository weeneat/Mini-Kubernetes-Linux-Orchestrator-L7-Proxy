def place(services, capacities):
    """Return a bucket index or None for each (service name, replica)."""
    remaining = list(capacities)
    occupied = [set() for _ in remaining]
    plan = {}

    def size(name):
        service = services[name]
        return -service["mem_mb"], -service["cpu_pct"], name

    for name in sorted(services, key=size):
        spec = services[name]
        for replica in range(spec["replicas"]):
            choices = []
            for index, (cpu, memory) in enumerate(remaining):
                spare = memory - spec["mem_mb"]
                idle = cpu - spec["cpu_pct"]
                if min(spare, idle) >= 0 and name not in occupied[index]:
                    choices.append((spare, idle, index))
            key = name, replica
            if not choices:
                plan[key] = None
                continue
            spare, idle, index = min(choices)
            plan[key] = index
            remaining[index] = idle, spare
            occupied[index].add(name)
    return plan
