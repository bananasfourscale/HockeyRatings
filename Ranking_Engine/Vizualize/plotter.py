# import all assisting built in modules
import warnings
warnings.simplefilter(action='ignore', category=FutureWarning)
import seaborn as sns
import pandas as pd
# import PyQt5.QtCore
import matplotlib
matplotlib.use('QtAgg')
from matplotlib import pyplot as plotter

team_color_hex_codes = {
    'Anaheim Ducks' : "#F47A38",
    'Arizona Coyotes' : "#8C2633",
    'Boston Bruins' : "#FFB81C",
    'Buffalo Sabres' : "#8F92FE",
    'Calgary Flames' : "#FF2800",
    'Carolina Hurricanes' : "#CC0000",
    'Chicago Blackhawks' : "#501D01",
    'Colorado Avalanche' : "#6F263D",
    'Columbus Blue Jackets' : "#002654",
    'Dallas Stars' : "#006847",
    'Detroit Red Wings' : "#FF0000",
    'Edmonton Oilers' : "#FC7D00",
    'Florida Panthers' : "#A96600",
    'Los Angeles Kings' : "#572A84",
    'Minnesota Wild' : "#154734",
    'Montréal Canadiens' : "#9F1E00",
    'Nashville Predators' : "#FAEE00",
    'New Jersey Devils' : "#000000",
    'New York Islanders' : "#FF4C00",
    'New York Rangers' : "#0038A8",
    'Ottawa Senators' : "#C52032",
    'Philadelphia Flyers' : "#C83C01",
    'Pittsburgh Penguins' : "#CFC493",
    'San Jose Sharks' : "#006D75",
    'Seattle Kraken' : "#001F38",
    'St. Louis Blues' : "#002F87",
    'Tampa Bay Lightning' : "#CCCCFF",
    'Toronto Maple Leafs' : "#00205B",
    'Vancouver Canucks' : "#00843D",
    'Vegas Golden Knights' : "#B4975A",
    'Washington Capitals' : "#880000",
    'Winnipeg Jets' : "#8E9090",
    'Phoenix Coyotes' : "#8C2633",
    'Atlanta Thrashers' : "#041E42",
    'Winnipeg Jets (1979)' : "#8E9090",
    'Hartford Whalers' : "#00FF00",
    'Quebec Nordiques' : "#6F263D",
    'Minnesota North Stars' : "#006847",
    'Colorado Rockies' : "#001F38",
    'Atlanta Flames' : "#041E42",
    'Kansas City Scouts' : "#001F38",
    'California Golden Seals' : "#FAEE00",
    'Oakland Seals' : "#FAEE00",
    'Cleveland Barons' : "#CC0000",
    'St Louis Blues' : "#002F87",
    # new API codes use nic-names
    'Ducks' : "#F47A38",
    'Coyotes' : "#8C2633",
    'Bruins' : "#FFB81C",
    'Sabres' : "#8F92FE",
    'Flames' : "#FF2800",
    'Hurricanes' : "#CC0000",
    'Blackhawks' : "#501D01",
    'Avalanche' : "#6F263D",
    'Blue Jackets' : "#002654",
    'Stars' : "#006847",
    'Red Wings' : "#FF0000",
    'Oilers' : "#FC7D00",
    'Panthers' : "#A96600",
    'Kings' : "#572A84",
    'Wild' : "#154734",
    'Canadiens' : "#9F1E00",
    'Predators' : "#FAEE00",
    'Devils' : "#000000",
    'Islanders' : "#FF4C00",
    'Rangers' : "#0038A8",
    'Senators' : "#C52032",
    'Flyers' : "#C83C01",
    'Penguins' : "#CFC493",
    'Sharks' : "#006D75",
    'Kraken' : "#001F38",
    'Blues' : "#002F87",
    'Lightning' : "#CCCCFF",
    'Maple Leafs' : "#00205B",
    'Canucks' : "#00843D",
    'Golden Knights' : "#B4975A",
    'Capitals' : "#880000",
    'Jets' : "#8E9090",
    'Utah Hockey Club' : "#69B3E7",
    'Mammoth' : "#69B3E7"
}


