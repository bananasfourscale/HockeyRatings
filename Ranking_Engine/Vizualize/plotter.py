# import all assisting built in modules
import warnings
import os

warnings.simplefilter(action='ignore', category=FutureWarning)
import pandas as pd
import seaborn as sns

from matplotlib import pyplot as plotter

# Dark cool-grey background for every graph.  figure.facecolor is the outer
# area (the frame around the plot), axes.facecolor is the inner plot area.
# Both are set to the same tone so the whole image reads as one consistent
# colour.  At this darkness the default black text and gridlines would
# disappear, so every text/line element is explicitly set to white:
#   text.color      - the figure title and legends
#   axes.labelcolor - the X / Y axis labels ("Shot Quality", "Finishing")
#   axes.edgecolor  - the box border around the plot
#   xtick/ytick     - the tick numbers on both axes
#   grid.color      - the dashed gridlines
# The quadrant plot's per-dot labels already pick white/black via _is_dark(),
# so they need no change here.
plotter.rcParams['figure.facecolor']  = '#3a3f45'
plotter.rcParams['axes.facecolor']    = '#3a3f45'
plotter.rcParams['text.color']        = 'white'
plotter.rcParams['axes.labelcolor']   = 'white'
plotter.rcParams['axes.edgecolor']    = 'white'
plotter.rcParams['xtick.color']       = 'white'
plotter.rcParams['ytick.color']       = 'white'
plotter.rcParams['grid.color']        = 'white'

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

# ---------------------------------------------------------------------------
# team_tricode_map
# ---------------------------------------------------------------------------
# Tri-code lookup for any graph that wants short labels.  Both the full
# team name AND the API short name ("nic-name") are keyed to the same NHL
# Network three-letter tri-code, so the lookup works no matter which name
# format the incoming CSV carries.  If a team is missing from the map the
# fallback in plot_quadrant_set is the full team name.
#
# Full name          Short name        Tri-code
# ------------     ----------------   --------
team_tricode_map = {
    # full name
    'Anaheim Ducks' : 'ANA',
    'Arizona Coyotes' : 'UTA',
    'Boston Bruins' : 'BOS',
    'Buffalo Sabres' : 'BUF',
    'Calgary Flames' : 'CGY',
    'Carolina Hurricanes' : 'CAR',
    'Chicago Blackhawks' : 'CHI',
    'Colorado Avalanche' : 'COL',
    'Columbus Blue Jackets' : 'CBJ',
    'Dallas Stars' : 'DAL',
    'Detroit Red Wings' : 'DET',
    'Edmonton Oilers' : 'EDM',
    'Florida Panthers' : 'FLA',
    'Los Angeles Kings' : 'LAK',
    'Minnesota Wild' : 'MIN',
    'Montréal Canadiens' : 'MTL',
    'Nashville Predators' : 'NSH',
    'New Jersey Devils' : 'NJD',
    'New York Islanders' : 'NYI',
    'New York Rangers' : 'NYR',
    'Ottawa Senators' : 'OTT',
    'Philadelphia Flyers' : 'PHI',
    'Pittsburgh Penguins' : 'PIT',
    'San Jose Sharks' : 'SJS',
    'Seattle Kraken' : 'SEA',
    'St. Louis Blues' : 'STL',
    'Tampa Bay Lightning' : 'TBL',
    'Toronto Maple Leafs' : 'TOR',
    'Vancouver Canucks' : 'VAN',
    'Vegas Golden Knights' : 'VGK',
    'Washington Capitals' : 'WSH',
    'Winnipeg Jets' : 'WPG',
    # API short names (nic-names)
    'Ducks' : 'ANA',
    'Coyotes' : 'UTA',
    'Bruins' : 'BOS',
    'Sabres' : 'BUF',
    'Flames' : 'CGY',
    'Hurricanes' : 'CAR',
    'Blackhawks' : 'CHI',
    'Avalanche' : 'COL',
    'Blue Jackets' : 'CBJ',
    'Stars' : 'DAL',
    'Red Wings' : 'DET',
    'Oilers' : 'EDM',
    'Panthers' : 'FLA',
    'Kings' : 'LAK',
    'Wild' : 'MIN',
    'Canadiens' : 'MTL',
    'Predators' : 'NSH',
    'Devils' : 'NJD',
    'Islanders' : 'NYI',
    'Rangers' : 'NYR',
    'Senators' : 'OTT',
    'Flyers' : 'PHI',
    'Penguins' : 'PIT',
    'Sharks' : 'SJS',
    'Kraken' : 'SEA',
    'Blues' : 'STL',
    'Lightning' : 'TBL',
    'Maple Leafs' : 'TOR',
    'Canucks' : 'VAN',
    'Golden Knights' : 'VGK',
    'Capitals' : 'WSH',
    'Jets' : 'WPG',
    'Utah Hockey Club' : 'UTA',
    'Mammoth' : 'UTA',
    # legacy / expansion-era names
    'Phoenix Coyotes' : 'UTA',
    'Atlanta Thrashers' : 'ATL',
    'Winnipeg Jets (1979)' : 'WPG',
    'Hartford Whalers' : 'HFD',
    'Quebec Nordiques' : 'QUE',
    'Minnesota North Stars' : 'MNS',
    'Colorado Rockies' : 'COL',
    'Atlanta Flames' : 'ATL',
    'Kansas City Scouts' : 'KCS',
    'California Golden Seals' : 'CGS',
    'Oakland Seals' : 'OAK',
    'Cleveland Barons' : 'CLE',
    'St Louis Blues' : 'STL',
}


