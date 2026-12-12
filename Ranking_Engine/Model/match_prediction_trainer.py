"""Match Prediction Trainer

A standalone logistic regression model that predicts the probability that
the home team wins a regular season game, based on the engine's own team
metric trend files.

Data sources (all produced by the engine, no engine modification needed):

  1. Trend files: Output_Files/Team_Files/Trend_Files/
     Reg_Season_RatingScore.csv (total rating) plus one trend CSV per
     metric.  Each row is (rating date, team, division, value) with the
     date written as dd/mm/yyyy (vX.Y).

  2. Game files: Database_Files/{season}/{yyyy-mm-dd}/{game_id}
     Each file is a play-by-play JSON.  Regular season games are
     gameType == 2 with gameState "OFF" (stat collection done).  The
     winner is whichever team has the higher box_score.  A summary
     file named {date}_games.json is skipped.

Feature design:
  For every regular season game, once BOTH teams have played at least
  MIN_GAMES_PLAYED games that season (the early-season ratings are
  dominated by noise), we build a feature vector of the home-minus-away
  delta for each available metric, using the trend values as of the
  game date.  Target: 1 if the home team won, 0 otherwise.

Model:
  Plain logistic regression trained with full-batch gradient descent.
  Weights are saved as JSON so any script (including the engine, later)
  can load them and call predict() on a new home/away feature pair.

Prerequisite:
  The engine must have been run on the season being trained, with
  TREND_FREQUENCY = 1 (daily snapshots) so the trend files hold per-date
  rows for that season.  The trend files only ever hold the most recent
  run, so to train on a past season: set SEASON to it, set
  TREND_FREQUENCY = 1, run the engine once, then point this script at
  the resulting trend dir.  The season dir and trend dir must come from
  the SAME run (matching dates), otherwise there are no overlapping
  (date, team) rows and the training set comes out empty.

Usage:
  python -m Ranking_Engine.Model.match_prediction_trainer \
      --trend-dir Output_Files/Team_Files/Trend_Files \
      --season-dir Database_Files/20252026 \
      --min-games 20 \
      --save Output_Files/Match_Model/match_prediction_model.json
"""

import argparse
import csv
import json
import math
import os

try:
    import numpy as np
except ImportError:  # pragma: no cover - numpy is a hard dependency of the engine
    np = None


# ---------------------------------------------------------------------------
# Feature definitions
# ---------------------------------------------------------------------------

# (trend file name, column header) pairs.  The total rating file is named
# differently from the per-metric files, so each feature is explicit.
# The engine writes two families of trend files: a full per-date series with a
# single underscore (Reg_Season_clutch_trend.csv, one row per team per day) and
# a sparse double-underscore variant (Reg_Season__clutch_trend.csv).  Only the
# single-underscore files carry the complete season, so read those.
FEATURE_SOURCES = [
    ('Reg_Season_RatingScore.csv', 'Rating Score'),
    ('Reg_Season_clutch_trend.csv', 'clutch_Trend'),
    ('Reg_Season_goal_differential_trend.csv', 'goal_differential_Trend'),
    ('Reg_Season_penalty_kill_trend.csv', 'penalty_kill_Trend'),
    ('Reg_Season_power_play_trend.csv', 'power_play_Trend'),
    ('Reg_Season_recent_form_trend.csv', 'recent_form_Trend'),
    ('Reg_Season_shot_differential_trend.csv', 'shot_differential_Trend'),
    ('Reg_Season_shot_quality_trend.csv', 'shot_quality_Trend'),
    ('Reg_Season_finishing_trend.csv', 'finishing_Trend'),
    ('Reg_Season_strength_of_schedule_trend.csv', 'strength_of_schedule_Trend'),
]

# Human-readable names, one per feature in FEATURE_SOURCES order.
FEATURE_NAMES = [
    'total_rating',
    'clutch',
    'goal_differential',
    'penalty_kill',
    'power_play',
    'recent_form',
    'shot_differential',
    'shot_quality',
    'finishing',
    'strength_of_schedule',
]

