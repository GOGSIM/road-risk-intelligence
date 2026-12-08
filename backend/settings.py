"""Explicit repository-relative settings; no network or directory creation."""
from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    repo_root: Path = Path(__file__).resolve().parents[1]
    runtime_dir: Path | None = None
    experiments_dir: Path | None = None
    host: str = "127.0.0.1"
    port: int = 8000
    daily_cache_size: int = 32
    resource_cache_size: int = 48
    period_cache_size: int = 3

    def __post_init__(self):
        root = Path(self.repo_root)
        root = (Path(__file__).resolve().parents[1]/root).resolve() if not root.is_absolute() else root.resolve()
        def confined(value, base):
            path = base if value is None else Path(value)
            if ".." in path.parts:
                raise ValueError("Storage overrides cannot contain traversal")
            path = (root/path).resolve() if not path.is_absolute() else path.resolve()
            if not path.is_relative_to(base.resolve()) or not base.resolve().is_relative_to(root):
                raise ValueError("Storage override escapes its ignored repository subtree")
            return path
        object.__setattr__(self, "repo_root", root)
        object.__setattr__(self, "runtime_dir", confined(self.runtime_dir, root/".runtime"))
        object.__setattr__(self, "experiments_dir", confined(self.experiments_dir, root/"experiments/user"))
        if self.host not in {"127.0.0.1", "localhost", "::1"} or isinstance(self.port, bool) or not 1 <= self.port <= 65535:
            raise ValueError("Backend must bind to a valid localhost address/port")
        if not 1 <= self.daily_cache_size <= 128 or not 8 <= self.resource_cache_size <= 128 or not 1 <= self.period_cache_size <= 3:
            raise ValueError("Invalid bounded cache sizes")

    @classmethod
    def from_env(cls):
        values = {name: os.environ[key] for name, key in {
            "repo_root":"ROAD_RISK_REPO_ROOT", "runtime_dir":"ROAD_RISK_RUNTIME_DIR",
            "experiments_dir":"ROAD_RISK_EXPERIMENTS_DIR", "host":"ROAD_RISK_HOST"}.items() if key in os.environ}
        if "ROAD_RISK_PORT" in os.environ:
            values["port"] = int(os.environ["ROAD_RISK_PORT"])
        return cls(**values)

    @property
    def origins(self):
        return tuple(f"http://{host}:{port}" for host in ("127.0.0.1", "localhost", "[::1]") for port in {self.port, 5173})