def plot_data_set(csv_file : str="", axis : list=[], upper_bound : float=0.0, lower_bound : float=0.0,
    tick_set : list=[], image_file : str="", ascending : bool=False, display : bool=False) -> plotter.Figure:

    plot_data = pd.read_csv(csv_file, delimiter='\t', encoding='utf-16')
    plot_data = plot_data.sort_values(axis[1], ascending=ascending)
    plotter.figure(figsize=(25, 10), dpi=100)
    team_color_sorted_list = []
    for team in plot_data.loc[:,"Team"]:
        team_color_sorted_list.append(team_color_hex_codes[team])
    team_palette = sns.color_palette(team_color_sorted_list)
    plot = sns.barplot(data=plot_data, x=axis[0], y=axis[1], palette=team_palette)
    plot.set(xticks=range(len(team_palette)))
    plot.set_xticklabels(plot.get_xticklabels(), rotation=90, horizontalalignment='center')
    plotter.tick_params(axis='x', which='major', labelsize=24)
    plotter.tight_layout()

    # determine the bounds either based on the input, or based on the data set
    if (upper_bound == 0.0) and (lower_bound == 0.0):
        plot_min = plot_data.min().loc[axis[1]] - (plot_data.min().loc[axis[1]] * 0.10)
        plot_max = plot_data.max().loc[axis[1]] + (plot_data.min().loc[axis[1]] * 0.10)
        plotter.ylim(plot_min, plot_max)
    else:
        plotter.ylim(lower_bound, upper_bound)
    if len(tick_set) > 0:
        plotter.yticks(tick_set)
    
    # add average line
    plotter.axhline(plot_data[axis[1]].mean(), color='black', linewidth=2)

    # save the plot and then clear the settings so the next plot is clean
    if display:
        return plotter.gcf()
    plotter.savefig(image_file)
    plotter.clf()
    plotter.close()


