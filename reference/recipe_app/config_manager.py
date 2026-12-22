"""Preset, cooling and refwave config file management."""

import json
import os
from dataclasses import dataclass, field, asdict
from typing import List

CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config")

RECIPE_MAX_PHASES = 20
PRESET_COUNT = 4

# ON/OFF 시간: 최소 7 ms, 7 ms 배수만 허용 (최대 7 × 285 = 1995 ms)
PHASE_TIME_STEP_MS = 7
PHASE_TIME_MIN_MS = 7
PHASE_TIME_MAX_MS = 1995


@dataclass
class PhaseData:
    pwm_freq_hz: int = 15000
    pwm_duty: int = 10
    step_atten: int = 80
    on_time_ms: int = 98    # 7 × 14
    off_time_ms: int = 49   # 7 × 7
    peltier_on: bool = False
    pump_on: bool = False


@dataclass
class PresetData:
    preset_name: str = "Preset 1"
    phase_count: int = 1
    phases: List[PhaseData] = field(default_factory=lambda: [PhaseData()])


@dataclass
class CoolingConfig:
    target_temp: int = 18
    offset_h: float = 1.0
    offset_l: float = -1.0


@dataclass
class RefwaveConfig:
    refwave_threshold: float = 1.2


def _ensure_config_dir():
    os.makedirs(CONFIG_DIR, exist_ok=True)


def _preset_path(index: int) -> str:
    return os.path.join(CONFIG_DIR, f"preset_{index + 1}.json")


def _cooling_path() -> str:
    return os.path.join(CONFIG_DIR, "cooling_config.json")


def _refwave_path() -> str:
    return os.path.join(CONFIG_DIR, "refwave_config.json")


def load_preset(index: int) -> PresetData:
    path = _preset_path(index)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        phases = []
        for p in data.get("phases", []):
            # Migrate old kHz field to Hz
            if "pwm_freq_khz" in p and "pwm_freq_hz" not in p:
                p["pwm_freq_hz"] = p.pop("pwm_freq_khz") * 1000
            phases.append(PhaseData(**p))
        return PresetData(
            preset_name=data.get("preset_name", f"Preset {index + 1}"),
            phase_count=data.get("phase_count", len(phases)),
            phases=phases if phases else [PhaseData()],
        )
    preset = PresetData(preset_name=f"Preset {index + 1}")
    save_preset(index, preset)
    return preset


def save_preset(index: int, preset: PresetData):
    _ensure_config_dir()
    data = {
        "preset_name": preset.preset_name,
        "phase_count": preset.phase_count,
        "phases": [asdict(p) for p in preset.phases],
    }
    with open(_preset_path(index), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_cooling() -> CoolingConfig:
    path = _cooling_path()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return CoolingConfig(**data)
    cfg = CoolingConfig()
    save_cooling(cfg)
    return cfg


def save_cooling(cfg: CoolingConfig):
    _ensure_config_dir()
    with open(_cooling_path(), "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2)


def load_refwave() -> RefwaveConfig:
    path = _refwave_path()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return RefwaveConfig(**data)
    cfg = RefwaveConfig()
    save_refwave(cfg)
    return cfg


def save_refwave(cfg: RefwaveConfig):
    _ensure_config_dir()
    with open(_refwave_path(), "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2)
