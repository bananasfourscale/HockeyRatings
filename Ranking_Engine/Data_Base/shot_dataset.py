"""Shot_Dataset

Regenerate a flat, idempotent "shot ledger" from every play-by-play game file
under Database_Files/. Each row is one shot-class event (shot-on-goal,
missed-shot, blocked-shot, goal) carrying raw facts plus derived geometry
(distance to net, angle subtended by the goal, ice zone) and a goal label.

This is the single shared source that downstream consumers read:
  - model training (expected goals)
  - xGA (group the same rows by goalie-in-net)
  - team / player expected-goals totals
  - vizualisation (shot location by zone)

Design rules:
  * Full regenerate, never append. Every run rebuilds the whole ledger from
    Database_Files/, so re-running is safe, re-downloaded game files are
    reflected automatically, and adding a column later is just a re-run.
  * Store raw facts + geometry only. situation_code stays a raw integer and
    shot_type / reason stay strings. Encoding (one-hot, strength decode) is
    the model trainer's job, not this ledger's.
  * pandas + numpy only. No scikit-learn here.

The full implementation lands in a later step. This file currently provides
the module surface (constants + public function signatures) so the rest of
the package can import it and the standalone entry point exists.
"""

import os

import pandas as pd

# The play-by-play event types that represent a shot of some kind.
SHOT_EVENT_TYPES = {"shot-on-goal", "missed-shot", "blocked-shot", "goal"}

# Net face positions on the ice, matching ice_geometry.ice_mapping (nets at +/-100).
LEFT_NET_X_COORDINATE = 100.0
RIGHT_NET_X_COORDINATE = -100.0

# Where the regenerated ledger is written.
SHOT_LEDGER_DIRECTORY = 'Database_Files/Shot_Ledger/'

# Column order of the ledger. Kept here so the writer and any reader agree.
SHOT_LEDGER_COLUMNS = [
    "season",
    "game_date",
    "game_id",
    "event_id",
    "period",
    "period_type",
    "time_in_period",
    "shooter_x_coordinate",
    "shooter_y_coordinate",
    "net_x_coordinate",
    "distance_to_net",
    "angle_subtended_by_goal",
    "zone",
    "zone_code",
    "event_type",
    "is_goal",
    "shooter_id",
    "team_id",
    "team_abbrev",
    "goalie_in_net_id",
    "shot_type",
    "reason",
    "situation_code",
]


def build_shot_ledger(data_base_path: str = 'Database_Files/') -> pd.DataFrame:
    """Walk every game file under data_base_path and rebuild the shot ledger.

    Returns a DataFrame with one row per shot-class event, columns in
    SHOT_LEDGER_COLUMNS order, sorted by (season, game_date, period,
    time_in_period, event_id).

    Placeholder: returns an empty ledger with the expected columns until the
    full implementation is added.
    """
    return pd.DataFrame(columns=SHOT_LEDGER_COLUMNS)


def write_shot_ledger(shot_ledger: pd.DataFrame,
                      output_directory: str = SHOT_LEDGER_DIRECTORY) -> str:
    """Write the ledger to output_directory and return the written file path."""
    # Placeholder: no-op until the full implementation is added.
    return ""


def main() -> None:
    """Standalone entry point: regenerate + write the ledger, print a summary."""
    shot_ledger = build_shot_ledger()
    print("Shot ledger built (placeholder): "
          f"{len(shot_ledger)} rows, {len(SHOT_LEDGER_COLUMNS)} columns.")


if __name__ == "__main__":
    # Allow running this file directly (python Ranking_Engine/data_base/shot_dataset.py)
    # by ensuring the repository root is importable.
    _repository_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".."))
    if _repository_root not in os.sys.path:
        os.sys.path.insert(0, _repository_root)

    main()
