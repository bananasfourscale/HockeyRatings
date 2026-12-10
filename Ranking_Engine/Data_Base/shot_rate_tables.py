"""Shot Rate Tables

Read/write/access layer for two league-baseline rate tables:

  1. Scoring Rate Table
     zone x shot_type -> goals / shots_on_goal
     "Of the shots on goal from this situation, what fraction went in?"

  2. Shot Quality Table
     zone x shot_type -> shots_on_goal / all_attempts
     "Of all shot attempts from this situation, what fraction were on target?"

Both tables are built from the shot ledger (shot_dataset.py) and written as
CSVs to Database_Files/Shot_Ledger/.  This module is the PROVIDER of the
data: it generates, persists, and serves lookups.  It does NOT compute
player/team metrics, apply weights, or make any judgement about what a rate
means.  That is the job of the Metric child classes (finishing, shot_quality)
which call the lookup functions and do the actual - expected comparison.

Design rules:
  * Full regenerate, never append.  Every build rebuilds the whole table
    from the current ledger, so re-running is safe and new games are
    reflected automatically.
  * No shot-type bucketing.  The table is the raw n x m matrix of every
    zone (from ice_mapping) x every shot_type value present in the ledger.
    If a cell has few samples, that is the table reporting reality; any
    smoothing or weighting is a concern of the consuming metric.
  * No filtering of impossible combinations.  A between-the-legs shot from
    the distance zone that scores is a real event; the table records it.

Dependencies: pandas, numpy, ice_mapping (for zone lookup).
No scikit-learn, no model training.
"""

import os
import json

import pandas as pd
import numpy as np

try:
    from ..Ice_Geometry.ice_mapping import event_point_get_zone, zone_to_string
except ImportError:
    import sys
    _repo_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".."))
    if _repo_root not in sys.path:
        sys.path.insert(0, _repo_root)
    from Ranking_Engine.Ice_Geometry.ice_mapping import (
        event_point_get_zone, zone_to_string)


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

SHOT_LEDGER_PATH = os.path.join('Database_Files', 'Shot_Ledger',
                                'shot_ledger.csv')
SCORING_RATE_TABLE_PATH = os.path.join('Database_Files', 'Shot_Ledger',
                                       'scoring_rate_table.csv')
SHOT_QUALITY_TABLE_PATH = os.path.join('Database_Files', 'Shot_Ledger',
                                       'shot_quality_table.csv')

# Columns of each table CSV.
SCORING_RATE_COLUMNS = [
    "zone",
    "shot_type",
    "sog_count",
    "goal_count",
    "scoring_rate",
]

SHOT_QUALITY_COLUMNS = [
    "zone",
    "shot_type",
    "attempt_count",
    "sog_count",
    "shot_quality_rate",
]


# ---------------------------------------------------------------------------
# Zone helper
# ---------------------------------------------------------------------------

def get_shot_zone(x_coordinate: float, y_coordinate: float) -> str:
    """Return the detailed zone name for a shot's ice position.

    Wraps ice_mapping.event_point_get_zone + zone_to_string so the zone
    logic lives in exactly one place in this module.
    """
    zone_id = event_point_get_zone(x_coordinate, y_coordinate)
    return zone_to_string(zone_id)


# ---------------------------------------------------------------------------
# Table generation
# ---------------------------------------------------------------------------

def build_scoring_rate_table(shot_ledger: pd.DataFrame) -> pd.DataFrame:
    """Build the scoring rate table from the shot ledger.

    For every (zone, shot_type) cell, computes:
        scoring_rate = goal_count / sog_count

    Only rows where event_type is 'shot-on-goal' or 'goal' contribute to
    the denominator and numerator.  Blocked and missed shots are excluded
    from this table (they are not shots on goal).

    Returns a DataFrame with columns SCORING_RATE_COLUMNS, sorted by
    (zone, shot_type).
    """
    # Filter to SOG + goal rows only
    sog_mask = shot_ledger['event_type'].isin(['shot-on-goal', 'goal'])
    sog_df = shot_ledger[sog_mask].copy()

    if sog_df.empty:
        return pd.DataFrame(columns=SCORING_RATE_COLUMNS)

    # Compute zone from x/y coordinates
    sog_df['zone'] = [
        get_shot_zone(x, y)
        for x, y in zip(sog_df['shooter_x_coordinate'],
                        sog_df['shooter_y_coordinate'])
    ]

    # Ensure shot_type is a string (NaN -> 'unknown')
    sog_df['shot_type'] = sog_df['shot_type'].fillna('unknown')

    # Group by zone x shot_type
    grouped = sog_df.groupby(['zone', 'shot_type']).agg(
        sog_count=('event_type', 'size'),
        goal_count=('is_goal', 'sum'),
    ).reset_index()

    grouped['scoring_rate'] = np.where(
        grouped['sog_count'] > 0,
        grouped['goal_count'] / grouped['sog_count'],
        0.0
    )

    grouped = grouped[SCORING_RATE_COLUMNS]
    grouped = grouped.sort_values(['zone', 'shot_type']).reset_index(drop=True)

    return grouped


