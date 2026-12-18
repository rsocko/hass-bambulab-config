from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
COMPOSE_PATH = REPO_ROOT / "homelab" / "opentodo" / "compose.yaml"


def test_opentodo_uses_existing_traefik_without_a_direct_host_port() -> None:
    compose = yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))
    service = compose["services"]["opentodo"]
    labels = dict(label.split("=", 1) for label in service["labels"])

    assert service["image"] == (
        "ghcr.io/opentodoapp/opentodo:${OPENTODO_IMAGE_TAG:-stable}"
    )
    assert "ports" not in service
    assert service["networks"] == ["traefik"]
    assert compose["networks"]["traefik"]["external"] is True
    assert labels["traefik.docker.network"] == "traefik"
    assert labels["traefik.http.routers.opentodo.entrypoints"] == "web"
    assert labels["traefik.http.routers.opentodo.middlewares"] == (
        "compression@file,security-headers@file"
    )
    assert labels["traefik.http.routers.opentodo.service"] == "opentodo"
    assert labels["traefik.http.services.opentodo.loadbalancer.server.port"] == "8080"
    hostname = "${OPENTODO_HOSTNAME:-opentodo.socko.us}"
    assert labels["traefik.http.routers.opentodo.rule"] == f"Host(`{hostname}`)"
    assert service["environment"]["OPENTODO_BASE_URL"] == f"https://{hostname}"


def test_opentodo_preserves_data_and_allows_lan_registration_without_setup_gate() -> None:
    compose = yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))
    service = compose["services"]["opentodo"]
    environment = service["environment"]

    assert "opentodo_data:/data" in service["volumes"]
    assert "opentodo_data" in compose["volumes"]
    assert environment["OPENTODO_DATA_DIR"] == "/data"
    assert environment["OPENTODO_ALLOW_SIGNUP"] == "true"
    assert environment["OPENTODO_SETUP_CODE"] == "off"
    assert "OPENTODO_SETUP_TOKEN" not in environment
    assert service["restart"] == "unless-stopped"
    assert service["healthcheck"]["test"] == ["CMD", "/opentodo", "healthcheck"]
