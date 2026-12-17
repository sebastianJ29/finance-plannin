"""Runtime configuration.

Production financial data never lives inside the repository. The data
directory defaults to ~/FLOWSTATE-Data and can be overridden with the
FLOWSTATE_DATA_DIR environment variable.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    host: str = "127.0.0.1"
    port: int = 8765

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.data_dir / 'flowstate.db'}"

    @property
    def documents_dir(self) -> Path:
        return self.data_dir / "documents"


def load_settings() -> Settings:
    default_dir = Path.home() / "FLOWSTATE-Data"
    data_dir = Path(os.environ.get("FLOWSTATE_DATA_DIR", default_dir)).expanduser().resolve()
    port = int(os.environ.get("FLOWSTATE_PORT", "8765"))
    return Settings(data_dir=data_dir, port=port)
