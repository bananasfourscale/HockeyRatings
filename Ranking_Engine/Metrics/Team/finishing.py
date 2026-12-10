from .team_metric import Team_Metric
from ...Data_Base.shot_rate_tables import (
    lookup_scoring_rate, get_shot_zone
)

class Finishing(Team_Metric):

    """Measures a team's finishing vs. the league baseline.

    For every shot on goal (or goal) a team takes, the league's scoring
    rate for that (zone, shot_type) cell is looked up in the scoring rate
    table.  The team's "expected goals" is the sum of those rates over all
    of its shots on goal.  The metric value is actual goals minus expected
    goals: positive means the team converts chances at a better rate than
    the league average for the situations they shoot from, negative means
    worse.

    The base rating accumulates this difference per game (via
    add_match_data, which also accumulates the SOG sample size), and
    scale_rating divides by total SOG so the final rating is a per-SOG
    finishing edge.  Same sample-size pattern as Power_Play dividing by
    pp_chances.
    """

    def __init__(self):
        super().__init__('finishing', 'total')
        self.sog_count = {}


    def get_sog_count_dict(self) -> dict:
        return self.sog_count


    def get_data_set(self, match_data : dict={}) -> dict:

        game_stats = match_data['game_stats']
        home_team = game_stats['home_team']
        away_team = game_stats['away_team']
        home_id = game_stats[home_team]['team_id']
        away_id = game_stats[away_team]['team_id']

        data_set = {
            home_team : {self.name : 0.0, 'sog_count' : 0},
            away_team : {self.name : 0.0, 'sog_count' : 0},
        }

        # walk the game's normalized shot matrix (built by the parser's
        # single PBP pass). Only shots on target count as chances for
        # finishing; blocked and missed shots are not on goal.
        for shot in game_stats['shots']:
            if shot['is_goal'] or shot['event_type'] == 'shot-on-goal':
                if shot['team_id'] == home_id:
                    team_key = home_team
                elif shot['team_id'] == away_id:
                    team_key = away_team
                else:
                    # shot not attributable to either team, skip
                    continue

                zone = get_shot_zone(shot['x'], shot['y'])
                league_rate = lookup_scoring_rate(zone, shot['shot_type'])

                data_set[team_key]['sog_count'] += 1
                if shot['is_goal']:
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
                self.sog_count[team] += data_set[team]['sog_count']
            else:
                self.base_rating[team] = data_set[team][self.name]
                self.sog_count[team] = data_set[team]['sog_count']


    def scale_rating(self) -> None:

        # divide by sample size of SOG rather than games played
        for team in self.base_rating.keys():
            if self.sog_count[team] > 0:
                self.final_rating[team] = (
                    self.base_rating[team] / self.sog_count[team]
                )
            else:
                self.final_rating[team] = 0
