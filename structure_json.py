import json


def restructure_raw_json(input_file, output_file):
    """
    Reads the raw, flat list of API responses and transforms it into a
    structured, relational JSON object ready for SQL import.
    """
    # Use dictionaries with IDs as keys for automatic de-duplication
    sports = {}
    leagues = {}
    teams = {}
    bookmakers = {}

    # Use lists for items that don't have unique IDs in every payload (or are central)
    matches = []
    all_odds = []

    try:
        with open(input_file, "r", encoding="utf-8") as f:
            raw_responses = json.load(f)
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
        return
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from '{input_file}'.")
        return

    # Iterate through each captured API call
    for response in raw_responses:
        # This is the crucial part: Identify what kind of data is in the payload.
        # We assume match data is in a key like 'data' -> 'match_list' or similar.
        # You may need to inspect your JSON to find the actual keys.
        match_list = response.get("data", {}).get("data", [])

        if not isinstance(match_list, list):
            continue

        for match in match_list:
            # --- Extract and de-duplicate related entities ---

            # Sport
            if "sport" in match:
                sport_id = match["sport"]["id"]
                if sport_id not in sports:
                    sports[sport_id] = {
                        "sport_id": sport_id,
                        "sport_name": match["sport"]["name"],
                        "slug": match["sport"]["slug"],
                    }

            # League
            if "league" in match:
                league_id = match["league"]["id"]
                if league_id not in leagues:
                    leagues[league_id] = {
                        "league_id": league_id,
                        "league_name": match["league"]["name"],
                        "sport_id": match["league"]["sport_id"],
                        "country_name": match["league"]["country_name"],
                    }

            # Teams
            for team_key in ["home_team", "away_team"]:
                if team_key in match and match[team_key]:
                    team_id = match[team_key]["id"]
                    if team_id not in teams:
                        teams[team_id] = {
                            "team_id": team_id,
                            "team_name": match[team_key]["name"],
                            "sport_id": match["sport"][
                                "id"
                            ],  # Assuming sport context is available
                        }

            # --- Add the main match object ---
            matches.append(
                {
                    "match_id": match["id"],
                    "league_id": match["league"]["id"],
                    "home_team_id": (
                        match["home_team"]["id"] if match.get("home_team") else None
                    ),
                    "away_team_id": (
                        match["away_team"]["id"] if match.get("away_team") else None
                    ),
                    "start_time": match["md"],  # 'md' is often the timestamp key
                    "match_status": match.get("status_name", "Not Started"),
                }
            )

            # --- Extract and de-duplicate odds data ---
            if "odds" in match:
                for odd_group in match["odds"]:
                    bookmaker_id = odd_group["bookmaker_id"]
                    if bookmaker_id not in bookmakers:
                        bookmakers[bookmaker_id] = {
                            "bookmaker_id": bookmaker_id,
                            "bookmaker_name": odd_group["bookmaker_name"],
                        }

                    for odd in odd_group.get("odds", []):
                        all_odds.append(
                            {
                                "match_id": match["id"],
                                "bookmaker_id": bookmaker_id,
                                "market_name": odd.get("name"),  # or 'market_name'
                                "outcome_name": odd.get(
                                    "d"
                                ),  # 'd' is often 'display' or outcome
                                "odd_value": odd.get("v"),  # 'v' is often 'value'
                            }
                        )

    # --- Assemble the final structured object ---
    structured_data = {
        "sports": list(sports.values()),
        "leagues": list(leagues.values()),
        "teams": list(teams.values()),
        "bookmakers": list(bookmakers.values()),
        "matches": matches,
        "odds": all_odds,
    }

    # --- Save the new structured file ---
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(structured_data, f, ensure_ascii=False, indent=2)
        print(f"✅ Successfully restructured data and saved to '{output_file}'")
    except Exception as e:
        print(f"Error: Failed to write to '{output_file}'. Reason: {e}")


if __name__ == "__main__":
    restructure_raw_json(
        input_file="all_api_responses.json", output_file="structured_sports_data.json"
    )
