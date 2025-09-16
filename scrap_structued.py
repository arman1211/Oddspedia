import json
import traceback
from playwright.sync_api import sync_playwright, Error as PlaywrightError
from urllib.parse import urlparse, parse_qs

# --- Dictionaries to hold the final, structured data ---
# Using dicts with IDs as keys for automatic de-duplication
sports = {}
leagues = {}
teams = {}
bookmakers = {}
matches = {}
all_odds = []


def process_leagues_data(data):
    """Processes the payload from the /api/v1/getLeagues endpoint."""
    leagues_data = data.get("data", [])
    for league in leagues_data:
        sport_id = league.get("sport_id")
        if sport_id and sport_id not in sports:
            sports[sport_id] = {
                "sport_id": sport_id,
                "sport_name": league.get("sport_name"),
                "slug": league.get("sport_slug"),
            }

        league_id = league.get("id")
        if league_id and league_id not in leagues:
            leagues[league_id] = {
                "league_id": league_id,
                "league_name": league.get("league_name"),
                "country_name": league.get("category_name"),
                "sport_id": sport_id,
            }
    print(f"📚 Processed {len(leagues_data)} leagues and sports.")


def process_matches_data(data):
    """Processes the payload from the /api/v1/getMatchList endpoint."""
    match_list = data.get("data", {}).get("matchList", [])
    for match in match_list:
        # De-duplicate home team
        ht_id = match.get("ht_id")
        if ht_id and ht_id not in teams:
            teams[ht_id] = {
                "team_id": ht_id,
                "team_name": match.get("ht"),
                "sport_id": match.get("sport_id"),
            }

        # De-duplicate away team
        at_id = match.get("at_id")
        if at_id and at_id not in teams:
            teams[at_id] = {
                "team_id": at_id,
                "team_name": match.get("at"),
                "sport_id": match.get("sport_id"),
            }

        # Add match data
        match_id = match.get("id")
        if match_id and match_id not in matches:
            matches[match_id] = {
                "match_id": match_id,
                "league_id": match.get("league_id"),
                "home_team_id": ht_id,
                "away_team_id": at_id,
                "start_time": match.get("md"),
                "home_score": match.get("hscore"),
                "away_score": match.get("ascore"),
            }
    print(f"⚔️ Processed {len(match_list)} matches.")


def process_odds_data(data):
    """Processes the payload from the /api/v1/getMaxOddsWithPagination endpoint."""
    odds_data = data.get("data", {}).get("data", {})
    for match_id_str, odds_list in odds_data.items():
        try:
            match_id = int(match_id_str)
            for odd in odds_list:
                # We can de-duplicate bookmakers here if the dedicated endpoint fails
                bookmaker_name = odd.get("bookie")

                all_odds.append(
                    {
                        "match_id": match_id,
                        "bookmaker_name": bookmaker_name,  # Link via name if ID not available yet
                        "outcome_name": odd.get("odd_name"),
                        "odd_value": float(odd.get("value", 0)),
                    }
                )
        except (ValueError, TypeError):
            continue  # Skip non-integer keys like 'matches_count'
    print(f"💰 Processed odds for {len(odds_data)} matches.")


def process_bookmakers_data(data):
    """Processes the payload from the /api/v1/getBookmakers endpoint."""
    bookmaker_list = data.get("data", [])
    for bookmaker in bookmaker_list:
        bm_id = bookmaker.get("id")
        if bm_id and bm_id not in bookmakers:
            bookmakers[bm_id] = {
                "bookmaker_id": bm_id,
                "bookmaker_name": bookmaker.get("name"),
                "rating": bookmaker.get("rating"),
            }
    print(f"📚 Processed {len(bookmaker_list)} bookmakers.")


def handle_response(response):
    """
    Checks for relevant JSON responses and processes them immediately.
    """
    try:
        if (
            "application/json" in response.headers.get("content-type", "")
            and response.ok
        ):
            parsed_url = urlparse(response.url)

            # --- Route the response to the correct processing function ---
            if "/api/v1/getLeagues" in parsed_url.path:
                process_leagues_data(response.json())
            elif "/api/v1/getMatchList" in parsed_url.path:
                process_matches_data(response.json())
            elif "/api/v1/getMaxOddsWithPagination" in parsed_url.path:
                process_odds_data(response.json())
            elif "/api/v1/getBookmakers" in parsed_url.path:
                process_bookmakers_data(response.json())

    except Exception as e:
        print(f"⚠️ Error handling response from {response.url}: {e}")


def scrape_and_structure_data():
    """
    Visits the homepage, captures and processes API calls in real-time,
    and saves a final structured JSON file.
    """
    output_filename = "structured_sports_data.json"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False
            )  # Set to False to see the browser
            page = browser.new_page()

            # Attach the handler to the 'response' event
            page.on("response", handle_response)

            print("🚀 Navigating to Oddspedia and listening for API calls...")
            page.goto("https://oddspedia.com/", wait_until="networkidle", timeout=60000)

            print("⏳ Waiting for a few seconds to catch any late API calls...")
            page.wait_for_timeout(5000)

            browser.close()
            print("✅ Scraping complete.")

    except PlaywrightError as pw_err:
        print(f"❌ Playwright error: {pw_err}")
        traceback.print_exc()
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")
        traceback.print_exc()
    finally:
        # --- Assemble the final structured object from our dictionaries ---
        final_data = {
            "sports": list(sports.values()),
            "leagues": list(leagues.values()),
            "teams": list(teams.values()),
            "bookmakers": list(bookmakers.values()),
            "matches": list(matches.values()),
            "odds": all_odds,
        }

        # --- Save the new structured file ---
        try:
            with open(output_filename, "w", encoding="utf-8") as f:
                json.dump(final_data, f, ensure_ascii=False, indent=2)
            print(f"💾 Successfully saved structured data to '{output_filename}'")
        except Exception as e:
            print(f"⚠️ Failed to save the final JSON file. Reason: {e}")


if __name__ == "__main__":
    scrape_and_structure_data()
