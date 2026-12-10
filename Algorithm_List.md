# Algorithm List

# Team Metrics:
    Strength_of_Schedule: (Wsc + Lrk)
        -Rational: (blank - confirm the current implementation before writing
            this up)
        -Example: A team beats the #2 ranked team in regulation. The winner
            earns the loser's current rank as points, so a win over a top
            team is worth far more than a win over a bottom team, while a
            loss scores nothing.
        -Wsc: The winning team's current score
        -Lrk: The losing team's current average ranking

    Clutch (under review): points = sum of period-based differential points
        -Rational: (blank - under review)
        -Example: A team wins 4-1 with the decisive goals in the third period.
            The third period differential is multiplied by THIRD_FACTOR (1.5)
            before being scored, so the late margin is worth more than the
            same margin built in the first period. If the score was tied at
            the end of a period, both teams receive a base +1 for keeping the
            game alive.
        -LOG_FACTOR: 2, the base of the log used to score positive margins
        -POW_FACTOR: 1.5, the exponent used to penalize negative margins
        -SECOND_FACTOR: 1.25, multiplier applied to the second period
            differential before scoring
        -THIRD_FACTOR: 1.5, multiplier applied to the third period
            differential before scoring
        -tied base value: +1 to each team when the score is level at a stage
        -shootout value: +0.1 to each team if the game reached a shootout
        -OT value: +0.3 to each team if the game was decided in overtime

    Goal_Differential: (team_GF - team_ENG * 0.3) * 0.45 - (opp_GF - opp_ENG * 0.3) * 0.55
        -Rational: A weighted goal differential. Goals allowed are penalized
            harder than goals scored (0.55 vs 0.45) because preventing goals
            is the more reliable driver of winning. Empty net goals are
            discounted because they carry less skill signal than goals scored
            on a working goalie.
        -Example: Team A scores 3 (1 of them empty net), Team B scores 1.
            A's weighted goals = (3 - 0.3) * 0.45 = 1.215. B's weighted
            goals = (1 - 0) * 0.55 = 0.55. A's goal differential = 1.215
            - 0.55 = 0.665.
        -GOALS_FOR_WEIGHT: 0.45, weight on the team's own goals
        -GOALS_AGAINST_WEIGHT: 0.55, weight on the opponent's goals
        -ENG_REDUCTION_WEIGHT: 0.3, fraction of empty net goals removed from
            the goal total before weighting
        -team_GF, opp_GF: Total goals for the team and the opponent
        -team_ENG, opp_ENG: Empty net goals for the team and the opponent

    Shot_Differential: team_shots * 0.45 - opp_shots * 0.55
        -Rational: Same shape as goal differential but on shot volume.
            Outshooting the opponent is a leading indicator of possession and
            pressure, and is weighted the same as goals so the two metrics
            are comparable in scale.
        -Example: Team A takes 35 shots, Team B takes 25. A's shot
            differential = 35 * 0.45 - 25 * 0.55 = 15.75 - 13.75 = 2.0.
        -SHOTS_FOR_WEIGHT: 0.45, weight on the team's own shots
        -SHOTS_AGAINST_WEIGHT: 0.55, weight on the opponent's shots

    Power_Play: (own_PP_goals - opp_SH_goals) / pp_chances
        -Rational: Measures how effectively the team converts its power play
            opportunities, net of any shorthanded goals it allowed. Dividing
            by the number of PP chances means a team that gets a lot of
            power plays is not simply rewarded for volume; it is rewarded
            for the rate at which it converts them.
        -Example: A team gets 120 PP chances over the season, scores 20 PP
            goals, and allows 4 shorthanded goals. Base rating = 20 - 4 =
            16. Final rating = 16 / 120 = 0.133, a net of 0.133 PP goals per
            chance.
        -own_PP_goals: Goals the team scored on the power play
        -opp_SH_goals: Shorthanded goals the opponent scored (deducted)
        -pp_chances: The team's total power play opportunities, used as the
            sample size in scale_rating

    Penalty_Kill: (opp_PP_goals - own_SH_goals) / pk_chances
        -Rational: The mirror of power play. Measures how well the team
            suppressed the opponent's power play, net of any shorthanded
            goals it scored. Dividing by PK chances gives a rate per
            opportunity rather than a raw total. Because a lower value is
            better, this metric is corrected in ascending order.
        -Example: A team has 120 PK chances, the opponent scores 15 PP goals
            against them, and they score 3 shorthanded. Base rating = 15 -
            3 = 12. Final rating = 12 / 120 = 0.10, meaning they allowed a
            net of 0.10 PP goals per PK chance. Lower is better.
        -opp_PP_goals: Goals the opponent scored on the power play
        -own_SH_goals: Shorthanded goals the team scored (deducted)
        -pk_chances: The team's total short handed opportunities, used as the
            sample size in scale_rating

    Finishing: sum over each SOG of (goal ? (1 - league_rate) : -league_rate) / sog_count
        -Rational: Measures how well the team converts shots on goal against
            the league baseline for the exact situations it shoots from.
            Every SOG is looked up in the scoring rate table by zone and shot
            type; a goal pays (1 - expected rate) and a miss costs the
            expected rate. Dividing by total SOG gives a per-shot finishing
            edge. Positive means the team converts better than the league
            average for the chances it takes. Read together with shot
            quality to separate "creates good chances" from "finishes well."
        -Example: A team takes 100 SOG, all from a high_danger wrist cell
            where the league rate is 0.176. They score 12 goals. For each
            goal: +1 - 0.176 = +0.824. For each miss: -0.176. Total = 12
            * 0.824 + 88 * -0.176 = 9.888 - 15.488 = -5.6. Final rating =
            -5.6 / 100 = -0.056, below the league baseline for that cell.
        -league_rate: The league scoring rate for the (zone, shot_type) cell,
            from scoring_rate_table.csv, looked up via lookup_scoring_rate
        -zone: The detailed zone of the shot, derived from x/y via
            get_shot_zone (ice_mapping)
        -sog_count: Total shots on goal, the sample size in scale_rating

    Shot_Quality: sum over each attempt of (on_target ? (1 - league_rate) : -league_rate) / attempt_count
        -Rational: The step before finishing. Of all shot attempts (on goal,
            blocked or missed), how many actually reached the net, against the
            league baseline for the same zone and shot type. Every attempt is
            counted, not just shots on goal, so blocked and missed shots are
            exactly what lowers the score. Dividing by total attempts gives a
            per-attempt quality edge. A team can be high quality / average
            finishing or average quality / high finishing, and these two
            metrics separate those cases cleanly.
        -Example: A team takes 200 attempts from a high_danger snap cell
            where the league on-target rate is 0.719. 140 go on target. For
            each on-target shot: +1 - 0.719 = +0.281. For each blocked or
            missed: -0.719. Total = 140 * 0.281 + 60 * -0.719 = 39.34 -
            43.14 = -3.8. Final rating = -3.8 / 200 = -0.019, slightly below
            the league baseline for that cell.
        -league_rate: The league on-target rate for the (zone, shot_type)
            cell, from shot_quality_table.csv, looked up via
            lookup_shot_quality
        -on_target: True if the shot was a goal or a shot on goal
        -attempt_count: Total shot attempts (all shots), the sample size in
            scale_rating

    Recent_Form: (last_10 * 0.50) + (last_20 * 0.20) + (last_40 * 0.10)
            + (total_streak * 0.12) + (longest_streak * 0.08)
        -Rational: Somewhat self explanatory, will track just the last 10
            games of a team to get their more recent form as opposed to other
            stats which are based on season results and can be slow to shift.
            Essentially works as an accelerator for change that is scalable by
            changing the weight of the metric. The streak components are an
            even greater accelerator, rewarding the team currently on the
            longest winning streak greatly and vice-versa.
        -Example: A team is on a 5 game winning streak. Their last 10 games
            are 7W-3L (reg wins worth +1, losses -1), so last_10 = 4. Their
            total_streak (average of all streaks this season) is +0.8. Their
            longest_streak is +5. Final = 4*0.50 + last_20*0.20 +
            last_40*0.10 + 0.8*0.12 + 5*0.08 = 2.0 + last_20*0.20 +
            last_40*0.10 + 0.096 + 0.4.
        -last_10: Sum of game values over the last 10 games (weight 0.50)
        -last_20: Sum of game values over the last 20 games (weight 0.20)
        -last_40: Sum of game values over the last 40 games (weight 0.10)
        -total_streak: Average streak score, total streak points divided by
            the number of distinct streaks (weight 0.12)
        -longest_streak: The longest streak of the season, signed (weight
            0.08); positive for a winning streak, negative for a losing one
        -game value: winner +1.0; loser -1.0 (regulation), -1/3 (OT), -1/10
            (shootout)

