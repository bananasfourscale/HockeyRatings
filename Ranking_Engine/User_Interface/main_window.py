import os
import tkinter as tk
from tkinter import ttk
from tkinter.ttk import Progressbar
from typing import Callable

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from Ranking_Engine.Configuration.weights import (
    defenseman_weights,
    forward_weights,
    get_season,
    goalie_weights,
    team_weights,
    update_defenseman_weights,
    update_forward_weights,
    update_goalie_weights,
    update_team_weights,
)
from Ranking_Engine.Vizualize.plotter import (
    plot_data_set,
    plot_player_ranking,
    plot_quadrant_set,
    plot_team_trend_set,
)

# Static paths the season-availability probe checks (kept here, in the UI layer,
# so the data_base_writter module is not involved in the color logic).
_DATABASE_PATH = 'Database_Files/'
_TREND_CANARY = 'Output_Files/Team_Files/Trend_Files/{}/Reg_Season_rating_score.csv'

main_window = tk.Tk()


widget_links = {
    'main-frame' : '.main-frame1',
    'welcome-text' : '.main-frame1.welcome-textbox',
    'eye-test-text' : '.main-frame1.eye-test-textbox',
    'eye-test-entry' : '.main-frame1.eye-test-file-entry',
    'season-entry' : '.main-frame1.season-entry',
    'game-data-button' : '.main-frame1.game-data-button',
    'progress-frame' : '.progress-frame',
    'progress-bar' : '.progress-frame.progress-bar',
    'progress-textbox' : '.progress-frame.progress-textbox'
}


def get_main_window() -> tk.Tk:

    return main_window


def _on_main_window_close() -> None:
    """Clean shutdown: close any lingering matplotlib figures, then destroy
    the main window so the mainloop() in run_main_program returns and the
    process exits without hanging on a stale figure manager."""
    try:
        from matplotlib import pyplot as mpl_pylab
        mpl_pylab.close("all")
    except Exception:
        pass
    main_window.destroy()


def get_widget(widget_name : str='') -> str:
    try:

        return main_window.nametowidget(widget_links[widget_name])
    except KeyError:

        return ''
    

def display_error_window(error_text : str='', error_code : int=0) -> None:
    error_window = tk.Tk()
    height=error_window.winfo_screenheight()/4
    width=error_window.winfo_screenwidth()/4
    error_window.geometry('{}x{}'.format(int(width), int(height)))
    error_frame = tk.Frame(master=error_window, name="error-frame1",
        background="red", width=error_window.winfo_screenwidth(),
        height=error_window.winfo_screenheight()
    )
    error_text = tk.Label(master=error_frame, name="error-textbox",
        text=error_text + ":" + str(error_code), background="red",
        foreground="black", 
    )
    error_text.pack()
    error_frame.pack(fill=tk.BOTH, expand=True)
    tk.mainloop()
    

def check_team_weights(weight_list : list=[]) -> None:
    if sum(weight_list) != 1.0:
        display_error_window("Weights do not sum to 1.0", sum(weight_list))
    update_team_weights(weight_list)


def check_goalie_weights(weight_list : list=[]) -> None:
    if sum(weight_list) != 1.0:
        display_error_window("Weights do not sum to 1.0", sum(weight_list))
    update_goalie_weights(weight_list)


def check_forward_weights(weight_list : list=[]) -> None:
    if sum(weight_list) != 1.0:
        display_error_window("Weights do not sum to 1.0", sum(weight_list))
    update_forward_weights(weight_list)


def check_defenseman_weights(weight_list : list=[]) -> None:
    if sum(weight_list) != 1.0:
        display_error_window("Weights do not sum to 1.0", sum(weight_list))
    update_defenseman_weights(weight_list)


def edit_team_weights_window() -> None:
    team_weight_window = tk.Tk()
    height=team_weight_window.winfo_screenheight()/4
    width=team_weight_window.winfo_screenwidth()/4
    team_weight_window.geometry('{}x{}'.format(int(width), int(height)))

    team_weights_frame = tk.Frame(master=team_weight_window, name="main-frame1",
        background="black", width=team_weight_window.winfo_screenwidth(),
        height=team_weight_window.winfo_screenheight()/2
    )

    # clutch weight pack
    clutch_weight_text = tk.Label(master=team_weights_frame, name="clutch-textbox",
                                 text="Clutch Rating", background="black", foreground="white")
    clutch_weight_text.pack()
    clutch_weight_entry = tk.Entry(master=team_weights_frame, name="clutch-entry" )
    clutch_weight_entry.insert(0, team_weights['clutch_weight'])
    clutch_weight_entry.pack()

    # defensive weight pack
    defensive_weight_text = tk.Label(master=team_weights_frame,
        name="defensive-textbox", text="Defensive Rating", background="black",
        foreground="white", 
    )
    defensive_weight_text.pack()
    defensive_weight_entry = tk.Entry(master=team_weights_frame, name="defensive-entry" )
    defensive_weight_entry.insert(0, team_weights['defensive_weight'])
    defensive_weight_entry.pack()

    # offensive weight pack
    offensive_weight_text = tk.Label(master=team_weights_frame,
        name="offensive-textbox", text="Offensive Rating", background="black",
        foreground="white", 
    )
    offensive_weight_text.pack()
    offensive_weight_entry = tk.Entry(master=team_weights_frame, name="offensive-entry" )
    offensive_weight_entry.insert(0, team_weights['offensive_weight'])
    offensive_weight_entry.pack()

    # recent form pack
    recent_form_weight_text = tk.Label(master=team_weights_frame,
        name="recent-form-textbox", text="Recent Form Rating", background="black",
        foreground="white", 
    )
    recent_form_weight_text.pack()
    recent_form_weight_entry = tk.Entry(master=team_weights_frame, name="recent-form-entry" )
    recent_form_weight_entry.insert(0, team_weights['recent_form_weight'])
    recent_form_weight_entry.pack()

    # sos weight pack
    sos_weight_text = tk.Label(master=team_weights_frame,
        name="sos-textbox", text="Strength of Schedule Rating",
        background="black", foreground="white"
    )
    sos_weight_text.pack()
    sos_weight_entry = tk.Entry(master=team_weights_frame, name="sos-entry" )
    sos_weight_entry.insert(0, team_weights['strength_of_schedule_weight'])
    sos_weight_entry.pack()

    # submit button
    submit_button = tk.Button(master=team_weights_frame, name="submit-button",
        text="Submit",
        command=lambda : check_team_weights(
            [
                float(clutch_weight_entry.get()),
                float(defensive_weight_entry.get()),
                float(offensive_weight_entry.get()),
                float(recent_form_weight_entry.get()),
                float(sos_weight_entry.get())
            ]
        ),
        background='orange', foreground='black'
    )
    submit_button.pack()

    team_weights_frame.pack(expand=True, fill=tk.BOTH)
    team_weight_window.update()


