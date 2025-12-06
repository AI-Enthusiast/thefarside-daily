"""
The Far Side Comic Scraper

This module provides functionality to scrape The Far Side comics,
including the comic images and captions. It fetches the current
daily comics from The Far Side website.

Usage:
    python scraper.py
"""

import datetime
import os
from typing import Optional, Dict, List
from bs4 import BeautifulSoup
import requests


# Constants
FARSIDE_BASE_URL = 'https://www.thefarside.com/'
INVALID_FILENAME_CHARS = ['/', '\\', '?', '%', '*', ':', '|', '"', '<', '>', '.']


def sanitize_filename(filename: str) -> str:
    """
    Remove characters from a string that are invalid in filenames.

    Args:
        filename: The original filename string to sanitize

    Returns:
        A sanitized filename string with invalid characters removed
    """
    return ''.join(char for char in filename if char not in INVALID_FILENAME_CHARS)


def fetch_webpage(url: str) -> Optional[BeautifulSoup]:
    """
    Fetch and parse a webpage into a BeautifulSoup object.

    Args:
        url: The URL of the webpage to fetch

    Returns:
        BeautifulSoup object if successful, None if request fails
    """
    try:
        response = requests.get(url)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.RequestException as e:
        print(f"Error fetching {url}: {e}")
        return None


def extract_comics_data(soup: BeautifulSoup) -> Optional[List[Dict[str, str]]]:
    """
    Extract comic data (image URLs and captions) from parsed HTML.

    Args:
        soup: BeautifulSoup object containing the parsed Far Side page

    Returns:
        List of dictionaries containing 'image_url' and 'caption' keys,
        or None if extraction fails
    """
    try:
        # Find all comic containers
        comics = soup.find_all('div', class_='card tfs-comic js-comic')

        if not comics:
            print("Error: Could not find any comics")
            return None

        comic_data = []
        for comic in comics:
            # Extract image URL (prioritize data-src for lazy-loaded images)
            img_tag = comic.find('img', class_='img-fluid')
            img_url = img_tag.get('data-src') or img_tag.get('src') if img_tag else None

            # Extract caption
            caption_tag = comic.find('figcaption', class_='figure-caption')
            caption = caption_tag.get_text(strip=True) if caption_tag else None

            if img_url:
                comic_data.append({
                    'image_url': img_url,
                    'caption': caption
                })

        return comic_data if comic_data else None
    except (AttributeError, KeyError, TypeError) as e:
        print(f"Error extracting comic data: {e}")
        return None


def download_image(image_url: str) -> Optional[bytes]:
    """
    Download image data from a URL.

    Args:
        image_url: The URL of the image to download

    Returns:
        Image data as bytes if successful, None if download fails
    """
    # Add https: prefix if not present
    if image_url.startswith("//"):
        image_url = "https:" + image_url

    try:
        response = requests.get(image_url)
        response.raise_for_status()
        return response.content
    except requests.RequestException as e:
        print(f"Error downloading image from {image_url}: {e}")
        return None


def save_image(image_data: bytes, filepath: str) -> bool:
    """
    Save image data to a file.

    Args:
        image_data: The image data as bytes
        filepath: The path where the image should be saved

    Returns:
        True if successful, False otherwise
    """
    try:
        with open(filepath, 'wb') as handler:
            handler.write(image_data)
        return True
    except IOError as e:
        print(f"Error saving image to {filepath}: {e}")
        return False


def get_file_extension(url: str) -> str:
    """
    Extract file extension from a URL.

    Args:
        url: The URL to extract extension from

    Returns:
        File extension (e.g., 'png', 'jpg')
    """
    # Far Side images don't have extensions in URL, default to 'jpg'
    return 'jpg'


def get_current_comics() -> bool:
    """
    Download the current daily Far Side comics.

    This function fetches The Far Side homepage to get the daily comics,
    then downloads all images and saves metadata to the current working directory.

    Returns:
        True if successful, False otherwise
    """
    # Fetch the main Far Side page
    soup = fetch_webpage(FARSIDE_BASE_URL)
    if soup is None:
        return False

    # Extract comic data
    comics_data = extract_comics_data(soup)
    if comics_data is None:
        return False

    print(f"Found {len(comics_data)} comics")

    # Download each comic
    success_count = 0
    for i, comic_data in enumerate(comics_data, 1):
        # Create filename
        if comic_data['caption']:
            # Remove newlines and use first 50 chars of caption for filename
            caption_clean = comic_data['caption'].replace('\n', ' ').replace('\r', ' ')
            caption_str = sanitize_filename(caption_clean[:50])
            base_filename = f"comic_{i}_{caption_str}" if caption_str else f"comic_{i}"
        else:
            base_filename = f"comic_{i}"

        # Download the image
        image_data = download_image(comic_data['image_url'])
        if image_data is None:
            print(f"Failed to download comic {i}")
            continue

        # Save the image
        file_extension = get_file_extension(comic_data['image_url'])
        image_path = f"{base_filename}.{file_extension}"
        if not save_image(image_data, image_path):
            print(f"Failed to save comic {i}")
            continue

        # Save metadata
        metadata_path = f"{base_filename}_metadata.txt"
        try:
            with open(metadata_path, 'w', encoding='utf-8') as f:
                f.write(f"Comic Number: {i}\n")
                f.write(f"Caption: {comic_data['caption'] or 'None'}\n")
                f.write(f"Image URL: {comic_data['image_url']}\n")
        except IOError as e:
            print(f"Error saving metadata to {metadata_path}: {e}")
            continue

        print(f"Successfully downloaded comic {i}")
        success_count += 1

    print(f"Downloaded {success_count} out of {len(comics_data)} comics")
    return success_count > 0


def setup_daily_directory() -> str:
    """
    Create and return the path to today's data directory.

    Creates a directory structure: data/YYYY-MM-DD/ relative to the project root.

    Returns:
        The absolute path to the created directory
    """
    # Get current date
    date = datetime.datetime.now().strftime("%Y-%m-%d")

    # Construct path to data directory
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data', date)

    # Create directory if it doesn't exist
    os.makedirs(data_dir, exist_ok=True)

    return data_dir


def main():
    """
    Main function to run the daily comic scraper.

    Sets up the daily directory and downloads the current Far Side comics.
    """
    # Create and change to today's data directory
    data_dir = setup_daily_directory()
    os.chdir(data_dir)

    print(f"Saving comics to: {data_dir}")

    # Download the current comics
    success = get_current_comics()

    if success:
        print("Comic download completed successfully!")
    else:
        print("Failed to download comics.")


if __name__ == "__main__":
    main()

