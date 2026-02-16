from nba_api.stats.endpoints import playergamelog
from nba_api.stats.static import players
from scipy.stats import norm
import pandas as pd

def get_player_id(first_name, last_name):
    # Search for player ID
    player_dict = players.get_players()
    full_name = f"{first_name} {last_name}".lower()
    player = next((p for p in player_dict if p['full_name'].lower() == full_name), None)
    if player:
        return player['id']
    else:
        raise ValueError(f"Player {first_name} {last_name} not found.")

def get_player_stats(first_name, last_name, season):
    player_id = get_player_id(first_name, last_name)
    game_log = playergamelog.PlayerGameLog(player_id=player_id, season=season)
    game_data = game_log.get_data_frames()[0]
    return game_data

def calculate_stat_probability(data, line, stat_type):
    mean_stat = data[stat_type].mean()
    std_dev_stat = data[stat_type].std()

    # Calculate probabilities
    prob_under = norm.cdf(line, mean_stat, std_dev_stat)
    prob_over = 1 - prob_under

    return {
        "mean_stat": mean_stat,
        "std_dev_stat": std_dev_stat,
        "prob_under": prob_under,
        "prob_over": prob_over
    }

def calculate_probabilities(first_name, last_name, lines, seasons, opponent=None):
    all_games = []

    # Fetch data for each specified season
    for season in seasons:
        try:
            data = get_player_stats(first_name, last_name, season)
            all_games.append(data)
        except Exception as e:
            print(f"Error fetching data for season {season}: {e}")

    # Combine all games into a single DataFrame
    combined_data = pd.concat(all_games, ignore_index=True)

    # Remove duplicate games based on Game_ID
    combined_data = combined_data.drop_duplicates(subset=["Game_ID"])

    # Filter last 5 games this season
    last_5_recent_games = combined_data[combined_data['SEASON_ID'] == seasons[0]].head(5)

    # Filter last 5 games against the opponent
    last_5_vs_opponent = pd.DataFrame()
    if opponent:
        opponent_pattern = f" {opponent}"  # Match opponent abbreviation preceded by a space
        last_5_vs_opponent = combined_data[combined_data['MATCHUP'].str.contains(opponent_pattern, regex=False)].head(5)

    # Display last 5 games this season
    print("\nLast 5 Games This Season:")
    if not last_5_recent_games.empty:
        print(last_5_recent_games[["MATCHUP", "MIN", "PTS", "AST", "REB"]])
    else:
        print("No games found for this season.")

    # Display last 5 games against opponent
    if opponent:
        print("\nLast 5 Games Against Opponent:")
        if not last_5_vs_opponent.empty:
            print(last_5_vs_opponent[["MATCHUP", "MIN", "PTS", "AST", "REB"]])
        else:
            print(f"No games found against {opponent}.")

    results = {}

    # Calculate probabilities for each stat type
    for stat_type, line in lines.items():
        if stat_type in combined_data:
            results[stat_type] = calculate_stat_probability(combined_data, line, stat_type)

    results["games_considered"] = len(combined_data)
    return results

# Main program
if __name__ == "__main__":
    print("NBA Player Probability Calculator (Last 2 Seasons)")

    # Input player details and lines for stats
    first_name = input("Enter player's first name: ").strip()
    last_name = input("Enter player's last name: ").strip()

    try:
        pts_line = float(input("Enter points line for the player: ").strip())
        ast_line = float(input("Enter assists line for the player: ").strip())
        reb_line = float(input("Enter rebounds line for the player: ").strip())
    except ValueError:
        print("Error: Lines must be numeric values.")
        exit()

    opponent = input("Enter opponent abbreviation (optional, e.g., 'GSW' for Golden State Warriors): ").strip()
    opponent = opponent if opponent else None

    # Define seasons for the last 2 years
    current_season = "2023-24"
    previous_seasons = ["2022-23"]
    seasons = [current_season] + previous_seasons

    # Calculate and display probabilities
    try:
        lines = {"PTS": pts_line, "AST": ast_line, "REB": reb_line}
        probabilities = calculate_probabilities(first_name, last_name, lines, seasons, opponent=opponent)

        print(f"\nPlayer: {first_name} {last_name}")
        if opponent:
            print(f"Against Opponent: {opponent}")
        print(f"Games Considered: {probabilities['games_considered']}")

        for stat, stats_probs in probabilities.items():
            if stat in ["PTS", "AST", "REB"]:
                print(f"\nStat: {stat}")
                print(f"Mean {stat}: {stats_probs['mean_stat']:.2f}")
                print(f"Standard Deviation of {stat}: {stats_probs['std_dev_stat']:.2f}")
                print(f"Probability of {stat} UNDER line: {stats_probs['prob_under']:.2%}")
                print(f"Probability of {stat} OVER line: {stats_probs['prob_over']:.2%}")
    except ValueError as e:
        print(f"Error: {e}")
