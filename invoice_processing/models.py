import json
from dataclasses import dataclass
from pathlib import Path


MODEL_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "models.json"


@dataclass(frozen=True)
class ModelConfig:
    key: str
    name: str
    model_id: str | None
    enabled: bool
    note: str | None = None


def load_models(path: Path = MODEL_CONFIG_PATH) -> list[ModelConfig]:
    with path.open(encoding="utf-8") as config_file:
        config = json.load(config_file)

    if not isinstance(config, dict) or not isinstance(config.get("models"), list):
        raise ValueError(f"Invalid model configuration in {path}")

    models = []
    seen_keys = set()
    for entry in config["models"]:
        if not isinstance(entry, dict):
            raise ValueError(f"Invalid model entry in {path}")

        key = entry.get("key")
        name = entry.get("name")
        model_id = entry.get("id")
        enabled = entry.get("enabled")
        if (
            not isinstance(key, str)
            or not key
            or key in seen_keys
            or not isinstance(name, str)
            or not name
            or (model_id is not None and not isinstance(model_id, str))
            or not isinstance(enabled, bool)
            or (enabled and not model_id)
        ):
            raise ValueError(f"Invalid model entry in {path}: {entry!r}")

        seen_keys.add(key)
        models.append(
            ModelConfig(
                key=key,
                name=name,
                model_id=model_id,
                enabled=enabled,
                note=entry.get("note"),
            )
        )

    return models


def available_models(path: Path = MODEL_CONFIG_PATH) -> list[ModelConfig]:
    return [model for model in load_models(path) if model.enabled]


def model_for_id(model_id: str, path: Path = MODEL_CONFIG_PATH) -> ModelConfig:
    for model in available_models(path):
        if model.model_id == model_id:
            return model
    raise ValueError(f"Model {model_id!r} is not enabled in {path}")
