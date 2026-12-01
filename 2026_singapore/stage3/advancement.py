"""Use championship odds to calibrate the eight Swiss advancement spots."""

from collections import Counter, defaultdict
from datetime import timedelta
import json
from math import exp, log, sqrt
from pathlib import Path
from random import Random

from ..stage1.market import normalize_binary_prices
from ..stage1.prediction import PickemOptimizer, _parse_instant, _sigmoid


PICK_RECORDS = {"3-0": ("3-0",), "advance": ("3-1", "3-2"), "0-3": ("0-3",)}
ADVANCED = ("3-0", "3-1", "3-2")


def _market_probabilities(quotes, places):
    logits = {team_id: log(price / (1.0 - price)) for team_id, price in quotes.items()}
    low = -max(logits.values())
    high = -min(logits.values())
    for _ in range(48):
        shift = (low + high) / 2.0
        if sum(_sigmoid(value + shift) for value in logits.values()) < places:
            low = shift
        else:
            high = shift
    return {team_id: _sigmoid(value + (low + high) / 2.0) for team_id, value in logits.items()}


class ChampionshipAdvancement:
    @classmethod
    def from_stage(cls, stage, stage_file, teams, lock_at):
        config = stage.get("championship_as_advancement")
        if not config or config["weight"] == 0:
            return None
        weight = float(config["weight"])
        if not 0.0 < weight <= 1.0:
            raise ValueError("Championship market weight must be between zero and one")
        lock = _parse_instant(lock_at)
        team_ids = {team.team_id for team in teams}
        path = Path(stage_file).parent / config["snapshot_file"]
        history = json.loads(path.read_text(encoding="utf-8"))
        if history["end_ts"] >= lock.timestamp():
            lock -= timedelta(seconds=history["bucket_seconds"] - 1)
        snapshots = defaultdict(dict)
        for row in history["markets"]:
            at = _parse_instant(row["snapshot_at"])
            if at < lock and row["team1_id"] in team_ids and row["price_pair_complete"]:
                price = normalize_binary_prices(row["yes_price"], row["no_price"])
                if 0.0 < price < 1.0:
                    snapshots[at][row["team1_id"]] = price
        eligible = [at for at, rows in snapshots.items() if rows.keys() == team_ids]
        if not eligible:
            raise ValueError("Championship odds need a common pre-lock price bucket for all Stage 3 teams")
        at = max(eligible)
        return cls(snapshots[at], at.isoformat(), weight)

    def __init__(self, quotes, snapshot_at, weight):
        self.quotes = quotes
        self.snapshot_at = snapshot_at
        self.weight = weight
        self.market = _market_probabilities(quotes, places=8)
        self.bits = {team_id: 1 << index for index, team_id in enumerate(sorted(quotes))}

    def _masks(self, outcomes):
        return [
            sum(bit for team_id, bit in self.bits.items() if outcome[team_id] in ADVANCED)
            for outcome in outcomes
        ]

    def _fit(self, masks):
        counts = Counter(masks)
        by_team = {
            team_id: [mask for mask in counts if mask & bit] for team_id, bit in self.bits.items()
        }
        self.base = {
            team_id: sum(counts[mask] for mask in selected) / len(masks)
            for team_id, selected in by_team.items()
        }
        self.targets = {
            team_id: (1.0 - self.weight) * probability + self.weight * self.market[team_id]
            for team_id, probability in self.base.items()
        }
        if any(probability in (0.0, 1.0) for probability in self.base.values()):
            raise ValueError("Run more Swiss simulations to calibrate all teams")
        weights = dict(counts)
        total = len(masks)
        self.tilts = dict.fromkeys(self.bits, 0.0)
        # Match one advancement marginal at a time by scaling the paths that contain the team.
        for _ in range(100):
            largest_change = 0.0
            for team_id, selected in by_team.items():
                mass = sum(weights[mask] for mask in selected)
                target = self.targets[team_id]
                largest_change = max(largest_change, abs(mass / total - target))
                factor = target * (total - mass) / ((1.0 - target) * mass)
                for mask in selected:
                    weights[mask] *= factor
                self.tilts[team_id] += log(factor)
                total += mass * (factor - 1.0)
            if largest_change < 1e-9:
                return {mask: weights[mask] / count for mask, count in counts.items()}
        raise ValueError("Championship advancement calibration did not converge")

    def search(self, outcomes, names, search_simulations, candidate_k, seed):
        masks = self._masks(outcomes)
        weights = self._fit(masks)
        path_weights = [weights[mask] for mask in masks]
        count = min(search_simulations, len(outcomes))
        sample = Random(f"championship-search:{seed}").choices(outcomes, weights=path_weights, k=count)
        shortlist = PickemOptimizer(sample, names).optimize(candidate_k)
        recommendations = self._measure(outcomes, path_weights, shortlist["recommendations"])
        recommendations.sort(key=lambda row: (-row["pass_probability"], -row["expected_correct"]))
        marginal_counts = {team_id: defaultdict(float) for team_id in self.bits}
        for outcome, weight in zip(outcomes, path_weights):
            for team_id, record in outcome.items():
                marginal_counts[team_id][record] += weight
        total = sum(path_weights)
        marginals = {
            team_id: {"name": names[team_id],
                      **{slot: sum(masses[record] for record in records) / total
                         for slot, records in PICK_RECORDS.items()}}
            for team_id, masses in marginal_counts.items()
        }
        return {
            **recommendations[0],
            "recommendations": recommendations,
            "marginals": marginals,
            "simulations": len(outcomes),
            "search": {**shortlist["search"], "search_simulations": count,
                       "evaluation_simulations": len(outcomes), "global_optimum_proven": False},
            "advancement_market": {
                "source": "polymarket_championship",
                "snapshot_at": self.snapshot_at,
                "weight": self.weight,
                "weighted_effective_simulations": total ** 2 / sum(w ** 2 for w in path_weights),
                "teams": {
                    team_id: {"championship_probability": self.quotes[team_id],
                              "market_advancement": self.market[team_id],
                              "base_advancement": self.base[team_id],
                              "target_advancement": self.targets[team_id]}
                    for team_id in self.bits
                },
            },
        }

    def validate(self, simulator, recommendations, simulations, seed, workers=1):
        outcomes = simulator.simulate_many(simulations, seed, workers)
        masks = self._masks(outcomes)
        weights = {mask: exp(sum(self.tilts[team_id] for team_id, bit in self.bits.items() if mask & bit))
                   for mask in set(masks)}
        path_weights = [weights[mask] for mask in masks]
        return {
            "seed": seed, "simulations": simulations,
            "recommendations": self._measure(outcomes, path_weights, recommendations, validation=True),
            "same_model_and_markets": True, "selection_fixed_from_primary_run": True,
            "weighted_effective_simulations": sum(path_weights) ** 2 / sum(w ** 2 for w in path_weights),
        }

    @staticmethod
    def _measure(outcomes, weights, candidates, *, validation=False):
        rows = []
        total = sum(weights)
        square_total = sum(weight ** 2 for weight in weights)
        primary_passes = None
        for candidate in candidates:
            picks = [(pick["team_id"], PICK_RECORDS[pick["slot"]]) for pick in candidate["selection"]]
            hit_mass = pass_mass = pass_square_mass = 0.0
            positive_gap_mass = negative_gap_mass = 0.0
            passes = bytearray()
            for index, (outcome, weight) in enumerate(zip(outcomes, weights)):
                hits = sum(outcome[team_id] in records for team_id, records in picks)
                passed = hits >= 5
                hit_mass += weight * hits
                if passed:
                    pass_mass += weight
                    pass_square_mass += weight ** 2
                if validation:
                    passes.append(passed)
                    if primary_passes is not None:
                        difference = primary_passes[index] - passed
                        if difference > 0:
                            positive_gap_mass += weight ** 2
                        elif difference < 0:
                            negative_gap_mass += weight ** 2
            p = pass_mass / total
            row = {"selection": candidate["selection"], "pass_probability": p,
                   "expected_correct": hit_mass / total}
            if validation:
                var = pass_square_mass * (1.0 - p) ** 2 + (square_total - pass_square_mass) * p ** 2
                se = sqrt(var) / total
                row.update(standard_error=se, confidence_interval_95=[max(0, p - 1.96 * se), min(1, p + 1.96 * se)])
                if primary_passes is None:
                    primary_passes = passes
                else:
                    gap = rows[0]["pass_probability"] - p
                    var = (positive_gap_mass * (1.0 - gap) ** 2 + negative_gap_mass * (1.0 + gap) ** 2
                           + (square_total - positive_gap_mass - negative_gap_mass) * gap ** 2)
                    half_width = 1.96 * sqrt(var) / total
                    row.update(primary_pass_gap=gap,
                               primary_pass_gap_interval_95=[gap - half_width, gap + half_width])
            rows.append(row)
        return rows