def edit_goalie_weights_window() -> None:
    goalie_weight_window = tk.Tk()
    height=goalie_weight_window.winfo_screenheight()/4
    width=goalie_weight_window.winfo_screenwidth()/4
    goalie_weight_window.geometry('{}x{}'.format(int(width), int(height)))

    goalie_weights_frame = tk.Frame(master=goalie_weight_window,
        name="main-frame1", background="black",
        width=goalie_weight_window.winfo_screenwidth(),
        height=goalie_weight_window.winfo_screenheight()/2
    )

    # clutch weight pack
    utilization_weight_text = tk.Label(master=goalie_weights_frame,
        name="utilization-textbox", text="Utilization Rating",
        background="black", foreground="white", 
    )
    utilization_weight_text.pack()
    utilization_weight_entry = tk.Entry(master=goalie_weights_frame, name="utilization-entry" )
    utilization_weight_entry.insert(0, goalie_weights['utilization_weight'])
    utilization_weight_entry.pack()

    # discipline weight pack
    discipline_weight_text = tk.Label(master=goalie_weights_frame,
        name="discipline-textbox", text="Discipline Rating", background="black",
        foreground="white", 
    )
    discipline_weight_text.pack()
    discipline_weight_entry = tk.Entry(master=goalie_weights_frame, name="discipline-entry" )
    discipline_weight_entry.insert(0, goalie_weights['discipline_weight'])
    discipline_weight_entry.pack()

    # save_percentage weight pack
    save_percentage_weight_text = tk.Label(master=goalie_weights_frame,
        name="save-percentage-textbox", text="Save% Rating", background="black",
        foreground="white", 
    )
    save_percentage_weight_text.pack()
    save_percentage_weight_entry = tk.Entry(master=goalie_weights_frame, name="save-percentage-entry" )
    save_percentage_weight_entry.insert(0, goalie_weights['save_percentage_weight'])
    save_percentage_weight_entry.pack()

    # goals against pack
    goals_against_weight_text = tk.Label(master=goalie_weights_frame,
        name="goals-against-textbox", text="Goals Against Rating",
        background="black", foreground="white", 
    )
    goals_against_weight_text.pack()
    goals_against_weight_entry = tk.Entry(master=goalie_weights_frame, name="goals-against-entry" )
    goals_against_weight_entry.insert(0, goalie_weights['goals_against_weight'])
    goals_against_weight_entry.pack()

    # save_consitency weight pack
    save_consitency_weight_text = tk.Label(master=goalie_weights_frame,
        name="save-consitency-textbox", text="Save Consitency Rating",
        background="black", foreground="white"
    )
    save_consitency_weight_text.pack()
    save_consitency_weight_entry = tk.Entry(master=goalie_weights_frame, name="save-consitency-entry" )
    save_consitency_weight_entry.insert(0, goalie_weights['save_consitency_weight'])
    save_consitency_weight_entry.pack()

    # submit button
    submit_button = tk.Button(master=goalie_weights_frame, name="submit-button",
        text="Submit",
        command=lambda : check_goalie_weights(
            [
                float(utilization_weight_entry.get()),
                float(discipline_weight_entry.get()),
                float(save_percentage_weight_entry.get()),
                float(goals_against_weight_entry.get()),
                float(save_consitency_weight_entry.get())
            ]
        ),
        background='orange', foreground='black'
    )
    submit_button.pack()

    goalie_weights_frame.pack(expand=True, fill=tk.BOTH)
    goalie_weight_window.update()


