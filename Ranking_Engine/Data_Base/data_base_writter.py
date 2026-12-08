import json
import os

registered_dates = []
DATABASE_PATH = 'Database_Files/'

def get_registered_dates() -> list:
    for root, dirs, files in os.walk(DATABASE_PATH):
        for dir in dirs:
            registered_dates.append(dir)
    return registered_dates

def get_registered_game_ids_by_date(season_year : str="",
    game_date : str="") -> list:

    game_id_list = []
    game_count = 0
    for root, dirs, files in os.walk(
        DATABASE_PATH + season_year + '/' + game_date + "/"):

        for file in files:
            # skip the cached score file, it is not a game data file
            if file.endswith("_games.json"):
                continue
            game_id_list.append(file)
            game_count += 1
    return game_id_list

def get_game_data(season_year : str="", game_date : str="") -> list:
    game_data = []
    for root, dirs, files in os.walk(
        DATABASE_PATH + season_year + '/' + game_date + "/"):

        for file in files:
            # skip the cached score file, it is not a game data file
            if file.endswith("_games.json"):
                continue
            with open(
                DATABASE_PATH + season_year + '/' + game_date + "/" + file)\
                as game_file:

                read_game_data = game_file.read()
                file_data = json.loads(read_game_data)
            game_data.append(file_data)
            game_file.close()
    return game_data

def check_date_listed(game_date : str="") -> bool:
    if game_date in registered_dates:
        return True
    return False

def write_new_date_file(season_year : str="", game_date : str="",
    game_id : str="", game_data : dict={}) -> None:
    
    file_name = DATABASE_PATH + season_year + '/' + game_date + '/' + game_id
    os.makedirs(os.path.dirname(file_name), exist_ok=True)
    with open(file_name, "w") as date_file:
        date_file.write("{\n\"play_by_play\" :\n")
        json.dump(game_data['play_by_play'], date_file)
        date_file.write("\n,\n")
        date_file.write("\"box_score\" :\n")
        json.dump(game_data['box_score'], date_file)
        date_file.write("}\n")
    date_file.close()


def get_stored_game_id_list(season_year : str="", game_date : str="") -> dict:
    file_name = DATABASE_PATH + season_year + '/' + game_date + '/' +\
            game_date + "_games.json"
    if not os.path.exists(file_name):
        return None
    with open(file_name, "r") as game_list_file:
        stored_data = json.load(game_list_file)
    game_list_file.close()
    # the file holds the full score API response, so it is returned as-is
    # to match the shape of the web call
    return stored_data


def write_game_id_list_file(season_year : str="", game_date : str="",
    games_list : list=[]) -> None:

    file_name = DATABASE_PATH + season_year + '/' + game_date + '/' +\
        game_date + "_games.json"
    os.makedirs(os.path.dirname(file_name), exist_ok=True)
    with open(file_name, "w") as game_list_file:
        json.dump(games_list, game_list_file)
    game_list_file.close()
            