def plot_player_ranking(csv_file : str="", axis : list=[], upper_bound : float=0.0, lower_bound : float=0.0,
    tick_set : list=[], image_file : str="", ascending : bool=False, display : bool=False) -> plotter.Figure:

    plot_data = pd.read_csv(csv_file, delimiter='\t', encoding='utf-16')
    plot_data = plot_data.sort_values(axis[1], ascending=ascending)

    # determine the number of players to scale the graph accordingly.
    # saved PNGs stay unbounded; figures mounted in the window are capped so a
    # full roster (~600 players) doesn't overflow the X server pixmap
    num_players = plot_data.count().loc["Team"]
    fig_height = num_players/4 if not display else min(num_players/4, 30)
    plotter.figure(figsize=(20, fig_height), dpi=100)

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
        plot_min = plot_data.min().loc[axis[1]] - (plot_data.min().loc[axis[1]] * 0.10)
        plot_max = plot_data.max().loc[axis[1]] + (plot_data.min().loc[axis[1]] * 0.10)
        
        # if the data is empty then just clear the figure and return
        if (plot_min == 0) and (plot_max == 0):
            # for the save path: clear and return nothing
            # for the display path: return the (empty) figure so the window
            # can mount it -- do NOT clf/close here, gcf() would create a
            # second figure and leak the first one
            if display:
                return plotter.gcf()
            plotter.clf()
            plotter.close()
            return None

        plotter.xlim(plot_min, plot_max)
    else:
        plotter.xlim(lower_bound, upper_bound)
    if len(tick_set) > 0:
        plotter.xticks(tick_set)

    # save the figure to file and then close to save memory
    if display:
        return plotter.gcf()
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()


def plot_team_trend_set(csv_file : str="", axis : list=[], upper_bound : float=0.0, lower_bound : float=0.0,
    tick_set : list=[], image_file : str="", display : bool=False) -> plotter.Figure:

    plot_data = pd.read_csv(csv_file, delimiter=',', encoding='utf-16')
    team_color_sorted_list = []
    season_list = []
    team_list = []
    for date in plot_data.loc[:,axis[0]]:
        if date not in season_list:
            season_list.append(date)
    # saved PNGs stay unbounded so the full season is readable; only figures
    # mounted in the window get capped -- a ~170-date season would otherwise
    # produce a ~700-inch-wide figure whose pixmap overflows the X server
    # (BadValue on X_CreatePixmap)
    fig_width = min(len(season_list)*4, 24) if display else len(season_list)*4
    plotter.figure(figsize=(fig_width, 20), dpi=100)
    for team in plot_data.loc[:,"Team"]:
        if team not in team_list:
            team_color_sorted_list.append(team_color_hex_codes[team])
            team_list.append(team)
    team_palette = sns.color_palette(team_color_sorted_list)
    plot = sns.lineplot(data=plot_data, x=str(axis[0]), y=axis[1], hue="Team", style="Division",palette=team_palette,
        marker='s')
    plot.set(yticks=tick_set)
    plotter.tick_params(axis='x', which='major', labelsize=16)
    plotter.legend(bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0)
    plotter.ylim(lower_bound, upper_bound)
    if display:
        return plotter.gcf()
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()


def plot_player_trend_set(csv_file : str="", axis : list=[], upper_bound : float=0.0, lower_bound : float=0.0,
    tick_set : list=[], image_file : str="", ascending : bool=False, display : bool=False) -> plotter.Figure:

    plot_data = pd.read_csv(csv_file, delimiter=',', encoding='utf-16')
    plot_data = plot_data.sort_values(axis[1], ascending=ascending)
    team_color_sorted_list = []
    season_list = []
    team_list = []
    for date in plot_data.loc[:,axis[0]]:
        if date not in season_list:
            season_list.append(date)
    # same rule as plot_team_trend_set: unbounded for saved PNGs, capped for
    # figures returned to the window (display=True)
    fig_width = min(len(season_list)*4, 24) if display else len(season_list)*4
    plotter.figure(figsize=(fig_width, 20), dpi=100)
    for team in plot_data.loc[:,"Team"]:
        if team not in team_list:
            team_color_sorted_list.append(team_color_hex_codes[team])
            team_list.append(team)
    team_palette = sns.color_palette(team_color_sorted_list)
    if (upper_bound == 0.0) and (lower_bound == 0.0):
        plot_min = plot_data.min().loc[axis[1]] - (plot_data.min().loc[axis[1]] * 0.10)
        plot_max = plot_data.max().loc[axis[1]] + (plot_data.min().loc[axis[1]] * 0.10)
        
        # if the data is empty then just clear the figure and return
        if (plot_min == 0) and (plot_max == 0):
            if display:
                return plotter.gcf()
            plotter.clf()
            plotter.close()
            return None

        plotter.ylim(plot_min, plot_max)
    else:
        plotter.ylim(lower_bound, upper_bound)
    plot = sns.lineplot(data=plot_data, x=str(axis[0]), y=axis[1], hue="Team", style=axis[2], palette=team_palette,
        marker='s')
    plot.set(yticks=tick_set)
    plotter.tick_params(axis='x', which='major', labelsize=16)
    plotter.legend(bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0)
    if display:
        return plotter.gcf()
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()