def build_shot_quality_table(shot_ledger: pd.DataFrame) -> pd.DataFrame:
    """Build the shot quality table from the shot ledger.

    For every (zone, shot_type) cell, computes:
        shot_quality_rate = sog_count / attempt_count

    All four event types (shot-on-goal, goal, missed-shot, blocked-shot)
    contribute to the denominator.  The numerator counts only shots that
    were on target (shot-on-goal + goal).

    Returns a DataFrame with columns SHOT_QUALITY_COLUMNS, sorted by
    (zone, shot_type).
    """
    if shot_ledger.empty:
        return pd.DataFrame(columns=SHOT_QUALITY_COLUMNS)

    df = shot_ledger.copy()

    # Compute zone from x/y coordinates
    df['zone'] = [
        get_shot_zone(x, y)
        for x, y in zip(df['shooter_x_coordinate'],
                        df['shooter_y_coordinate'])
    ]

    # Ensure shot_type is a string (NaN -> 'unknown')
    df['shot_type'] = df['shot_type'].fillna('unknown')

    # Mark on-target shots (SOG + goal)
    df['is_on_target'] = df['event_type'].isin(['shot-on-goal', 'goal']).astype(int)

    # Group by zone x shot_type
    grouped = df.groupby(['zone', 'shot_type']).agg(
        attempt_count=('event_type', 'size'),
        sog_count=('is_on_target', 'sum'),
    ).reset_index()

    grouped['shot_quality_rate'] = np.where(
        grouped['attempt_count'] > 0,
        grouped['sog_count'] / grouped['attempt_count'],
        0.0
    )

    grouped = grouped[SHOT_QUALITY_COLUMNS]
    grouped = grouped.sort_values(['zone', 'shot_type']).reset_index(drop=True)

    return grouped


# ---------------------------------------------------------------------------
# Table persistence
# ---------------------------------------------------------------------------

def write_scoring_rate_table(table: pd.DataFrame,
                             output_path: str = SCORING_RATE_TABLE_PATH) -> str:
    """Write the scoring rate table to CSV. Returns the written file path."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    table.to_csv(output_path, index=False, encoding='utf-8')
    return output_path


def write_shot_quality_table(table: pd.DataFrame,
                             output_path: str = SHOT_QUALITY_TABLE_PATH) -> str:
    """Write the shot quality table to CSV. Returns the written file path."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    table.to_csv(output_path, index=False, encoding='utf-8')
    return output_path


def load_scoring_rate_table(path: str = SCORING_RATE_TABLE_PATH) -> pd.DataFrame:
    """Load the scoring rate table from CSV.

    Returns a DataFrame with columns SCORING_RATE_COLUMNS.  If the file
    does not exist, returns an empty DataFrame with the expected columns.
    """
    if not os.path.exists(path):
        return pd.DataFrame(columns=SCORING_RATE_COLUMNS)
    return pd.read_csv(path, encoding='utf-8')


def load_shot_quality_table(path: str = SHOT_QUALITY_TABLE_PATH) -> pd.DataFrame:
    """Load the shot quality table from CSV.

    Returns a DataFrame with columns SHOT_QUALITY_COLUMNS.  If the file
    does not exist, returns an empty DataFrame with the expected columns.
    """
    if not os.path.exists(path):
        return pd.DataFrame(columns=SHOT_QUALITY_COLUMNS)
    return pd.read_csv(path, encoding='utf-8')