def plot_data_set(csv_file : str = "", axis : list = [],
    upper_bound : float = 0.0, lower_bound : float = 0.0, tick_set : list = [],
    image_file : str = "", ascending : bool=False) -> None:

    plot_data = pd.read_csv(csv_file, delimiter='\t', encoding='utf-16')
    plot_data = plot_data.sort_values(axis[1], ascending=ascending)
    # sns.set_theme(font='Times New Roman')
    plotter.figure(figsize=(25, 10), dpi=100)
    team_color_sorted_list = []
    for team in plot_data.loc[:,"Team"]:
        team_color_sorted_list.append(team_color_hex_codes[team])
    team_palette = sns.color_palette(team_color_sorted_list)
    plot = sns.barplot(data=plot_data, x=axis[0], y=axis[1],
        palette=team_palette)
    plot.set(xticks=range(len(team_palette)))
    plot.set_xticklabels(plot.get_xticklabels(), rotation=90,
        horizontalalignment='center')
    plotter.tick_params(axis='x', which='major', labelsize=24)
    plotter.tight_layout()

    # determine the bounds either based on the input, or based on the data set
    if (upper_bound == 0.0) and (lower_bound == 0.0):
        plot_min = \
            plot_data.min().loc[axis[1]] - (plot_data.min().loc[axis[1]] * 0.10)
        plot_max = \
            plot_data.max().loc[axis[1]] + (plot_data.min().loc[axis[1]] * 0.10)
        plotter.ylim(plot_min, plot_max)
    else:
        plotter.ylim(lower_bound, upper_bound)
    if len(tick_set) > 0:
        plotter.yticks(tick_set)
    
    # add average line
    plotter.axhline(plot_data[axis[1]].mean(), color='black', linewidth=2)

    # save the plot and then clear the settings so the next plot is clean
    plotter.savefig(image_file)
    plotter.clf()
    plotter.close()


def plot_player_ranking(csv_file : str = "", axis : list = [],
    upper_bound : float = 0.0, lower_bound : float = 0.0, tick_set : list = [],
    image_file : str = "", ascending: bool=False) -> None:
    plot_data = pd.read_csv(csv_file, delimiter='\t', encoding='utf-16')
    plot_data = plot_data.sort_values(axis[1], ascending=ascending)
    # sns.set_theme(font='Times New Roman')

    # determine the number of players to scale the graph accordingly
    num_players = plot_data.count().loc["Team"]
    plotter.figure(figsize=(20, num_players/4), dpi=100)

    # assign the correct Team color to each player in the list
    player_color_sorted_list = []
    for player in plot_data.loc[:,"Team"]:
        player_color_sorted_list.append(team_color_hex_codes[player])
    team_palette = sns.color_palette(player_color_sorted_list)

    # make player plots horizontal bar plots
    sns.barplot(data=plot_data, x=axis[1], y=axis[0], palette=team_palette)
    plotter.tick_params(axis='y', which='major', labelsize=12)
    plotter.tick_params(axis='x', which='major', labelsize=24)
    plotter.tight_layout()

    # determine the bounds either based on the input, or based on the data set
    if (upper_bound == 0.0) and (lower_bound == 0.0):
        plot_min = \
            plot_data.min().loc[axis[1]] - (plot_data.min().loc[axis[1]] * 0.10)
        plot_max = \
            plot_data.max().loc[axis[1]] + (plot_data.min().loc[axis[1]] * 0.10)
        
        # if the data is empty then just clear the figure and return
        if (plot_min == 0) and (plot_max == 0):
            plotter.clf()
            plotter.close()
            return
        plotter.xlim(plot_min, plot_max)
    else:
        plotter.xlim(lower_bound, upper_bound)
    if len(tick_set) > 0:
        plotter.xticks(tick_set)

    # save the figure to file and then close to save memory
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()


def plot_team_trend_set(csv_file : str = "", axis : list = [],
    upper_bound : float = 0.0, lower_bound : float = 0.0, tick_set : list = [],
    image_file : str = "") -> None:
    plot_data = pd.read_csv(csv_file, delimiter=',', encoding='utf-16')
    # sns.set_theme(font='Times New Roman')
    team_color_sorted_list = []
    season_list = []
    team_list = []
    for date in plot_data.loc[:,axis[0]]:
        if date not in season_list:
            season_list.append(date)
    plotter.figure(figsize=(len(season_list)*4, 20), dpi=100)
    for team in plot_data.loc[:,"Team"]:
        if team not in team_list:
            team_color_sorted_list.append(team_color_hex_codes[team])
            team_list.append(team)
    team_palette = sns.color_palette(team_color_sorted_list)
    plot = sns.lineplot(data=plot_data, x=str(axis[0]), y=axis[1],
        hue="Team", style="Division",palette=team_palette, marker='s')
    plot.set(yticks=tick_set)
    plotter.tick_params(axis='x', which='major', labelsize=16)
    plotter.legend(bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0)
    plotter.ylim(lower_bound, upper_bound)
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()


