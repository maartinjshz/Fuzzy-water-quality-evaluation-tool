# src/config/settings.py
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path


SETTINGS_PATH = Path(__file__).resolve().parent / "settings.toml"


@dataclass(frozen=True)
class InferenceSettings:
    type_of_modifier: str = "altm"
    number_of_grid_points: int = 500
    type_of_tnorm: str = "luk"
    aggregate_with_same_tnorm: bool = True


@dataclass(frozen=True)
class Settings:
    inference: InferenceSettings = InferenceSettings()


DEFAULT_SETTINGS = Settings()


def load_settings(path: Path = SETTINGS_PATH) -> Settings:
    with path.open("rb") as file:
        raw = tomllib.load(file)
    return Settings(
        inference=InferenceSettings(**raw.get("inference", {})),
    )


def save_settings(settings: Settings, path: Path = SETTINGS_PATH) -> None:
    inference = settings.inference
    if (
        isinstance(inference.number_of_grid_points, bool)
        or not isinstance(inference.number_of_grid_points, int)
        or not 10 <= inference.number_of_grid_points <= 5000
    ):
        raise ValueError("Grid points must be an integer between 10 and 5000.")

    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    app_title = raw.get("app", {}).get("title", "Water quality evaluation")
    contents = (
        "[app]\n"
        f"title = {json.dumps(app_title, ensure_ascii=False)}\n\n"
        "[inference]\n"
        f"type_of_modifier = {json.dumps(inference.type_of_modifier)}\n"
        f"number_of_grid_points = {inference.number_of_grid_points}\n"
        f"type_of_tnorm = {json.dumps(inference.type_of_tnorm)}\n"
        f"aggregate_with_same_tnorm = {str(inference.aggregate_with_same_tnorm).lower()}\n"
    )
    path.write_text(contents, encoding="utf-8")


DEFAULTS = load_settings()