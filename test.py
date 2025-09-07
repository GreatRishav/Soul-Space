import requests
import json

# Your hardcoded API key
# WARNING: Do not use hardcoded API keys in a production environment.
YOUTUBE_API_KEY = "AIzaSyCkWCGM-AU-Jy0-AMPzX8MuUZqtk8lgfUQ"

# A simple search query to test the API
SEARCH_QUERY = "mental health resources"

def test_youtube_api():
    """
    Makes a GET request to the YouTube Data API to test the API key.
    Prints video titles if successful, otherwise prints an error message.
    """
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": SEARCH_QUERY,
        "type": "video",
        "maxResults": 5,
        "key": YOUTUBE_API_KEY
    }

    print(f"Testing API key with search query: '{SEARCH_QUERY}'...")

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()  # This will raise an HTTPError for bad responses (4xx or 5xx)
        
        data = response.json()
        
        # Check if the API returned any items
        if not data.get("items"):
            print("API call was successful, but no videos were found for the query.")
            return

        print("\nAPI call successful! Found the following videos:")
        for i, item in enumerate(data["items"]):
            title = item["snippet"]["title"]
            print(f"{i+1}. {title}")
            
    except requests.exceptions.RequestException as e:
        print("\nAn error occurred during the API call.")
        print(f"Error: {e}")
        print("\nPossible reasons:")
        print(" - The API key may be invalid or expired.")
        print(" - The 'YouTube Data API v3' may not be enabled in your Google Cloud project.")
        print(" - The API key may have domain restrictions that prevent it from being used locally.")
        print(" - You may have exceeded your daily API quota.")
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")

if __name__ == "__main__":
    test_youtube_api()