MIN_GAMES_PLAYED = 20
LEARNING_RATE = 0.1
REGULARIZATION = 0.001
MAX_EPOCHS = 500
CONVERGENCE_THRESHOLD = 1e-7


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_trend_files(trend_dir : str="") -> tuple:
    """Read every trend CSV and return (trend_lookup, snapshot_dates).

    trend_lookup is {(date_string, team) : {feature_name: float}} where
    date_string is the snapshot date as yyyy-mm-dd (trend dates are written
    as dd/mm/yyyy (vX.Y)).  snapshot_dates is the sorted list of all unique
    snapshot dates, for the "most recent snapshot on or before date" lookup.

    Teams without a row for a snapshot date simply have no entry for that
    date.
    """
    trend_lookup = {}
    for feature_index, (file_name, column_name) in enumerate(FEATURE_SOURCES):
        file_path = os.path.join(trend_dir, file_name)
        if not os.path.exists(file_path):
            print('  warning: trend file not found, skipping feature: ' + file_name)
            continue

        with open(file_path, 'r', newline='', encoding='utf-16') as csv_file:
            reader = csv.reader(csv_file, delimiter=',')
            header = next(reader)
            value_column = header.index(column_name)
            for row in reader:
                if len(row) <= value_column:
                    continue
                raw_date = row[0]

                # raw_date is like "03/10/2026 (v8.0)" -> we want 2026-10-03
                date_part = raw_date.split(' ')[0]
                day, month, year = date_part.split('/')
                game_date = year + '-' + month + '-' + day
                team = row[1]
                try:
                    value = float(row[value_column])
                except ValueError:
                    continue

                key = (game_date, team)
                if key not in trend_lookup:
                    trend_lookup[key] = {}
                trend_lookup[key][FEATURE_NAMES[feature_index]] = value

    snapshot_dates = sorted(set(game_date for game_date, _ in trend_lookup.keys()))
    return trend_lookup, snapshot_dates


def get_latest_trend(trend_lookup : dict, snapshot_dates : list, team : str, match_date : str) -> dict:
    """Return the team's feature dict from the most recent snapshot on or
    before match_date, or None if the team has no snapshot that early."""
    for snapshot_date in reversed(snapshot_dates):
        if snapshot_date > match_date:
            continue
        entry = trend_lookup.get((snapshot_date, team))
        if entry is not None:
            return entry
    return None


def load_matches(season_dir : str="") -> list:
    """Read every game file in a season directory and return regular season
    games as a list of dicts:
      {date: yyyy-mm-dd, home: str, away: str, home_score: int, away_score: int}

    Only gameType == 2 (regular season) with gameState "OFF" (final,
    stats collected) is included.  The {date}_games.json summary file
    is skipped.
    """
    matches = []
    for date_folder in sorted(os.listdir(season_dir)):
        date_path = os.path.join(season_dir, date_folder)
        if not os.path.isdir(date_path) or len(date_folder) != 10 or date_folder[4] != '-':
            continue
        for game_file_name in os.listdir(date_path):
            if game_file_name.endswith('_games.json'):
                continue
            game_path = os.path.join(date_path, game_file_name)
            if not os.path.isfile(game_path):
                continue
            try:
                with open(game_path, 'r') as game_file:
                    game_data = json.load(game_file)
            except (json.JSONDecodeError, OSError):
                print('  warning: could not parse ' + game_path)
                continue

            play_by_play = game_data.get('play_by_play', {})
            if play_by_play.get('gameType') != 2:
                continue
            if play_by_play.get('gameState') != 'OFF':
                continue

            box_score = game_data.get('box_score', {})
            home_team = box_score.get('homeTeam', {})
            away_team = box_score.get('awayTeam', {})
            home_name = home_team.get('commonName', {}).get('default')
            away_name = away_team.get('commonName', {}).get('default')
            home_score = home_team.get('score')
            away_score = away_team.get('score')

            if home_name is None or away_name is None or home_score is None or away_score is None:
                continue

            matches.append({
                'date': date_folder,
                'home': home_name,
                'away': away_name,
                'home_score': int(home_score),
                'away_score': int(away_score),
            })
    return matches