def edit_forward_weights_window() -> None:
    forward_weight_window = tk.Tk()
    height=forward_weight_window.winfo_screenheight()/2
    width=forward_weight_window.winfo_screenwidth()/4
    forward_weight_window.geometry('{}x{}'.format(int(width), int(height)))

    forward_weights_frame = tk.Frame(master=forward_weight_window,
        name="main-frame1", background="black",
        width=forward_weight_window.winfo_screenwidth(),
        height=forward_weight_window.winfo_screenheight()/2
    )

    # utilization weight pack
    utilization_weight_text = tk.Label(master=forward_weights_frame,
        name="utilization-textbox", text="Utilization Rating",
        background="black", foreground="white", 
    )
    utilization_weight_text.pack()
    utilization_weight_entry = tk.Entry(master=forward_weights_frame, name="utilization-entry" )
    utilization_weight_entry.insert(0, forward_weights['utilization_weight'])
    utilization_weight_entry.pack()

    # hits weight pack
    hits_weight_text = tk.Label(master=forward_weights_frame, name="hits-textbox",
                                  text="Hits Rating", background="black", foreground="white")
    hits_weight_text.pack()
    hits_weight_entry = tk.Entry(master=forward_weights_frame, name="hits-entry" )
    hits_weight_entry.insert(0, forward_weights['hits_weight'])
    hits_weight_entry.pack()

    # discipline weight pack
    discipline_weight_text = tk.Label(master=forward_weights_frame,
        name="discipline-textbox", text="Discipline Rating", background="black",
        foreground="white", 
    )
    discipline_weight_text.pack()
    discipline_weight_entry = tk.Entry(master=forward_weights_frame, name="discipline-entry" )
    discipline_weight_entry.insert(0, forward_weights['discipline_weight'])
    discipline_weight_entry.pack()

    # shot_blocking weight pack
    shot_blocking_weight_text = tk.Label(master=forward_weights_frame,
        name="shot-blocking-textbox", text="Shot Blocking Rating",
        background="black", foreground="white", 
    )
    shot_blocking_weight_text.pack()
    shot_blocking_weight_entry = tk.Entry(master=forward_weights_frame, name="shot-blocking-entry" )
    shot_blocking_weight_entry.insert(0, forward_weights['shot_blocking_weight'])
    shot_blocking_weight_entry.pack()

    # plus minus pack
    plus_minus_weight_text = tk.Label(master=forward_weights_frame,
        name="plus-minus-textbox", text="Plus Minus Rating",
        background="black", foreground="white", 
    )
    plus_minus_weight_text.pack()
    plus_minus_weight_entry = tk.Entry(master=forward_weights_frame, name="plus-minus-entry" )
    plus_minus_weight_entry.insert(0, forward_weights['plus_minus_weight'])
    plus_minus_weight_entry.pack()

    # points weight pack
    points_weight_text = tk.Label(master=forward_weights_frame, name="points-textbox", text="Points Rating",
        background="black", foreground="white" )
    points_weight_text.pack()
    points_weight_entry = tk.Entry(master=forward_weights_frame, name="points-entry" )
    points_weight_entry.insert(0, forward_weights['points_weight'])
    points_weight_entry.pack()

    # takeaways weight pack
    takeaways_weight_text = tk.Label(master=forward_weights_frame, name="takeaways-textbox", text="Takeaways",
        background="black", foreground="white" )
    takeaways_weight_text.pack()
    takeaways_weight_entry = tk.Entry(master=forward_weights_frame, name="takeaways-entry" )
    takeaways_weight_entry.insert(0, forward_weights['takeaways_weight'])
    takeaways_weight_entry.pack()

    # contribution weight pack
    contribution_weight_text = tk.Label(master=forward_weights_frame,
        name="contribution-textbox", text="Contribution",
        background="black", foreground="white"
    )
    contribution_weight_text.pack()
    contribution_weight_entry = tk.Entry(master=forward_weights_frame, name="contribution-entry" )
    contribution_weight_entry.insert(0, forward_weights['contribution_weight'])
    contribution_weight_entry.pack()

    # multipoint weight pack
    multipoint_weight_text = tk.Label(master=forward_weights_frame,
        name="multipoint-textbox", text="Multipoint",
        background="black", foreground="white"
    )
    multipoint_weight_text.pack()
    multipoint_weight_entry = tk.Entry(master=forward_weights_frame, name="multipoint-entry" )
    multipoint_weight_entry.insert(0, forward_weights['multipoint_weight'])
    multipoint_weight_entry.pack()

    # submit button
    submit_button = tk.Button(master=forward_weights_frame,
        name="submit-button", text="Submit",
        command=lambda : check_forward_weights(
            [
                float(utilization_weight_entry.get()),
                float(hits_weight_entry.get()),
                float(discipline_weight_entry.get()),
                float(shot_blocking_weight_entry.get()),
                float(plus_minus_weight_entry.get()),
                float(points_weight_entry.get()),
                float(takeaways_weight_entry.get()),
                float(contribution_weight_entry.get()),
                float(multipoint_weight_entry.get())
            ]
        ),
        background='orange', foreground='black'
    )
    submit_button.pack()

    forward_weights_frame.pack(expand=True, fill=tk.BOTH)
    forward_weight_window.update()