# Goalie Metrics:
    Goalie_Utilization: TOImin / (1 + team_gp_scalar)
        -Rational: The more a goalie is used, the more responsibility they
            have and the more their stats get dragged toward the league norm.
            This is designed to be a counter to sample size so that a high
            working goalie is not punished for the extra volume their
            minutes come with.
        -Example: A goalie plays 178 minutes in a game, his team has played
            40 games. Final = 178 / (1 + 40) = 4.34 minutes of utilization
            per game slot.
        -TOImin: The goalie's time on ice for the game, converted to minutes
        -team_gp_scalar: A team-level games played scalar from the external
            metrics, so utilization is a rate rather than a raw total

    Save_Percentage: (even_sp * even_w) + (pp_sp * pp_w) + (sh_sp * sh_w)
        -Rational: Save percentage is tracked separately for even strength,
            power play (team on the PK) and short handed (team on the PP),
            then combined into one number weighted by how much of the game
            was actually spent in each situation. A goalie who faces a lot
            of power play shots has their power play save percentage matter
            more than a goalie who rarely does. The combined value is then
            multiplied by goalie utilization.
        -Example: A goalie has even_sp = 0.920, pp_sp = 0.880, sh_sp = 0.950.
            Their team's PP/PK opportunities give weights of even_w = 0.70,
            pp_w = 0.20, sh_w = 0.10. Combined = 0.920*0.70 + 0.880*0.20 +
            0.950*0.10 = 0.644 + 0.176 + 0.095 = 0.915. If utilization is
            0.9, final = 0.915 * 0.9 = 0.824.
        -even_sp: Even strength saves / even strength shots, accumulated over
            the season
        -pp_sp: Power play (team shorthanded) saves / shots, accumulated
        -sh_sp: Short handed (team on power play) saves / shots, accumulated
        -even_w, pp_w, sh_w: Situation weights derived from the team's total
            ice time, power play opportunities and PK opportunities
            (pp_w and sh_w are scaled from the PP/PK opportunity counts,
            even_w is the remainder)
        -utilization: The goalie's utilization score, applied as the final
            multiplier

    Save_Consistency: (saves / shots > 0.9) ? 1 : 0, per game
        -Rational: A single good save percentage over a long season can hide
            a goalie who is inconsistent game to game. This counts how many
            games the goalie held at or above a 90% save percentage, which
            is considered the league standard. It rewards steadiness rather
            than a peak.
        -Example: A goalie faces 30 shots and makes 28 saves (0.933). That
            game counts as 1. In the next game he faces 30 and makes 27
            (0.900) - that is not above 0.9, so it counts as 0. After 40
            games with 35 above 0.9, his consistency rating is 35.
        -saves: The goalie's total saves in the game (even + pp + sh)
        -shots: The goalie's total shots faced in the game (even + pp + sh)
        -0.9: The fixed threshold; any game save percentage above 90%
            counts as a consistent game

    Goals_Against: (shots_faced - saves)
        -Rational: The most direct measure of how many pucks the goalie
            actually let in, accumulated per game. It is intentionally
            unadjusted here; the correction step runs it in ascending order
            because fewer goals against is better.
        -Example: A goalie faces 30 shots in a game and makes 27 saves.
            Goals against for the game = 30 - 27 = 3.
        -shots_faced: even_shots + power_play_shots + short_handed_shots
        -saves: even_saves + power_play_saves + short_handed_saves

    Discipline (Goalie): penalty_minutes_drawn - penalty_minutes
        -Rational: Tracks the net penalty draw a goalie generates. Drawing
            a penalty on an opponent is more valuable than drawing one
            yourself, so the net is what counts.
        -Example: A goalie draws 4 penalty minutes on opponents and takes 2
            himself over the season. Net = 4 - 2 = +2.
        -penalty_minutes_drawn: Penalties the goalie drew on opponents
        -penalty_minutes: Penalties the goalie took himself