def plot_matches_ranking(csv_file : str="", axis : list=[], tick_set : list=[], image_file : str="",
    odds_list : str="", display : bool=False) -> plotter.Figure:

    plot_data = pd.read_csv(csv_file, delimiter='\t', encoding='utf-16')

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
        away_color = "#{:02x}{:02x}{:02x}".format(away_red, away_green, away_blue)
        print(
            "{} color ({}) and {} color ({}), too similar.".format( axis[0], home_color, axis[1], prev_away_color) +
            " Chaning {} color to: {}".format(axis[1], away_color)
        )
        print("diff = {}".format(color_diff))


    # saved PNGs stay unbounded; figures mounted in the window are capped so a
    # full season (1312 games) doesn't overflow the X server pixmap
    fig_height = num_games/2 if not display else min(num_games/2, 30)

    # make match plots stacked horizontal bar plots
    plot_data.set_index('Rating').plot(kind='barh', stacked=True, color=[home_color, away_color],
        figsize=(20, fig_height), title=chart_title, xticks=tick_set, xlim=(-0.1, 1.1))

    plotter.tick_params(axis='y', which='major', labelsize=10)
    plotter.tick_params(axis='x', which='major', labelsize=10)

    # save the figure to file and then close to save memory
    if display:
        return plotter.gcf()
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()


def _is_dark(hex_code : str="#000000") -> bool:
    """Return True if a hex colour is dark enough that white text is more
    legible than black text on top of it.  Simple Rec.601 luminance check
    (same 0-1 space as the colour-diff logic already in this module)."""
    hex_code = hex_code.lstrip('#')
    r = int(hex_code[0:2], 16) / 255.0
    g = int(hex_code[2:4], 16) / 255.0
    b = int(hex_code[4:6], 16) / 255.0

    # below ~0.45 treat as dark
    return (0.299 * r + 0.587 * g + 0.114 * b) < 0.45