def edit_defenseman_weights_window() -> None:
    defenseman_weight_window = tk.Tk()
    height=defenseman_weight_window.winfo_screenheight()/2
    width=defenseman_weight_window.winfo_screenwidth()/4
    defenseman_weight_window.geometry('{}x{}'.format(int(width), int(height)))

    defenseman_weights_frame = tk.Frame(master=defenseman_weight_window,
        name="main-frame1", background="black",
        width=defenseman_weight_window.winfo_screenwidth(),
        height=defenseman_weight_window.winfo_screenheight()/2
    )

    # utilization weight pack
    utilization_weight_text = tk.Label(master=defenseman_weights_frame,
        name="utilization-textbox", text="Utilization Rating",
        background="black", foreground="white", 
    )
    utilization_weight_text.pack()
    utilization_weight_entry = tk.Entry(master=defenseman_weights_frame, name="utilization-entry" )
    utilization_weight_entry.insert(0, defenseman_weights['utilization_weight'])
    utilization_weight_entry.pack()

    # hits weight pack
    hits_weight_text = tk.Label(master=defenseman_weights_frame, name="hits-textbox",
                                  text="Hits Rating", background="black", foreground="white")
    hits_weight_text.pack()
    hits_weight_entry = tk.Entry(master=defenseman_weights_frame, name="hits-entry" )
    hits_weight_entry.insert(0, defenseman_weights['hits_weight'])
    hits_weight_entry.pack()

    # discipline weight pack
    discipline_weight_text = tk.Label(master=defenseman_weights_frame,
        name="discipline-textbox", text="Discipline Rating", background="black",
        foreground="white", 
    )
    discipline_weight_text.pack()
    discipline_weight_entry = tk.Entry(master=defenseman_weights_frame, name="discipline-entry" )
    discipline_weight_entry.insert(0, defenseman_weights['discipline_weight'])
    discipline_weight_entry.pack()

    # shot_blocking weight pack
    shot_blocking_weight_text = tk.Label(master=defenseman_weights_frame,
        name="shot-blocking-textbox", text="Shot Blocking Rating",
        background="black", foreground="white", 
    )
    shot_blocking_weight_text.pack()
    shot_blocking_weight_entry = tk.Entry(master=defenseman_weights_frame, name="shot-blocking-entry" )
    shot_blocking_weight_entry.insert(0, defenseman_weights['shot_blocking_weight'])
    shot_blocking_weight_entry.pack()

    # plus minus pack
    plus_minus_weight_text = tk.Label(master=defenseman_weights_frame,
        name="plus-minus-textbox", text="Plus Minus Rating",
        background="black", foreground="white", 
    )
    plus_minus_weight_text.pack()
    plus_minus_weight_entry = tk.Entry(master=defenseman_weights_frame, name="plus-minus-entry" )
    plus_minus_weight_entry.insert(0, defenseman_weights['plus_minus_weight'])
    plus_minus_weight_entry.pack()

    # points weight pack
    points_weight_text = tk.Label(master=defenseman_weights_frame,
        name="points-textbox", text="Points Rating",
        background="black", foreground="white"
    )
    points_weight_text.pack()
    points_weight_entry = tk.Entry(master=defenseman_weights_frame, name="points-entry" )
    points_weight_entry.insert(0, defenseman_weights['points_weight'])
    points_weight_entry.pack()

    # takeaways weight pack
    takeaways_weight_text = tk.Label(master=defenseman_weights_frame,
        name="takeaways-textbox", text="Takeaways",
        background="black", foreground="white"
    )
    takeaways_weight_text.pack()
    takeaways_weight_entry = tk.Entry(master=defenseman_weights_frame, name="takeaways-entry" )
    takeaways_weight_entry.insert(0, defenseman_weights['takeaways_weight'])
    takeaways_weight_entry.pack()

    # contribution weight pack
    contribution_weight_text = tk.Label(master=defenseman_weights_frame,
        name="contribution-textbox", text="Contribution",
        background="black", foreground="white"
    )
    contribution_weight_text.pack()
    contribution_weight_entry = tk.Entry(master=defenseman_weights_frame, name="contribution-entry" )
    contribution_weight_entry.insert(0, defenseman_weights['contribution_weight'])
    contribution_weight_entry.pack()

    # multipoint weight pack
    multipoint_weight_text = tk.Label(master=defenseman_weights_frame,
        name="multipoint-textbox", text="Multipoint",
        background="black", foreground="white"
    )
    multipoint_weight_text.pack()
    multipoint_weight_entry = tk.Entry(master=defenseman_weights_frame, name="multipoint-entry" )
    multipoint_weight_entry.insert(0, defenseman_weights['multipoint_weight'])
    multipoint_weight_entry.pack()

    # submit button
    submit_button = tk.Button(master=defenseman_weights_frame,
        name="submit-button", text="Submit",
        command=lambda : check_defenseman_weights(
            [
                float(utilization_weight_entry.get()),
                float(hits_weight_entry.get()),
                float(discipline_weight_entry.get()),
                float(shot_blocking_weight_entry.get()),
                float(plus_minus_weight_entry.get()),
                float(points_weight_entry.get()),
                float(takeaways_weight_entry.get()),
                float(contribution_weight_entry.get()),
                float(multipoint_weight_entry.get())
            ]
        ),
        background='orange', foreground='black'
    )
    submit_button.pack()

    defenseman_weights_frame.pack(expand=True, fill=tk.BOTH)
    defenseman_weight_window.update()


def _season_data_status(season : str="") -> tuple:
    """Probe disk for a season's data. Returns (match_data, trend_data).

    match_data: Database_Files/<season>/ exists and holds at least one game file
    trend_data: the season's canary trend file exists (in the season subfolder,
                or flat in Trend_Files/ until the engine is re-run)
    """
    season = season.strip()
    if not season:
        season = get_season()

    db_dir = _DATABASE_PATH + season
    match_data = False
    if os.path.isdir(db_dir):
        for date_dir in os.listdir(db_dir):
            full_date_dir = os.path.join(db_dir, date_dir)
            if not os.path.isdir(full_date_dir):
                continue
            if any(os.path.isfile(os.path.join(full_date_dir, f)) for f in os.listdir(full_date_dir)):
                match_data = True
                break

    trend_data = os.path.isfile(_TREND_CANARY.format(season))

    return match_data, trend_data


