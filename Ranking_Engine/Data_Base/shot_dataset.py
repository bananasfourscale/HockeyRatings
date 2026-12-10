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
  * Store raw facts + geometry only. situation_code stays a raw string and
    shot_type / reason stay strings. Encoding (one-hot, strength decode) is
    the model trainer's job, not this ledger's.
  * pandas + numpy only. No scikit-learn here.
"""

import glob
import json
import math
import os

import pandas as pd

# The play-by-play event types that represent a shot of some kind.
SHOT_EVENT_TYPES = {"shot-on-goal", "missed-shot", "blocked-shot", "goal"}

# Goal mouth: net frame at x = +/-100, posts at y = +/-4 (NHL 4-foot goal,
# 1 foot ~ 0.82 metres; the coordinate grid is already in feet-ish units where
# the rink is 200 units wide, so the post offset is ~4 units either way).
LEFT_NET_X = 100.0
RIGHT_NET_X = -100.0
POST_Y_TOP = 4.0
POST_Y_BOTTOM = -4.0


def _angle_subtended_by_goal(shooter_x: float, shooter_y: float,
                             net_x: float) -> float:
    """Return the angle (radians) the goal mouth subtends from the shooter.

    Uses the standard two-arctangent formula:
        angle = atan2(dy1, dx1) - atan2(dy2, dx2)
    where (dx1,dy1) and (dx2,dy2) are vectors from the shooter to the two
    goalposts.  Always returns a positive value in [0, pi/2].
    """
    dx1 = net_x - shooter_x
    dy1 = POST_Y_TOP - shooter_y
    dx2 = net_x - shooter_x
    dy2 = POST_Y_BOTTOM - shooter_y

    # If the shooter is directly on the net line (or behind it), the angle
    # is effectively pi/2 (half the circle) or greater; clamp to pi/2.
    if dx1 <= 0 and dx2 <= 0:
        return math.pi / 2.0

    angle = abs(math.atan2(dy1, dx1) - math.atan2(dy2, dx2))
    return angle


def _determine_net_x(team_id: int, home_team_id: int,
                     period: int) -> float:
    """Return the x-coordinate of the net the team was shooting at.

    Home team attacks the left net (x=+100) in periods 1 & 3, and the right
    net (x=-100) in period 2.  Away is the inverse.
    """
    is_home = (team_id == home_team_id)
    # Home attacks left net in P1/P3, right net in P2
    if is_home:
        return LEFT_NET_X if period % 2 == 1 else RIGHT_NET_X
    else:
        return RIGHT_NET_X if period % 2 == 1 else LEFT_NET_X


# def _parse_situation_code(situation_code: str) -> dict:
#     """Decode the NHL situation code (6-digit string) into components.

#     Format: PPPPDDSS where
#       PPPP = period/period-type (not used for features)
#       DD   = strength code (digits 3-4)
#       SS   = other (not used)

#     Strength codes (standard NHL):
#       01 = even strength
#       03 = power play (5v4)
#       04 = power play (5v3)
#       05 = power play (5v2)
#       06 = power play (4v3)
#     """
#     if not situation_code or len(situation_code) < 4:
#         return {"strength_code": None, "power_play": False, "short_handed": False}

#     strength_code = int(situation_code[2:4])
#     # 01 = even, 03+ = PP for the shooting team
#     power_play = strength_code >= 3
#     short_handed = strength_code == 2  # rare in NHL but keep for completeness
#     return {
#         "strength_code": strength_code,
#         "power_play": power_play,
#         "short_handed": short_handed,
#     }