# ---------------------------------------------------------------------------
# plot_quadrant_set
# ---------------------------------------------------------------------------
# A generic two-axis "quadrant dot" graph.  Every point is a labelled dot
# (the label sits inside the dot, so the dot is sized large enough to fit
# the text) coloured by the existing team palette.  Dot labels use tri-codes
# by default (ANA, BOS, …) because full team names are too long for the dot.
# The frame is padded to -0.1 / 1.1 so dots at the extreme corners are not
# clipped to semicircles.
#
# It is metric-agnostic: you feed it two per-team metric CSVs and it plots
# team vs team on the two axes, with the 0.5 / 0.5 grid lines splitting the
# four quadrants.
#
# Designed to be enqueued exactly like every other plotter:
#     plotting_queue.put((plot_quadrant_set, (args...)))
#
# For the finishing / shot-quality case:
#     x = shot_quality corrected, y = finishing corrected.
#     Quadrants:
#         top-left     low  quality  / high finishing  ("make the tough ones")
#         top-right    high quality  / high finishing  ("elite at both")
#         bottom-left  low  quality  / low  finishing  ("genuinely weak")
#         bottom-right high quality  / low  finishing  ("flood the zone")
def plot_quadrant_set(x_csv : str="", y_csv : str="", x_axis_label : str="", y_axis_label : str="", title : str="",
    image_file : str="", use_tricodes : bool=True, display : bool=False, x_label_override : dict={},
    y_label_override : dict={}, dot_scale : float=0.75) -> plotter.Figure:

    # ------------------------------------------------------------------
    # 1. Load the two per-team metric columns and join on team name.
    #    write_out_file CSVs are two-column, UTF-16, tab delimited, team
    #    name in column 0 and the value in column 1.
    # ------------------------------------------------------------------
    x_data = pd.read_csv(x_csv, delimiter='\t', encoding='utf-16')
    y_data = pd.read_csv(y_csv, delimiter='\t', encoding='utf-16')
    x_data.columns = ['Team', 'x']
    y_data.columns = ['Team', 'y']
    plot_data = x_data.merge(y_data, on='Team', how='inner')

    if plot_data.empty:
        # nothing to draw
        if display:
            # return the current (empty) figure so the window can mount it;
            # clf/close here would leak it and force gcf() to make a new one
            return plotter.gcf()
        plotter.clf()
        plotter.close()
        return None

    # ------------------------------------------------------------------
    # 2. Build the label for each team.  Priority:
    #       x_label_override > y_label_override > tricode > full name
    #    use_tricodes=False forces the full team name (unless overridden).
    # ------------------------------------------------------------------
    labels = {}
    for t in plot_data['Team']:
        if t in x_label_override:
            labels[t] = x_label_override[t]
        elif t in y_label_override:
            labels[t] = y_label_override[t]
        elif use_tricodes and t in team_tricode_map:
            labels[t] = team_tricode_map[t]
        else:
            labels[t] = t

    # ------------------------------------------------------------------
    # 3. Figure + axes.  Near-square so the quadrants read as quadrants.
    # ------------------------------------------------------------------
    plotter.figure(figsize=(14, 11), dpi=100)
    ax = plotter.gca()

    # ------------------------------------------------------------------
    # 4. Axis limits.  Both metrics are sigmoid-corrected into [0, 1].
    #    Pad to -0.1 / 1.1 so dots at the extreme corners (the best and
    #    worst team on each axis) are not clipped to semicircles.
    # ------------------------------------------------------------------
    ax.set_xlim(-0.1, 1.1)
    ax.set_ylim(-0.1, 1.1)
    ax.grid(True, linestyle='--', alpha=0.3)

    # ------------------------------------------------------------------
    # 5. The quadrant divider lines at 0.5.
    # ------------------------------------------------------------------
    ax.axhline(0.5, color='black', linewidth=1.5, alpha=0.6)
    ax.axvline(0.5, color='black', linewidth=1.5, alpha=0.6)

    # ------------------------------------------------------------------
    # 6. Draw one dot per team with the label inside it.  The dot is a
    #    large circle; the label is centred in it.  A thin outline keeps
    #    overlapping dots distinguishable.  Font and dot both scale with
    #    dot_scale so the text always fits the dot.
    # ------------------------------------------------------------------
    base_font = 9.0 * dot_scale
    base_dot = 1500.0 * dot_scale ** 2   # scatter marker area in pts^2

    for _, row in plot_data.iterrows():
        team = row['Team']
        x_val = float(row['x'])
        y_val = float(row['y'])
        color = team_color_hex_codes.get(team, '#888888')
        txt_color = '#FFFFFF' if _is_dark(color) else '#000000'
        ax.scatter(x_val, y_val, s=base_dot, c=color, edgecolors='black', linewidth=0.8, zorder=3)
        ax.text(x_val, y_val, labels[team], ha='center', va='center',
                zorder=4, fontsize=base_font, color=txt_color,
                fontweight='bold')

    # ------------------------------------------------------------------
    # 7. Axis labels, ticks and title.
    # ------------------------------------------------------------------
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel(x_axis_label, fontsize=16)
    ax.set_ylabel(y_axis_label, fontsize=16)
    plotter.tick_params(axis='both', which='major', labelsize=12)
    if title:
        plotter.title(title, fontsize=18)
    plotter.tight_layout()

    # display mode: hand the live figure back to the caller (graphing window
    # mounts it in a FigureCanvasTkAgg) -- no save, no makedirs, no close
    if display:
        return plotter.gcf()

    # save, then clear so the next plot in the worker starts clean
    os.makedirs(os.path.dirname(image_file), exist_ok=True)
    plotter.savefig(image_file, bbox_inches='tight')
    plotter.clf()
    plotter.close()