def _on_season_change(event : object=None) -> None:
    entry = main_window.nametowidget(widget_links['season-entry'])
    match_data, trend_data = _season_data_status(entry.get())
    if match_data and trend_data:
        entry.config(bg='lawn green')
    elif match_data:
        entry.config(bg='gold')
    else:
        entry.config(bg='red')


# Team metrics that have a corrected instance file under Instance_Files/<season>/,
# in the order they appear in the graphing window's metric dropdown.
# Team metrics that produce base/corrected/trend files (name, display_label).
# File naming: Reg_Season_{name}_base.csv, _corrected.csv, _trend.csv
_GRAPHING_TEAM_METRICS = [
    ("clutch", "Clutch"),
    ("finishing", "Finishing"),
    ("goal_differential", "Goal Differential"),
    ("penalty_kill", "Penalty Kill"),
    ("power_play", "Power Play"),
    ("recent_form", "Recent Form"),
    ("shot_differential", "Shot Differential"),
    ("shot_quality", "Shot Quality"),
    ("strength_of_schedule", "Strength of Schedule"),
]

# Player metrics that produce base/corrected files per position.
# File naming: Reg_Season_{Position}_{name}_base.csv, _corrected.csv
_GRAPHING_PLAYER_METRICS = [
    ("blocks", "Blocked Shots"),
    ("contributing_games", "Contributing Games"),
    ("discipline", "Discipline"),
    ("goals_against", "Goals Against"),
    ("hitting", "Hitting"),
    ("multipoint_games", "Multipoint Games"),
    ("plus_minus", "Plus Minus"),
    ("save_consistency", "Save Consistency"),
    ("save_percentage", "Save Percentage"),
    ("total_points", "Total Points"),
    ("turnovers", "Turnovers"),
    ("utilization", "Utilization"),
]

# Player positions and their file-name group label
_GRAPHING_PLAYER_POSITIONS = [
    ("C", "Forward"),
    ("D", "Defensemen"),
    ("G", "Goalies"),
]

def _graphing_build_figure(category : str="", graph_type : str="", metric_index : int=0,
    position_index : int=0, season : str="") -> object:
    """Build (and return) a live matplotlib Figure for the chosen graph.

    Runs on the caller's thread so the returned Figure is bound to the window's
    Tk interpreter -- the plotter functions with display=True return the figure
    without closing it, and FigureCanvasTkAgg mounts it in place.
    """
    season = season.strip() or get_season()

    # --- Supplimental (hard-coded multi-metric graphs) ---
    if category == "Supplimental":
        if graph_type == "Finishing vs Shot Quality":
            fin_csv = "Output_Files/Team_Files/Instance_Files/{}/Reg_Season_finishing_corrected.csv".format(season)
            sq_csv = "Output_Files/Team_Files/Instance_Files/{}/Reg_Season_shot_quality_corrected.csv".format(season)
            if not (os.path.isfile(fin_csv) and os.path.isfile(sq_csv)):
                return None
            return plot_quadrant_set(
                fin_csv, sq_csv, "Finishing", "Shot Quality", "Finishing vs Shot Quality",
                image_file="", display=True
            )
        return None

    # --- Team graphs ---
    if category == "Team":
        if metric_index < 0 or metric_index >= len(_GRAPHING_TEAM_METRICS):
            metric_index = 0
        metric_name, metric_label = _GRAPHING_TEAM_METRICS[metric_index]

        if graph_type == "Trend":
            csv_file = "Output_Files/Team_Files/Trend_Files/{}/Reg_Season_{}_trend.csv".format(season, metric_name)
            if not os.path.isfile(csv_file):
                return None
            return plot_team_trend_set(
                csv_file, ["Rating Date", metric_name + "_Trend"], 1.1, -0.1, [],
                image_file="", display=True
            )

        if graph_type == "Uncorrected":
            csv_file = "Output_Files/Team_Files/Instance_Files/{}/Reg_Season_{}_base.csv".format(season, metric_name)
            if not os.path.isfile(csv_file):
                return None
            return plot_data_set(
                csv_file, ["Team", metric_name + "Base"], 1.0, 0.0, [],
                image_file="", display=True
            )

        if graph_type == "Corrected":
            csv_file = "Output_Files/Team_Files/Instance_Files/{}/Reg_Season_{}_corrected.csv".format(
                season, metric_name)
            if not os.path.isfile(csv_file):
                return None
            return plot_data_set(
                csv_file, ["Team", metric_name + "Corrected"], 1.1, -0.1, [],
                image_file="", display=True
            )
        return None

    # --- Player graphs ---
    if category == "Player":
        if position_index < 0 or position_index >= len(_GRAPHING_PLAYER_POSITIONS):
            position_index = 0
        position_code, position_group = _GRAPHING_PLAYER_POSITIONS[position_index]
        # CSV column header: "Goalie" for goalies, "Forward"/"Defensemen" otherwise
        player_col = "Goalie" if position_group == "Goalies" else position_group

        if graph_type == "Total Rating":
            csv_file = "Output_Files/Player_Files/Instance_Files/{}/Reg_Season_{}_Total_Rating.csv".format(
                season, player_col)
            if not os.path.isfile(csv_file):
                return None
            return plot_player_ranking(csv_file, [player_col, "Total Rating"], 1.0, 0.0, [],
                image_file="", display=True)

        if metric_index < 0 or metric_index >= len(_GRAPHING_PLAYER_METRICS):
            metric_index = 0
        metric_name, metric_label = _GRAPHING_PLAYER_METRICS[metric_index]

        if graph_type == "Uncorrected":
            csv_file = "Output_Files/Player_Files/Instance_Files/{}/Reg_Season_{}_{}_base.csv".format(
                season, position_group, metric_name)
            if not os.path.isfile(csv_file):
                return None
            return plot_player_ranking(csv_file, [player_col, metric_name + "Base", "Team"],
                1.0, 0.0, [], image_file="", display=True)

        if graph_type == "Corrected":
            csv_file = "Output_Files/Player_Files/Instance_Files/{}/Reg_Season_{}_{}_corrected.csv".format(
                season, position_group, metric_name)
            if not os.path.isfile(csv_file):
                return None
            return plot_player_ranking(csv_file, [player_col, metric_name + "Corrected", "Team"],
                1.1, -0.1, [], image_file="", display=True)
        return None

    return None