# ---------------------------------------------------------------------------
# Lookup
# ---------------------------------------------------------------------------

def lookup_scoring_rate(zone: str, shot_type: str) -> float:
    """Return the league's scoring rate for a given zone x shot_type.

    Loads the table from disk (cached after first call in the same process).
    Returns 0.0 if the cell is not found in the table.
    """
    table = _get_cached_scoring_table()
    if table.empty:
        return 0.0

    row = table[(table['zone'] == zone) & (table['shot_type'] == shot_type)]
    if row.empty:
        return 0.0

    return float(row['scoring_rate'].iloc[0])


def lookup_shot_quality(zone: str, shot_type: str) -> float:
    """Return the league's shot quality (on-target) rate for a given
    zone x shot_type.

    Loads the table from disk (cached after first call in the same process).
    Returns 0.0 if the cell is not found in the table.
    """
    table = _get_cached_quality_table()
    if table.empty:
        return 0.0

    row = table[(table['zone'] == zone) & (table['shot_type'] == shot_type)]
    if row.empty:
        return 0.0

    return float(row['shot_quality_rate'].iloc[0])


# ---------------------------------------------------------------------------
# In-process cache (avoid re-reading CSV on every lookup)
# ---------------------------------------------------------------------------

_scoring_table_cache = None
_quality_table_cache = None


def _get_cached_scoring_table() -> pd.DataFrame:
    global _scoring_table_cache
    if _scoring_table_cache is None:
        _scoring_table_cache = load_scoring_rate_table()
    return _scoring_table_cache


def _get_cached_quality_table() -> pd.DataFrame:
    global _quality_table_cache
    if _quality_table_cache is None:
        _quality_table_cache = load_shot_quality_table()
    return _quality_table_cache


def invalidate_caches() -> None:
    """Clear the in-process table caches.

    Call this after rebuilding the tables (e.g. after a fresh parse run)
    so that subsequent lookups pick up the new CSVs.
    """
    global _scoring_table_cache, _quality_table_cache
    _scoring_table_cache = None
    _quality_table_cache = None


# ---------------------------------------------------------------------------
# Standalone entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Standalone entry: load ledger, build both tables, write both CSVs,
    print a summary."""
    import time
    start = time.time()

    # Load the shot ledger
    if not os.path.exists(SHOT_LEDGER_PATH):
        print("Shot ledger not found at {}.".format(SHOT_LEDGER_PATH))
        print("Run shot_dataset.py first to build the ledger.")
        return

    shot_ledger = pd.read_csv(SHOT_LEDGER_PATH, encoding='utf-8')
    print("Loaded shot ledger: {} rows".format(len(shot_ledger)))

    # Build scoring rate table
    scoring_table = build_scoring_rate_table(shot_ledger)
    scoring_path = write_scoring_rate_table(scoring_table)

    # Build shot quality table
    quality_table = build_shot_quality_table(shot_ledger)
    quality_path = write_shot_quality_table(quality_table)

    # Invalidate caches so any subsequent lookup in this process sees new data
    invalidate_caches()

    elapsed = time.time() - start

    print("\n=== Scoring Rate Table ===")
    print("  Cells: {}".format(len(scoring_table)))
    print("  Total SOG: {}".format(int(scoring_table['sog_count'].sum())))
    print("  Total goals: {}".format(int(scoring_table['goal_count'].sum())))
    print("  Rate range: {:.4f} - {:.4f}".format(
        scoring_table['scoring_rate'].min(),
        scoring_table['scoring_rate'].max()))
    print("  Wrote: {}".format(scoring_path))

    print("\n=== Shot Quality Table ===")
    print("  Cells: {}".format(len(quality_table)))
    print("  Total attempts: {}".format(int(quality_table['attempt_count'].sum())))
    print("  Total on-target: {}".format(int(quality_table['sog_count'].sum())))
    print("  Rate range: {:.4f} - {:.4f}".format(
        quality_table['shot_quality_rate'].min(),
        quality_table['shot_quality_rate'].max()))
    print("  Wrote: {}".format(quality_path))

    print("\nCompleted in {:.1f}s".format(elapsed))


if __name__ == "__main__":
    _repository_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".."))
    if _repository_root not in os.sys.path:
        os.sys.path.insert(0, _repository_root)

    main()
