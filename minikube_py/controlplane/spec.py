import re


def validate(spec):
    if not isinstance(spec, dict):
        raise ValueError("expected a JSON object")
    fields = {"name", "command", "version", "readiness", "replicas", "cpu_pct", "mem_mb"}
    if fields != spec.keys():
        raise ValueError(f"missing or unknown fields: {fields ^ spec.keys()}")
    for key in ("name", "version"):
        if not isinstance(spec[key], str) or not re.fullmatch(r"[\w.-]{1,64}", spec[key], re.ASCII):
            raise ValueError(key)
    args = spec["command"]
    if not isinstance(args, list) or not args:
        raise ValueError("command must be a nonempty argument list")
    if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
        raise ValueError("invalid command argument")
    path = spec["readiness"]
    if not isinstance(path, str) or not re.fullmatch(r"/[!-~]*", path):
        raise ValueError("invalid probe path")
    for key, low, high in (("replicas", 0, 1000), ("cpu_pct", 1, 100), ("mem_mb", 1, 65536)):
        if type(spec[key]) is not int or not low <= spec[key] <= high:
            raise ValueError(f"{key} must be an integer from {low} to {high}")
    return spec