def open_graphing_window() -> None:
    # Toplevel (not Tk) so this window shares the main window's event loop.
    # A second Tk() gets its own X11 connection and the main mainloop()
    # never processes its events, so combobox selections stop firing.
    graph_window = tk.Toplevel(main_window)
    graph_window.title("Graphing Utility")
    width = graph_window.winfo_screenwidth() * 0.85
    height = graph_window.winfo_screenheight() * 0.85
    graph_window.geometry('{}x{}'.format(int(width), int(height)))

    # --- ttk style for comboboxes (reliable text display across themes) ---
    # NOTE: do NOT call style.theme_use() here -- it is process-global and
    # changes the theme for the main window too, which breaks event routing
    # for this window's widgets (combobox selections stop firing).
    style = ttk.Style(graph_window)
    style.configure("Graph.TCombobox",
        fieldbackground="white", background="turquoise",
        foreground="dark slate gray", arrowcolor="dark slate gray",
        bordercolor="dark slate gray", lightcolor="turquoise", darkcolor="turquoise")
    style.map("Graph.TCombobox",
        fieldbackground=[("readonly", "white")],
        foreground=[("readonly", "dark slate gray")])

    # controls frame (left column)
    controls_frame = tk.Frame(master=graph_window, name="graphing-controls",
        background="navajo white")
    controls_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

    # --- 1. Season (top) ---
    season_label = tk.Label(controls_frame, text="Season", background="navajo white",
        foreground="dark slate gray", font=("Helvetica", 12, "bold"))
    season_label.pack(anchor=tk.W, pady=(0, 5))
    season_var = tk.StringVar(value=get_season())
    season_entry = ttk.Entry(controls_frame, textvariable=season_var,
        font=("Helvetica", 11), width=15)
    season_entry.pack(anchor=tk.W, fill=tk.X, pady=(0, 15))

    # --- 2. Category selector (Team / Player / Supplimental) ---
    category_label = tk.Label(controls_frame, text="Category", background="navajo white",
        foreground="dark slate gray", font=("Helvetica", 12, "bold"))
    category_label.pack(anchor=tk.W, pady=(0, 5))
    category_var = tk.StringVar(value="Team")
    category_combo = ttk.Combobox(controls_frame, textvariable=category_var,
        values=["Team", "Player", "Supplimental"], state="readonly",
        style="Graph.TCombobox", font=("Helvetica", 11), width=14)
    category_combo.pack(anchor=tk.W, fill=tk.X, pady=(0, 15))

    # --- 3. Graph type selector (changes with category) ---
    # Team: Trend, Uncorrected, Corrected
    # Player: Trend, Uncorrected, Corrected, Total Rating
    # Supplimental: Finishing vs Shot Quality
    graph_label = tk.Label(controls_frame, text="Graph", background="navajo white",
        foreground="dark slate gray", font=("Helvetica", 12, "bold"))
    graph_label.pack(anchor=tk.W, pady=(0, 5))
    graph_var = tk.StringVar(value="Trend")
    graph_combo = ttk.Combobox(controls_frame, textvariable=graph_var,
        values=["Trend", "Uncorrected", "Corrected"], state="readonly",
        style="Graph.TCombobox", font=("Helvetica", 11), width=28)
    graph_combo.pack(anchor=tk.W, fill=tk.X, pady=(0, 15))

    # --- 4. Position selector (only for Player category) ---
    position_label = tk.Label(controls_frame, text="Position", background="navajo white",
        foreground="dark slate gray", font=("Helvetica", 12, "bold"))
    position_var = tk.StringVar(value="Forward")
    position_combo = ttk.Combobox(controls_frame, textvariable=position_var,
        values=[p[1] for p in _GRAPHING_PLAYER_POSITIONS], state="readonly",
        style="Graph.TCombobox", font=("Helvetica", 11), width=28)

    # --- 5. Metric selector (only for Team/Player + Trend/Uncorrected/Corrected) ---
    metric_label = tk.Label(controls_frame, text="Metric", background="navajo white",
        foreground="dark slate gray", font=("Helvetica", 12, "bold"))
    metric_var = tk.StringVar(value="")
    metric_combo = ttk.Combobox(controls_frame, textvariable=metric_var,
        values=[], state="readonly",
        style="Graph.TCombobox", font=("Helvetica", 11), width=28)

    # --- sync handlers ---
    def _on_category_change(_event : object=None) -> None:
        """Update graph dropdown and show/hide position+metric based on category."""
        cat = category_var.get()
        if cat == "Team":
            graph_combo['values'] = ["Trend", "Uncorrected", "Corrected"]
            graph_var.set("Trend")
            position_label.pack_forget()
            position_combo.pack_forget()
            _on_graph_change(None)
        elif cat == "Player":
            graph_combo['values'] = ["Trend", "Uncorrected", "Corrected", "Total Rating"]
            graph_var.set("Trend")
            position_label.pack(anchor=tk.W, pady=(0, 5))
            position_combo.pack(anchor=tk.W, fill=tk.X, pady=(0, 15))
            _on_graph_change(None)
        else:  # Supplimental
            graph_combo['values'] = ["Finishing vs Shot Quality"]
            graph_var.set("Finishing vs Shot Quality")
            position_label.pack_forget()
            position_combo.pack_forget()
            _on_graph_change(None)

    def _on_graph_change(_event : object=None) -> None:
        """Show/hide metric dropdown based on graph type, then render."""
        cat = category_var.get()
        graph_type = graph_var.get()
        needs_metric = cat in ("Team", "Player") and graph_type in ("Trend", "Uncorrected", "Corrected")
        if needs_metric:
            metric_label.pack(anchor=tk.W, pady=(0, 5))
            metric_combo.pack(anchor=tk.W, fill=tk.X, pady=(0, 15))
            if cat == "Team":
                metric_list = [m[1] for m in _GRAPHING_TEAM_METRICS]
            else:
                metric_list = [m[1] for m in _GRAPHING_PLAYER_METRICS]
            metric_combo['values'] = metric_list
            metric_var.set(metric_list[0])
        else:
            metric_label.pack_forget()
            metric_combo.pack_forget()
            metric_var.set("")
        render()

    def _on_metric_change(_event : object=None) -> None:
        """Re-render when the user picks a different metric."""
        render()

    def _on_position_change(_event : object=None) -> None:
        """Re-render when the user picks a different position."""
        render()

    def _on_season_change(_event : object=None) -> None:
        """Re-render when the user edits the season field."""
        render()

    category_combo.bind("<<ComboboxSelected>>", _on_category_change)
    graph_combo.bind("<<ComboboxSelected>>", _on_graph_change)
    metric_combo.bind("<<ComboboxSelected>>", _on_metric_change)
    position_combo.bind("<<ComboboxSelected>>", _on_position_change)
    season_entry.bind('<KeyRelease>', _on_season_change)
    season_entry.bind('<FocusOut>', _on_season_change)

    # --- display frame (right, holds the live canvas + its nav toolbar) ---
    display_frame = tk.Frame(master=graph_window, name="graphing-display")
    display_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

    # --- lookup maps ---
    _team_label_to_index = {m[1]: i for i, m in enumerate(_GRAPHING_TEAM_METRICS)}
    _player_label_to_index = {m[1]: i for i, m in enumerate(_GRAPHING_PLAYER_METRICS)}
    _position_label_to_index = {p[1]: i for i, p in enumerate(_GRAPHING_PLAYER_POSITIONS)}

    # the figure currently mounted in the display frame (closed on the next
    # render / window close so matplotlib's manager registry doesn't grow
    # without bound)
    _mounted_figure : list = [None]

    def render() -> None:
        """Tear down the old canvas and build a new figure for the current selection."""
        # close the previously mounted figure so it (and its pyplot
        # FigureManager) is released -- without this, every render leaks a
        # figure and matplotlib keeps a stale manager per one
        if _mounted_figure[0] is not None:
            try:
                import matplotlib.pyplot as mpl_pylab
                mpl_pylab.close(_mounted_figure[0])
            except Exception:
                pass
            _mounted_figure[0] = None

        for widget in display_frame.winfo_children():
            widget.destroy()

        cat = category_var.get()
        graph_type = graph_var.get()
        season = season_var.get().strip()

        metric_index = 0
        position_index = 0
        if cat == "Team" and metric_var.get() in _team_label_to_index:
            metric_index = _team_label_to_index[metric_var.get()]
        elif cat == "Player":
            if position_var.get() in _position_label_to_index:
                position_index = _position_label_to_index[position_var.get()]
            if metric_var.get() in _player_label_to_index:
                metric_index = _player_label_to_index[metric_var.get()]

        try:
            figure = _graphing_build_figure(cat, graph_type, metric_index, position_index, season)
        except Exception as err:
            error_label = tk.Label(display_frame,
                text="Could not build graph:\n{}".format(err),
                background="navajo white", foreground="dark red", justify=tk.LEFT)
            error_label.pack(expand=True)
            return
        if figure is None:
            empty_label = tk.Label(display_frame,
                text="No data for this selection.\nRun the engine for this season first.",
                background="navajo white", foreground="dark slate gray", justify=tk.CENTER)
            empty_label.pack(expand=True)
            return
        canvas = FigureCanvasTkAgg(figure, master=display_frame)
        toolbar = NavigationToolbar2Tk(canvas, display_frame)
        toolbar.update()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        canvas.draw()
        _mounted_figure[0] = figure

    render_button = tk.Button(controls_frame, text="Render", command=render,
        background="lawn green", foreground="dark slate gray", font=("Helvetica", 11))
    render_button.pack(anchor=tk.W, pady=(15, 0))

    # close the mounted figure when the graphing window goes away so the
    # pyplot manager registry is empty before the main window's mainloop ends
    def _on_graph_window_close() -> None:
        if _mounted_figure[0] is not None:
            try:
                import matplotlib.pyplot as mpl_pylab
                mpl_pylab.close(_mounted_figure[0])
            except Exception:
                pass
            _mounted_figure[0] = None
        graph_window.destroy()

    graph_window.protocol("WM_DELETE_WINDOW", _on_graph_window_close)

    # build the initial graph as soon as the window opens
    # no mainloop() here -- the main window's mainloop (main_engine.py) already
    # runs and will process events for this window too.
    _on_category_change(None)


