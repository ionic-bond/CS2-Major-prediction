"""Run and render the later PGL Major Singapore 2026 forecasts."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from data.pipeline.core import atomic_write, json_bytes
from data.pipeline.dataset import Dataset

from .prediction import run_stage_prediction
from .report import render


STAGE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = STAGE_DIR.parents[1] / "data"


def positive_int(value):
    result = int(value)
    if result <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return result


def unit_float(value):
    result = float(value)
    if not 0.0 <= result <= 1.0:
        raise argparse.ArgumentTypeError("must be between 0 and 1")
    return result


def build_parser(stage_dir=STAGE_DIR, seed=20261128):
    parser = argparse.ArgumentParser(prog=f"python -m 2026_singapore.{stage_dir.name}.run")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    commands = parser.add_subparsers(dest="command", required=True)

    predict = commands.add_parser("predict-stage", help="simulate the stage and search Pick'Em")
    predict.add_argument("--stage-file", type=Path, default=stage_dir / "stage.json")
    predict.add_argument("--simulations", type=positive_int, default=100000)
    predict.add_argument("--seed", type=int, default=seed)
    predict.add_argument("--market-file", type=Path)
    predict.add_argument("--lambda-match", type=unit_float, default=0.25)
    predict.add_argument("--market-lock-at")
    predict.add_argument("--candidate-k", type=positive_int, default=12)
    predict.add_argument("--search-simulations", type=positive_int, default=20000)
    predict.add_argument("--validation-simulations", type=positive_int, default=0)
    predict.add_argument("--validation-seed", type=int)
    predict.add_argument("--workers", type=positive_int, default=1)
    predict.add_argument("--output", type=Path, default=stage_dir / "result.json")

    report = commands.add_parser("render-report", help="render README and the complete map matrix")
    report.add_argument("--result-file", type=Path, default=stage_dir / "result.json")
    report.add_argument("--stage-file", type=Path, default=stage_dir / "stage.json")
    report.add_argument("--readme", type=Path, default=stage_dir / "README.md")
    report.add_argument("--matrix", type=Path, default=stage_dir / "matrix_3d.md")
    return parser


def main(argv=None, *, stage_dir=STAGE_DIR, seed=20261128, advancement_calibration=None):
    args = build_parser(stage_dir, seed).parse_args(argv)
    report_payload = {
        "stage": f"2026_singapore_{stage_dir.name}", "command": args.command,
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if args.command == "render-report":
        render(args.result_file, args.stage_file, args.readme, args.matrix)
        report_payload["result"] = {
            "readme": str(args.readme.resolve()),
            "matrix": str(args.matrix.resolve()),
        }
    else:
        dataset = Dataset(args.data_dir.resolve())
        result = run_stage_prediction(
            dataset, args.stage_file, simulations=args.simulations, seed=args.seed,
            market_file=args.market_file,
            lambda_match=args.lambda_match, market_lock_at=args.market_lock_at,
            candidate_k=args.candidate_k, search_simulations=args.search_simulations,
            validation_simulations=args.validation_simulations,
            validation_seed=args.validation_seed, workers=args.workers,
            advancement_calibration=advancement_calibration)
        report_payload["manifest_sha256"] = dataset.manifest_sha256
        output = args.output.resolve()
        atomic_write(output, json_bytes(result))
        report_payload["result_file"] = str(output)
        report_payload["result"] = {
            "pass_probability": result["pass_probability"],
            "expected_correct": result["expected_correct"],
            "simulations": result["simulations"],
        }
    print(json.dumps(report_payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
