import json
import traceback
from playwright.sync_api import sync_playwright, Error as PlaywrightError


def capture_all_json_responses():
    """
    Visits the homepage, captures all API calls that return JSON,
    and saves them to a single file even if an error occurs.
    """
    all_responses = []  # To store all captured JSON responses
    output_filename = "all_api_responses.json"

    def save_partial_results():
        """Save whatever has been captured so far."""
        if all_responses:
            try:
                with open(output_filename, "w", encoding="utf-8") as f:
                    json.dump(all_responses, f, ensure_ascii=False, indent=4)
                print(
                    f"\n💾 Partial results saved to '{output_filename}' "
                    f"({len(all_responses)} responses)."
                )
            except Exception as e:
                print(f"⚠️ Failed to save partial results: {e}")

    def handle_response(response):
        """Check every response for JSON content and capture it."""
        try:
            content_type = response.headers.get("content-type", "")
            if "application/json" in content_type and response.ok:
                try:
                    data = response.json()
                    all_responses.append({"url": response.url, "data": data})
                    print(f"✅ Captured JSON from: {response.url}")
                except Exception as parse_err:
                    print(f"⚠️ Could not parse JSON from {response.url}: {parse_err}")
        except Exception as handler_err:
            print(f"⚠️ Error handling response: {handler_err}")

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=False)
                page = browser.new_page()
                page.on("response", handle_response)

                print("🚀 Navigating to Oddspedia and listening for API calls...")
                page.goto(
                    "https://oddspedia.com/", wait_until="networkidle", timeout=60000
                )

                # Give extra time for late API calls
                page.wait_for_timeout(5000)
                browser.close()

            except PlaywrightError as pw_err:
                print(f"❌ Playwright error: {pw_err}")
                traceback.print_exc()
            except Exception as e:
                print(f"❌ Unexpected error during page operations: {e}")
                traceback.print_exc()
    except Exception as e:
        print(f"❌ Failed to start Playwright: {e}")
        traceback.print_exc()
    finally:
        # Always attempt to save whatever has been collected
        save_partial_results()


if __name__ == "__main__":
    capture_all_json_responses()