def construct_main_menu(get_match_data_command : Callable[[], None]=None, run_ranking_engine_command : Callable[[],
    None]=None) -> None:

    # Add the main frame with staring info
    main_menu_frame = tk.Frame(master=main_window, name="main-frame1",
        background="navajo white", width=main_window.winfo_screenwidth(),
        height=main_window.winfo_screenheight()/2
    )

    # Label with the opening text
    welcome_text = tk.Label(master=main_menu_frame, name="welcome-textbox",
        text="Welcome To Hockey Ratings", background="navajo white",
        foreground="dark slate gray", 
    )
    welcome_text.pack()

    # Add some text boxes for file inputs
    eye_test_text = tk.Label(master=main_menu_frame, name="eye-test-textbox",
        text="Enter the full path of the Eye Test File", background="navajo white",
        foreground="dark slate gray", 
    )
    eye_test_text.pack()
    eye_test_file_entry = tk.Entry(master=main_menu_frame, name="eye-test-file-entry")
    eye_test_file_entry.insert(0, "player_eye_test.csv")
    eye_test_file_entry.pack()

    # Season input field (blank falls back to the default season in weights.py)
    season_text = tk.Label(master=main_menu_frame, name="season-textbox",
        text="Season (blank = default, e.g. 20262027)", background="navajo white",
        foreground="dark slate gray",
    )
    season_text.pack()
    season_entry = tk.Entry(master=main_menu_frame, name="season-entry")
    season_entry.insert(0, get_season())
    season_entry.bind('<KeyRelease>', _on_season_change)
    season_entry.bind('<FocusOut>', _on_season_change)
    season_entry.pack()
    _on_season_change(None)

    # Run Game Data Parser button
    game_data_button = tk.Button(
        master=main_menu_frame, name="game-data-button",
        text="Run Game Data Parser", command=get_match_data_command,
        background='lawn green', foreground='dark slate gray'
    )
    game_data_button.pack()

    # Run Stats Engine Parser button
    ranking_engine = tk.Button(
        master=main_menu_frame, name="ranking-engine-button",
        text="Run Ranking Engine", command=run_ranking_engine_command,
        background='deep pink', foreground='dark slate gray'
    )
    ranking_engine.pack()

    # Finalize the frame by packing it into the window
    main_menu_frame.pack(fill=tk.BOTH, expand=True)
    main_menu_frame.update()

    # Frame for buttons to call up Weight Edits
    weight_button_frame = tk.Frame(master=main_window,
        name='weight-button-frame', background="navajo white",
        width=main_window.winfo_screenwidth(),
        height=main_window.winfo_screenheight()/2
    )
    weight_button_frame.pack()
    team_weight_button = tk.Button(master=weight_button_frame,
        name="team-weight-button", text="Edit Team Weights",
        command=edit_team_weights_window, background='turquoise',
        foreground='dark slate gray'
    )
    team_weight_button.pack()
    goalie_weight_button = tk.Button(master=weight_button_frame,
        name="goalie-weight-button", text="Edit Goalie Weights",
        command=edit_goalie_weights_window, background='turquoise',
        foreground='dark slate gray'
    )
    goalie_weight_button.pack()
    forward_weight_button = tk.Button(master=weight_button_frame,
        name="forward-weight-button", text="Edit Forward Weights",
        command=edit_forward_weights_window, background='turquoise',
        foreground='dark slate gray'
    )
    forward_weight_button.pack()
    defenseman_weight_button = tk.Button(master=weight_button_frame,
        name="defenseman-weight-button", text="Edit Defensemen Weights",
        command=edit_defenseman_weights_window, background='turquoise',
        foreground='dark slate gray'
    )
    defenseman_weight_button.pack()
    graphing_button = tk.Button(master=weight_button_frame,
        name="graphing-button", text="Open Graphing Utility",
        command=open_graphing_window, background='goldenrod',
        foreground='dark slate gray'
    )
    graphing_button.pack()
    weight_button_frame.pack(fill=tk.BOTH, expand=True)
    weight_button_frame.update()


