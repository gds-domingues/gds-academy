"""Confira o contrato a partir do JSON de Compose em stdin sem emitir a configuração."""
import json
from pathlib import Path
import sys

CONTRACT = json.loads((Path(__file__).parents[2] / "ops/compose.contract.json").read_text(encoding="utf-8"))


def validate(config):
    services = config["services"]
    errors = []
    for name in CONTRACT["services_required"]:
        if name not in services:
            errors.append(f"{name} ausente")
    for name in CONTRACT["persistent_volumes"]:
        if name not in config.get("volumes", {}) or not any(
            v.get("source") == name for s in services.values() for v in s.get("volumes", [])
        ):
            errors.append(f"volume {name} ausente ou sem montagem")
    bindings = []
    for name, service in services.items():
        for port in service.get("ports", []):
            bindings.append((name, f"{port.get('host_ip')}:{port.get('published')}:{port.get('target')}", port.get("protocol", "tcp")))
        if service.get("network_mode") == "host" or service.get("privileged"):
            errors.append(f"isolamento ausente em {name}")
        for mount in service.get("volumes", []):
            if "docker.sock" in mount.get("source", ""):
                errors.append(f"socket em {name}")
            if mount.get("source") == "media_data" and name not in {"api", "worker"}:
                errors.append(f"mídia indevida em {name}")
        if name in {"api", "db", "web", "worker", "redis", "proxy"} and not service.get("healthcheck", {}).get("test"):
            errors.append(f"saúde ausente em {name}")
    if bindings != [(CONTRACT["only_published_service"], CONTRACT["local_default"], "tcp")]:
        errors.append("portas diferentes do contrato")
    for name, deps in CONTRACT["dependencies"].items():
        for dep, condition in deps.items():
            if services.get(name, {}).get("depends_on", {}).get(dep, {}).get("condition") != condition:
                errors.append(f"ordem de inicialização {name}/{dep}")
    for name in ["web", "proxy"]:
        for backend in ["db", "redis"]:
            if set(services.get(name, {}).get("networks", {})) & set(services.get(backend, {}).get("networks", {})):
                errors.append(f"rede compartilhada {name}/{backend}")
    return errors


if __name__ == "__main__":
    errors = validate(json.load(sys.stdin))
    if errors:
        sys.exit("\n".join(errors))
    print("OK · serviços, relações, saúde, volumes e publicação exclusiva do proxy")