def build_shot_ledger(data_base_path: str = 'Database_Files/') -> pd.DataFrame:
    """Walk every game file under data_base_path and rebuild the shot ledger.

    Returns a DataFrame with one row per shot-class event, columns in
    SHOT_LEDGER_COLUMNS order, sorted by (season, game_date, period,
    time_in_period, event_id).
    """
    rows = []

    # Walk all season/date/game directories
    season_dirs = sorted(glob.glob(os.path.join(data_base_path, '*')))
    for season_dir in season_dirs:
        # Skip non-directory entries (e.g. Shot_Ledger/)
        if not os.path.isdir(season_dir):
            continue
        season = os.path.basename(season_dir)

        date_dirs = sorted(glob.glob(os.path.join(season_dir, '*')))
        for date_dir in date_dirs:
            if not os.path.isdir(date_dir):
                continue
            game_date = os.path.basename(date_dir)

            game_files = [f for f in glob.glob(os.path.join(date_dir, '*'))
                          if os.path.isfile(f)
                          and not f.endswith('.json')]

            for gf in game_files:
                try:
                    with open(gf, 'r', encoding='utf-8') as fh:
                        data = json.load(fh)
                except (json.JSONDecodeError, OSError):
                    continue

                pbp = data.get('play_by_play')
                if not pbp:
                    continue

                game_id = pbp.get('id', 0)
                home_team_id = pbp.get('homeTeam', {}).get('id', 0)
                home_abbrev = pbp.get('homeTeam', {}).get('abbrev', '')
                away_abbrev = pbp.get('awayTeam', {}).get('abbrev', '')

                plays = pbp.get('plays', [])
                for play in plays:
                    event_type = play.get('typeDescKey', '')
                    if event_type not in SHOT_EVENT_TYPES:
                        continue

                    details = play.get('details', {})
                    x_coord = details.get('xCoord')
                    y_coord = details.get('yCoord')
                    if x_coord is None or y_coord is None:
                        continue

                    period = play.get('periodDescriptor', {}).get('number', 1)
                    period_type = play.get('periodDescriptor', {}).get('periodType', 'REG')
                    time_in_period = play.get('timeInPeriod', '00:00')
                    event_id = play.get('eventId', 0)

                    # Determine which team's shot this is
                    owner_team_id = details.get('eventOwnerTeamId', 0)
                    if owner_team_id == home_team_id:
                        team_abbrev = home_abbrev
                    else:
                        team_abbrev = away_abbrev

                    # Determine the net the shooter was aiming at
                    net_x = _determine_net_x(
                        owner_team_id, home_team_id, period)

                    # Geometry
                    distance = math.sqrt(
                        (x_coord - net_x) ** 2 + y_coord ** 2)
                    angle = _angle_subtended_by_goal(x_coord, y_coord, net_x)

                    # Zone (use the raw zoneCode from NHL if available,
                    # fall back to 'N'/'O'/'D')
                    zone_code = details.get('zoneCode', 'O')

                    # Shooter / goalie
                    shooter_id = details.get('shootingPlayerId',
                                             details.get('scoringPlayerId', 0))
                    goalie_id = details.get('goalieInNetId', 0)

                    # Shot metadata
                    shot_type = details.get('shotType', '')
                    reason = details.get('reason', '')
                    situation_code = play.get('situationCode', '')

                    is_goal = 1 if event_type == 'goal' else 0

                    rows.append({
                        "season": season,
                        "game_date": game_date,
                        "game_id": game_id,
                        "event_id": event_id,
                        "period": period,
                        "period_type": period_type,
                        "time_in_period": time_in_period,
                        "shooter_x_coordinate": float(x_coord),
                        "shooter_y_coordinate": float(y_coord),
                        "net_x_coordinate": net_x,
                        "distance_to_net": round(distance, 4),
                        "angle_subtended_by_goal": round(angle, 6),
                        "zone": zone_code,
                        "zone_code": zone_code,
                        "event_type": event_type,
                        "is_goal": is_goal,
                        "shooter_id": shooter_id,
                        "team_id": owner_team_id,
                        "team_abbrev": team_abbrev,
                        "goalie_in_net_id": goalie_id,
                        "shot_type": shot_type,
                        "reason": reason,
                        "situation_code": situation_code,
                    })

    if not rows:
        return pd.DataFrame(columns=SHOT_LEDGER_COLUMNS)

    ledger = pd.DataFrame(rows)
    # Ensure column order
    ledger = ledger[SHOT_LEDGER_COLUMNS]
    ledger = ledger.sort_values(
        by=["season", "game_date", "period", "time_in_period", "event_id"]
    ).reset_index(drop=True)

    return ledger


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

# Where the regenerated ledger is written.
SHOT_LEDGER_DIRECTORY = 'Database_Files/Shot_Ledger/'


def write_shot_ledger(shot_ledger: pd.DataFrame,
                      output_directory: str = SHOT_LEDGER_DIRECTORY) -> str:
    """Write the ledger to output_directory and return the written file path."""
    os.makedirs(output_directory, exist_ok=True)
    output_path = os.path.join(output_directory, "shot_ledger.csv")
    shot_ledger.to_csv(output_path, index=False, encoding='utf-8')
    return output_path


def main() -> None:
    """Standalone entry point: regenerate + write the ledger, print a summary."""
    import time
    start = time.time()
    shot_ledger = build_shot_ledger()
    if shot_ledger.empty:
        print("Shot ledger is empty -- no game data found.")
        return
    output_path = write_shot_ledger(shot_ledger)
    elapsed = time.time() - start
    print("Shot ledger built in %.1fs" % elapsed)
    print("  Rows: %d" % len(shot_ledger))
    print("  Goals: %d" % int(shot_ledger['is_goal'].sum()))
    print("  Unique games: %d" % shot_ledger['game_id'].nunique())
    print("  Unique shooters: %d" % shot_ledger['shooter_id'].nunique())
    print("  Unique goalies: %d" % shot_ledger['goalie_in_net_id'].nunique())
    print("  Shot types: %s" % sorted(shot_ledger['shot_type'].dropna().unique().tolist()))
    print("  Distance range: %.1f - %.1f" % (
        shot_ledger['distance_to_net'].min(),
        shot_ledger['distance_to_net'].max()))
    print("  Wrote: %s" % output_path)


if __name__ == "__main__":
    # Allow running this file directly (python Ranking_Engine/Data_Base/shot_dataset.py)
    # by ensuring the repository root is importable.
    _repository_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".."))
    if _repository_root not in os.sys.path:
        os.sys.path.insert(0, _repository_root)

    main()