def plot_player_trend_set(csv_file : str = "", axis : list = [],
    upper_bound : float = 0.0, lower_bound : float = 0.0, tick_set : list = [],
    image_file : str = "", ascending: bool=False)  -> None:
    plot_data = pd.read_csv(csv_file, delimiter=',', encoding='utf-16')
    plot_data = plot_data.sort_values(axis[1], ascending=ascending)
    # sns.set_theme(font='Times New Roman')
    team_color_sorted_list = []
    season_list = []
    team_list = []
    for date in plot_data.loc[:,axis[0]]:
        if date not in season_list:
            season_list.append(date)
    plotter.figure(figsize=(len(season_list)*4, 20), dpi=100)
    for team in plot_data.loc[:,"Team"]:
        if team not in team_list:
            team_color_sorted_list.append(team_color_hex_codes[team])
            team_list.append(team)
    team_palette = sns.color_palette(team_color_sorted_list)
    if (upper_bound == 0.0) and (lower_bound == 0.0):
        plot_min = \
            plot_data.min().loc[axis[1]] - (plot_data.min().loc[axis[1]] * 0.10)
        plot_max = \
            plot_data.max().loc[axis[1]] + (plot_data.min().loc[axis[1]] * 0.10)
        
        # if the data is empty then just clear the figure and return
        if (plot_min == 0) and (plot_max == 0):
            plotter.clf()
            plotter.close()
            return
        plotter.ylim(plot_min, plot_max)
    else:
        plotter.ylim(lower_bound, upper_bound)
    plot = sns.lineplot(data=plot_data, x=str(axis[0]), y=axis[1],
        hue="Team", style=axis[2], palette=team_palette, marker='s')
    plot.set(yticks=tick_set)
    plotter.tick_params(axis='x', which='major', labelsize=16)
    plotter.legend(bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0)
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()


def plot_matches_ranking(csv_file : str = "", axis : list = [],
    tick_set : list = [], image_file : str = "", odds_list : str="") -> None:

    plot_data = pd.read_csv(csv_file, delimiter='\t', encoding='utf-16')
    # sns.set_theme(font='Times New Roman')

    # determine the number of games to scale the graph accordingly
    num_games = plot_data.count().loc["Rating"]
    chart_title = csv_file.split("/")[-1].split(".")[0]
    chart_title = chart_title + "\n" + odds_list

    # for these plots, because they are stacked, we don't want the colors to be
    # too similar or visibility will be limited.
    home_color = team_color_hex_codes[axis[0]]
    home_red = int(home_color[1:3], 16)
    home_green = int(home_color[3:5], 16)
    home_blue = int(home_color[5:-1], 16)
    
    away_color = team_color_hex_codes[axis[1]]
    away_red = int(away_color[1:3], 16)
    away_green = int(away_color[3:5], 16)
    away_blue = int(away_color[5:], 16)

    red_diff = abs(home_red - away_red)
    green_diff = abs(home_green - away_green)
    blue_diff = abs(home_blue - away_blue)

    red_diff /= 255
    green_diff /= 255
    blue_diff /= 255

    color_diff = (red_diff + green_diff + blue_diff) / 3

    if color_diff < 0.15:
        prev_away_color = away_color
        away_red = 255 - home_red
        away_green = 255 - home_green
        away_blue = 255 - home_blue
        away_color = "#{:02x}{:02x}{:02x}".format(away_red, away_green, 
            away_blue)
        print(
            "{} color ({}) and {} color ({}), too similar.".format(
                axis[0], home_color, axis[1], prev_away_color)
            + " Chaning {} color to: {}".format(axis[1], away_color)
        )
        print("diff = {}".format(color_diff))


    # make match plots stacked horizontal bar plots
    plot_data.set_index('Rating').plot(kind='barh', stacked=True,
        color=[home_color, away_color],
        figsize=(20, num_games/2), title=chart_title, xticks=tick_set,
        xlim=(-0.1, 1.1))

    plotter.tick_params(axis='y', which='major', labelsize=10)
    plotter.tick_params(axis='x', which='major', labelsize=10)

    # save the figure to file and then close to save memory
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()