# ---------------------------------------------------------------------------
# Training set construction
# ---------------------------------------------------------------------------

def build_training_set(trend_lookup : dict, snapshot_dates : list, matches : list,
                       min_games_played : int=MIN_GAMES_PLAYED) -> tuple:
    """Walk matches in date order and emit (X, y) rows once both teams have
    played enough games and both have a trend snapshot on or before the
    game date.

    The feature vector for a match is [home - away] for each metric, using
    each team's most recent snapshot at the time of the game.  Ties are
    dropped (no clear winner to learn from).
    """
    games_played = {}
    feature_matrix = []
    target_vector = []
    skipped_insufficient_games = 0
    skipped_missing_trend = 0
    skipped_tie = 0

    for match in matches:
        home = match['home']
        away = match['away']
        match_date = match['date']

        # the cutoff is checked on games played BEFORE this one: the trend
        # values used as features cannot include this game's outcome.
        home_played = games_played.get(home, 0)
        away_played = games_played.get(away, 0)
        cutoff_met = (home_played >= min_games_played) and (away_played >= min_games_played)
        if not cutoff_met:
            skipped_insufficient_games += 1

        home_trend = get_latest_trend(trend_lookup, snapshot_dates, home, match_date)
        away_trend = get_latest_trend(trend_lookup, snapshot_dates, away, match_date)

        # count this game for both teams before possibly continuing, so the
        # cutoff advances even when the row itself is skipped
        games_played[home] = home_played + 1
        games_played[away] = away_played + 1

        if not cutoff_met:
            continue
        if home_trend is None or away_trend is None:
            skipped_missing_trend += 1
            continue

        home_features = [home_trend.get(feature_name, 0.0) for feature_name in FEATURE_NAMES]
        away_features = [away_trend.get(feature_name, 0.0) for feature_name in FEATURE_NAMES]
        feature_matrix.append([home_features[i] - away_features[i] for i in range(len(FEATURE_NAMES))])
        if match['home_score'] > match['away_score']:
            target_vector.append(1.0)
        elif match['away_score'] > match['home_score']:
            target_vector.append(0.0)
        else:
            skipped_tie += 1
            feature_matrix.pop()

    print('  training rows:        ' + str(len(target_vector)))
    print('  skipped (games < cutoff): ' + str(skipped_insufficient_games))
    print('  skipped (no trend row):   ' + str(skipped_missing_trend))
    print('  skipped (tie):            ' + str(skipped_tie))
    return feature_matrix, target_vector


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