# Skater Metrics:
    Total_Points: goals + (primary_assist * 0.90) + (secondary_assist * 0.85)
        -Rational: Tracks total point production while devaluing assists
            slightly relative to goals, and second assists relative to first,
            so that a goal is worth more than the chance that led to it.
        -Example: A player has 10 goals, 15 primary assists and 8 secondary
            assists. Total = 10 + 15*0.90 + 8*0.85 = 10 + 13.5 + 6.8 =
            30.3.
        -goals: Goals scored by the player
        -primary_assist: First assists, weighted at 0.90
        -secondary_assist: Second assists, weighted at 0.85

    Multipoint_Games: (goals + assists > 1) ? 1 : 0, per game
        -Rational: Counts the number of games the player recorded at least
            two points in. Rewards consistent high output rather than a few
            outlier games.
        -Example: A player records 2 points in 15 of his 60 games. His
            multipoint games rating is 15.
        -goals: Goals scored by the player in the game
        -assists: Assists by the player in the game

    Contributing_Games: (goals + assists >= 1) ? 1 : 0, per game
        -Rational: Counts the number of games the player recorded at least one
            point in. A breadth measure of how often the player contributes,
            as opposed to how much.
        -Example: A player records at least 1 point in 30 of his 60 games.
            His contributing games rating is 30.
        -goals: Goals scored by the player in the game
        -assists: Assists by the player in the game

    Plus_Minus: plus_minus
        -Rational: The raw plus minus stat accumulated over the season.
            Measures the goal differential while the player is on the ice,
            which is a proxy for the value of the player's time to the team.
        -Example: A player is on the ice for 8 goals scored by his team and
            5 goals allowed over the season. His plus minus rating is +3.
        -plus_minus: The player's plus minus stat for the game

    Blocked_Shots: blocks / (1 + team_shot_diff_scalar)
        -Rational: Accumulates shot blocks and scales them by the team's shot
            differential so that a block is worth more when the team is
            winning the shot battle. The comparator is shot_differential.
        -Example: A defenseman blocks 80 shots over the season. His team's
            shot differential scalar is 2.0. Final rating = 80 / (1 + 2.0)
            = 26.7.
        -blocks: Shots the player blocked in the game
        -team_shot_diff_scalar: The team's shot differential value, used as
            the external scalar in scale_rating

    Hitting: hits - (hits_taken * 0.25)
        -Rational: Rewards the player for the hits they deliver while
            discounting the hits they take, so that a player who is both a
            hitter and a target is netted out rather than simply accumulating
            raw hit counts.
        -Example: A player delivers 120 hits and takes 100 over the season.
            Net = 120 - 100*0.25 = 120 - 25 = 95.
        -hits: Hits the player delivered in the game
        -hits_taken: Hits the player absorbed in the game, discounted at 0.25

    Turnovers: takeaways - giveaways
        -Rational: The net positive on puck battles. A player who generates
            more takeaways than giveaways is winning the possession fights,
            which is a direct driver of team offensive output.
        -Example: A player has 200 takeaways and 150 giveaways over the
            season. Net = 200 - 150 = +50.
        -takeaways: Puck recoveries the player forced in the game
        -giveaways: Puck losses the player committed in the game

    Discipline (Skater): penalty_minutes_drawn - penalty_minutes
        -Rational: Tracks the net penalty draw a skater generates. Drawing a
            penalty on an opponent is more valuable than drawing one yourself,
            so the net is what counts.
        -Example: A player draws 10 penalty minutes on opponents and takes 6
            himself over the season. Net = 10 - 6 = +4.
        -penalty_minutes_drawn: Penalties the player drew on opponents
        -penalty_minutes: Penalties the player took himself


/*******************************************************************************/

# League Metrics:
    Shooting_Percentage_By_Zone: shots_by_zone / goals_by_zone
        -Rational: Accumulates league wide shot and goal counts per ice zone,
            derived from the x/y coordinates of each event, so that team and
            player shooting percentages can be computed against the league
            baseline for each zone rather than a single global number.
        -Example: Over the season the league takes 50,000 shots from
            high_danger and scores 8,000 goals from there. The league
            shooting percentage for high_danger = 50,000 / 8,000 = 6.25
            shots per goal. A team that scores at 5.0 shots per goal from
            high_danger is converting better than the league baseline for
            that zone.
        -shots_by_zone: Total shots taken by the league in each zone
        -goals_by_zone: Total goals scored by the league in each zone
        -zone: The detailed zone of the event, derived from x/y via
            ice_mapping.event_point_get_zone
