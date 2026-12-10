from .team_metric import Team_Metric
from ...Data_Base.shot_rate_tables import (
    lookup_shot_quality, get_shot_zone
)

class Shot_Quality(Team_Metric):

    """Measures a team's shot quality vs. the league baseline.

    Where Finishing asks "given a shot on target, did they convert it
    into a goal," shot quality asks the step before that: "given any
    shot attempt (on goal, blocked, or missed), did it even reach the
    net?"

    For every shot a team takes -- whether it is on target, blocked or
    missed -- the league's shot-quality rate (share of attempts in that
    zone x shot_type cell that go on target) is looked up in the shot
    quality table.  A team's "expected on-target shots" is the sum of
    those rates over all of its attempts.  The metric value is the
    number of on-target shots minus that expectation: positive means the
    team produces a higher share of on-target shots than the league
    average for the situations they shoot from, negative means more of
    their attempts are blocked or missed than expected.

    The base rating accumulates this difference per game (via
    add_match_data, which also accumulates the total-attempts sample
    size), and scale_rating divides by total attempts so the final
    rating is a per-attempt shot-quality edge.  Same sample-size pattern
    as Finishing dividing by SOG and Power_Play dividing by pp_chances.

    Read this metric as a pair with Finishing.  Finishing (goals/SOG)
    and shot quality (SOG/attempts) together decompose "how good is this
    team at putting pucks in the net" into "how good are the chances they
    create" x "how well do they convert them."  A team can be a
    high-quality / average-finishing team, or an average-quality /
    high-finishing team, and the two scores separate those cases cleanly.
    """

    def __init__(self):
        super().__init__('shot_quality', 'total')
        self.attempt_count = {}


    def get_attempt_count_dict(self) -> dict:
        return self.attempt_count


    def get_data_set(self, match_data : dict={}) -> dict:

        game_stats = match_data['game_stats']
        home_team = game_stats['home_team']
        away_team = game_stats['away_team']
        home_id = game_stats[home_team]['team_id']
        away_id = game_stats[away_team]['team_id']

        data_set = {
            home_team : {self.name : 0.0, 'attempt_count' : 0},
            away_team : {self.name : 0.0, 'attempt_count' : 0},
        }

        # walk the game's normalized shot matrix (built by the parser's
        # single PBP pass). Every shot counts as an attempt here --
        # blocked and missed shots are exactly the events that lower
        # shot quality, so they are not filtered out the way they are
        # in Finishing.
        for shot in game_stats['shots']:
            if shot['team_id'] == home_id:
                team_key = home_team
            elif shot['team_id'] == away_id:
                team_key = away_team
            else:
                # shot not attributable to either team, skip
                continue

            zone = get_shot_zone(shot['x'], shot['y'])
            league_rate = lookup_shot_quality(zone, shot['shot_type'])

            # a shot counts as on-target if it is a goal or a shot on
            # goal; everything else (blocked, missed) is off target.
            on_target = shot['is_goal'] or shot['event_type'] == 'shot-on-goal'

            data_set[team_key]['attempt_count'] += 1
            if on_target:
                data_set[team_key][self.name] += (1.0 - league_rate)
            else:
                data_set[team_key][self.name] -= league_rate

        # convert to floats for consistent downstream arithmetic
        for team in data_set.keys():
            data_set[team][self.name] = float(data_set[team][self.name])

        return data_set


    def add_match_data(self, data_set : dict={}) -> None:
        for team in data_set.keys():
            if team in self.base_rating.keys():
                self.base_rating[team] += data_set[team][self.name]
                self.attempt_count[team] += data_set[team]['attempt_count']
            else:
                self.base_rating[team] = data_set[team][self.name]
                self.attempt_count[team] = data_set[team]['attempt_count']


    def scale_rating(self) -> None:

        # divide by sample size of total attempts rather than games played
        for team in self.base_rating.keys():
            if self.attempt_count[team] > 0:
                self.final_rating[team] = (
                    self.base_rating[team] / self.attempt_count[team]
                )
            else:
                self.final_rating[team] = 0