def sigmoid(z : float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    exp_z = math.exp(z)
    return exp_z / (1.0 + exp_z)


class Match_Prediction_Model:

    """Logistic regression over home-minus-away metric deltas.

    predict(features) returns the probability that the home team wins.
    """

    def __init__(self, feature_names : list=FEATURE_NAMES) -> None:
        self.feature_names = feature_names
        self.weight_vector = [0.0] * len(feature_names)
        self.bias = 0.0

    def fit(self, feature_matrix : list, target_vector : list,
            learning_rate : float=LEARNING_RATE, regularization : float=REGULARIZATION,
            max_epochs : int=MAX_EPOCHS) -> float:
        """Full-batch gradient descent.  Returns the final epoch's loss."""
        if np is not None:
            return self._fit_numpy(feature_matrix, target_vector, learning_rate, regularization, max_epochs)
        return self._fit_pure_python(feature_matrix, target_vector, learning_rate, regularization, max_epochs)

    def _fit_numpy(self, feature_matrix : list, target_vector : list,
                   learning_rate : float, regularization : float, max_epochs : int) -> float:
        matrix = np.asarray(feature_matrix, dtype=np.float64)
        target = np.asarray(target_vector, dtype=np.float64)
        feature_count = matrix.shape[1]

        weights = np.zeros(feature_count, dtype=np.float64)
        bias = 0.0
        sample_count = matrix.shape[0]

        for epoch in range(1, max_epochs + 1):
            logits = matrix @ weights + bias
            probabilities = 1.0 / (1.0 + np.exp(-logits))
            error = probabilities - target

            gradient_weights = (matrix.T @ error) / sample_count + (regularization * weights)
            gradient_bias = float(np.mean(error))

            weights -= learning_rate * gradient_weights
            bias -= learning_rate * gradient_bias

            if epoch % 50 == 0 or epoch == max_epochs:
                exponentials = np.exp(-np.where(target > 0.5, logits, -logits))
                loss = float(np.mean(np.log(1.0 + exponentials))) + \
                    (regularization / 2.0) * float(np.sum(weights * weights))
                weight_magnitude = float(np.sum(np.abs(weights)))
                print('  epoch {:4d}  loss {:.6f}  |weights| {:.4f}'.format(epoch, loss, weight_magnitude))

        self.weight_vector = weights.tolist()
        self.bias = float(bias)
        return loss

    def _fit_pure_python(self, feature_matrix : list, target_vector : list,
                         learning_rate : float, regularization : float, max_epochs : int) -> float:
        sample_count = len(target_vector)
        feature_count = len(self.weight_vector)
        weights = [0.0] * feature_count
        bias = 0.0

        for epoch in range(1, max_epochs + 1):
            gradient_weights = [0.0] * feature_count
            gradient_bias = 0.0
            for sample_index in range(sample_count):
                features = feature_matrix[sample_index]
                logit = bias
                for feature_index in range(feature_count):
                    logit += weights[feature_index] * features[feature_index]
                probability = sigmoid(logit)
                error = probability - target_vector[sample_index]
                for feature_index in range(feature_count):
                    gradient_weights[feature_index] += error * features[feature_index]
                gradient_bias += error

            for feature_index in range(feature_count):
                gradient_weights[feature_index] = (gradient_weights[feature_index] / sample_count) + \
                    (regularization * weights[feature_index])
                weights[feature_index] -= learning_rate * gradient_weights[feature_index]
            bias -= learning_rate * (gradient_bias / sample_count)

            if epoch % 50 == 0 or epoch == max_epochs:
                loss = 0.0
                for sample_index in range(sample_count):
                    features = feature_matrix[sample_index]
                    logit = bias
                    for feature_index in range(feature_count):
                        logit += weights[feature_index] * features[feature_index]
                    if target_vector[sample_index] > 0.5:
                        loss += math.log(1.0 + math.exp(-logit))
                    else:
                        loss += math.log(1.0 + math.exp(logit))
                loss = (loss / sample_count) + (regularization / 2.0) * sum(w * w for w in weights)
                print('  epoch {:4d}  loss {:.6f}  |weights| {:.4f}'.format(epoch, loss, sum(abs(w) for w in weights)))

        self.weight_vector = weights
        self.bias = bias
        return loss

    def predict(self, features : list) -> float:
        """Probability that the home team wins, given a home-minus-away
        feature vector in FEATURE_NAMES order."""
        logit = self.bias
        for feature_index in range(len(features)):
            logit += self.weight_vector[feature_index] * features[feature_index]
        return sigmoid(logit)

    def evaluate(self, feature_matrix : list, target_vector : list) -> dict:
        """Accuracy and home-win rate on a feature/target pair."""
        correct = 0
        home_wins_in_sample = 0
        for sample_index in range(len(target_vector)):
            probability = self.predict(feature_matrix[sample_index])
            prediction = 1.0 if probability >= 0.5 else 0.0
            if prediction == target_vector[sample_index]:
                correct += 1
            if target_vector[sample_index] > 0.5:
                home_wins_in_sample += 1
        return {
            'sample_size': len(target_vector),
            'accuracy': correct / len(target_vector) if target_vector else 0.0,
            'home_win_rate': home_wins_in_sample / len(target_vector) if target_vector else 0.0,
        }

    def save(self, file_path : str="") -> None:
        model_data = {
            'feature_names': self.feature_names,
            'weights': self.weight_vector,
            'bias': self.bias,
        }
        output_directory = os.path.dirname(file_path)
        if output_directory and not os.path.exists(output_directory):
            os.makedirs(output_directory)
        with open(file_path, 'w') as model_file:
            json.dump(model_data, model_file, indent=2)

    @staticmethod
    def load(file_path : str="") -> 'Match_Prediction_Model':
        with open(file_path, 'r') as model_file:
            model_data = json.load(model_file)
        model = Match_Prediction_Model(model_data['feature_names'])
        model.weight_vector = model_data['weights']
        model.bias = model_data['bias']
        return model


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def print_weights(model : Match_Prediction_Model) -> None:
    print('\n  learned weights (home minus away delta):')
    for feature_index in range(len(model.feature_names)):
        print('    {:>20s}  {:+.5f}'.format(model.feature_names[feature_index], model.weight_vector[feature_index]))
    print('    {:>20s}  {:+.5f}'.format('bias', model.bias))


def main() -> None:
    parser = argparse.ArgumentParser(description='Train the match prediction logistic regression model.')
    parser.add_argument('--trend-dir', default='Output_Files/Team_Files/Trend_Files',
                        help='directory containing the Reg_Season trend CSVs')
    parser.add_argument('--season-dir', default='Database_Files/20252026',
                        help='directory containing date folders of game JSONs')
    parser.add_argument('--min-games', type=int, default=MIN_GAMES_PLAYED,
                        help='both teams must have played at least this many regular season games')
    parser.add_argument('--save', default='Output_Files/Match_Model/match_prediction_model.json',
                        help='where to write the trained model JSON')
    parser.add_argument('--holdout-games', type=int, default=100,
                        help='use the last N eligible games as a holdout test set instead of training on them')
    parser.add_argument('--learning-rate', type=float, default=LEARNING_RATE)
    parser.add_argument('--max-epochs', type=int, default=MAX_EPOCHS)
    args = parser.parse_args()

    print('Loading trend files from ' + args.trend_dir)
    trend_lookup, snapshot_dates = load_trend_files(args.trend_dir)
    print('  unique (date, team) rows: ' + str(len(trend_lookup)))
    print('  snapshot dates: ' + str(len(snapshot_dates)) + '  (' + ', '.join(snapshot_dates) + ')')

    print('Loading matches from ' + args.season_dir)
    matches = load_matches(args.season_dir)
    print('  regular season games: ' + str(len(matches)))
    if not matches:
        print('No games found; nothing to do.')
        return

    print('Building training set (cutoff: both teams >= ' + str(args.min_games) + ' games)')
    feature_matrix, target_vector = build_training_set(trend_lookup, snapshot_dates, matches, args.min_games)
    if len(target_vector) < 10:
        print('Not enough training rows (need at least 10), aborting.')
        return

    if args.holdout_games > 0 and args.holdout_games < len(target_vector):
        train_features = feature_matrix[:-args.holdout_games]
        train_target = target_vector[:-args.holdout_games]
        test_features = feature_matrix[-args.holdout_games:]
        test_target = target_vector[-args.holdout_games:]
    else:
        train_features = feature_matrix
        train_target = target_vector
        test_features = None
        test_target = None

    model = Match_Prediction_Model()
    print('Fitting model ({} training rows)'.format(len(train_target)))
    model.fit(train_features, train_target, learning_rate=args.learning_rate, max_epochs=args.max_epochs)

    print_weights(model)

    training_report = model.evaluate(train_features, train_target)
    print('\n  training set:  accuracy {:.4f}  home win rate {:.4f}'.format(
        training_report['accuracy'], training_report['home_win_rate']))
    if test_features is not None:
        test_report = model.evaluate(test_features, test_target)
        print('  holdout set:   accuracy {:.4f}  home win rate {:.4f}  ({} games)'.format(
            test_report['accuracy'], test_report['home_win_rate'], test_report['sample_size']))

    model.save(args.save)
    print('\nModel saved to ' + args.save)


if __name__ == '__main__':
    main()