def add_progress_frame() -> None: # construct main frame to hold progress elements
    progress_frame = tk.Frame(master=main_window, name="progress-frame",
        background="navajo white", width=main_window.winfo_screenwidth(),
        height=main_window.winfo_screenheight()/2
    )

    # text field to diplay text progess messages
    progress_text = tk.Label(master=progress_frame, name="progress-textbox", text="", background="navajo white",
        foreground="dark slate gray", )
    progress_text.pack()

    # progress bar for visual updates
    game_data_progress_bar = Progressbar(master=progress_frame,
        name="progress-bar", orient='horizontal', value=0,
        mode='determinate', length=main_window.winfo_width()*.80)
    game_data_progress_bar.pack()
    progress_frame.pack(fill=tk.BOTH, expand=True)
    progress_frame.update()


def close_progress_frame() -> None:
    main_window.nametowidget(widget_links['progress-bar']).pack_forget()
    main_window.nametowidget(widget_links['progress-bar']).destroy()
    main_window.nametowidget(widget_links["progress-textbox"]).pack_forget()
    main_window.nametowidget(widget_links["progress-textbox"]).destroy()


def update_progress_bar(value : float=0.0) -> None:
    progress_bar = main_window.nametowidget(widget_links['progress-bar'])
    progress_bar['value'] = value
    progress_bar.update()


def update_progress_text(display_text : str="") -> None:
    progress_text = main_window.nametowidget(widget_links['progress-textbox'])
    progress_text['text'] = display_text
    progress_text.update()
