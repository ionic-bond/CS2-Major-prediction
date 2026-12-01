"""Run the PGL Major Singapore 2026 Stage 3 prediction."""

from pathlib import Path

from ..stage2.run import main
from .advancement import ChampionshipAdvancement


if __name__ == "__main__":
    raise SystemExit(main(stage_dir=Path(__file__).resolve().parent, seed=20261202,
                          advancement_calibration=ChampionshipAdvancement.from_stage))
