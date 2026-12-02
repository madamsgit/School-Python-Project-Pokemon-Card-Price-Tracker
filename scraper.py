'''
Matthew Adams
Python Project - scraper.py - Web Scraper and CSV Manager

Purpose: Backend module for webscraping. Determines if scraping is necessary based on previously accumulated data (in price_history.csv) which allows for use
of the csv as a "cache" to minimize access requests.  Scrapes webdata from pricecharting with given URL and stores historical price history for a given ungraded
card. Functionality for adding or removing card data from price_history.csv.  scrape_all main engine function used for handling requests and possible errors, 
calling scrape_card on all cards in card.txt that requrie it (after checking with should_we_scrape function), ensuring appropriately timed delays between
requests to avoid timeouts from webserver, handles message and progress bar callbacks between scraping thread and main thread, and prints scraping status
to the terminal.
'''

import requests #for HTTP requests to retrieve data from webpage
import json #converts JSON data into python objects (dictionary for this case)
import re #regular expressions for finding historical pricing data on webpage
import csv #reads and writes to csv file
import time #used for delays between scrapes
from datetime import datetime, timezone #handles dates, timestamps, and timezone conversions
from pathlib import Path #used for locating files

#checks to see if a card needs to have pricing data scraped or not. Allows for "price_history.csv" to act as a cache to minimize access requests for scraping.
#only will allow scraping of a card when either it is new to the csv or if it is a new month indicating a price update on the website.
def should_we_scrape(card_set, card_number):

    file_name = Path(__file__).resolve().parent / "price_history.csv"

    #if price_history.csv doesn't exist, then scrape for card
    if not file_name.exists():
        return True

    #open price_history.csv for reading and check if up-to-date pricing data already exists, if so then return false - functions as a cache check to avoid unnceccessary scraping
    with open(file_name, "r", newline ="", encoding = "utf-8") as file:
        reader = csv.DictReader(file)

        #grab todays date
        today = datetime.now()

        for row in reader:
            #if card is found in price_history.csv
            if row["Set"].strip().casefold() == card_set.strip().casefold() and row["Card Number"].strip() == str(card_number).strip():
                #get the cards date and format it for comparison
                date = datetime.strptime(row["Date"], "%Y-%m-%d")

                #if there is a match for a card's scraped pricing data that matches this year and month, the no data from the website is needed for this card
                if date.year == today.year and date.month == today.month:
                    return False

        #if there's no match between month and year within the price_history.csv for a card's pricing data and the current month/year, then we need to scrape
        return True


#function that will scrape the historical card pricing data from PriceCharting for a given card/url
def scrape_card(url):

    #sends request to access webpage
    response = requests.get(url, timeout = 15)

    #raises exceptions for HTTP errors
    response.raise_for_status()

    #AI assisted/generated re (regular expression) used for finding and extracting the JSON object containing historical pricing data from the webpage
    match = re.search(
        r"VGPC\.chart_data\s*=\s*(\{.*?\})\s*;",
        response.text,
        re.DOTALL
    )

    if not match:
        raise ValueError("Could not extract historical pricing data.")

    #converts JSON object into a dictionary which will contain the historical pricing data from website
    chart_data = json.loads(match.group(1))

    #looks for "used" in chart_data dictionary as that contains the pricing data needed for ungraded card
    if "used" not in chart_data:
        raise ValueError("Couldn't find the pricing data for ungraded card.")

    #creates a list of tuples containing historical date and price for card
    historical_prices = []

    #loop through the dictionary containing scraped pricing data, look for ungraded card pricing history and convert to usable data
    for timestamp, price_cents in chart_data["used"]:

        #skip adding any entries where value of card is $0
        if price_cents == 0:
            continue

        #convert time and price into usuable values
        date = datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc)
        price = price_cents / 100

        #add to historical price list
        historical_prices.append((date, price))

    #in case no usable data was extracted
    if not historical_prices:
        raise ValueError("No usable pricing data found.")

    return historical_prices


#creates/writes/appends a file "price_history.csv" to contain the historical pricing data for cards
def save_card_data(card_set, card_name, card_number, historical_prices):

    file_name = Path(__file__).resolve().parent / "price_history.csv"

    #checks if file already exists
    file_exists = file_name.exists()
    existing_records = set()

    #if file exists, make a record of the data to ensure duplicate data isn't appended during the writing process
    if file_exists:
        with open(file_name, "r", newline ="", encoding = "utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                existing_records.add((row["Set"].strip().casefold(),row["Card Number"].strip(), row["Date"]))


    #append data to the file
    with open(file_name, "a", newline = "", encoding = "utf-8") as file:
        writer = csv.writer(file)

        #if file doesn't already exist, create heading row for the csv
        if not file_exists:
            writer.writerow(["Set", "Card", "Card Number", "Date", "Price"])

        #using the list of scraped data, create a record and append it to the file if the record doesn't already exist
        for date, price in historical_prices:
            date_str = date.strftime("%Y-%m-%d")
            record = (card_set.strip().casefold(), str(card_number).strip(), date_str)

            #compare record to be added to the set of existing records and only add if the record is a new entry
            if record not in existing_records:
                writer.writerow([card_set, card_name, card_number, date_str, price])
                existing_records.add(record)


#removes card data from csv file by rewriting csv file without matching card data.
def remove_card_data(card_set, card_number):

    file_name = Path(__file__).resolve().parent / "price_history.csv"

    if not file_name.exists():
        print("File not found.")
        return

    is_card_removed = False

    #reads the csv to find matches of card to remove, and adds to a list all the cards not matching (cards to not be removed) so the rewrite excludes card to be removed
    with open(file_name, "r", newline = "", encoding = "utf-8") as file:
        reader = csv.DictReader(file)
        new_list = []

        for row in reader:
            if not (row["Set"].strip().casefold() == card_set.strip().casefold() and row["Card Number"].strip() == str(card_number).strip()):
                new_list.append(row)
            else:
                is_card_removed = True

    #if card to be removed was not found in the csv, then end process here
    if not is_card_removed:
        print("Card not found.")
        return

    #rewrite the csv file with all cards and data except for the card that was removed
    with open(file_name, "w", newline = "", encoding = "utf-8") as file:
        writer = csv.DictWriter(file, fieldnames = ["Set", "Card", "Card Number", "Date", "Price"])

        writer.writeheader()
        writer.writerows(new_list)

    print("Card data successfully removed.")


#loops through a given list of dictionaries containing card information, determines if card should be scraped by checking "cache"/csv, scrapes card data with 10 second delay, updates csv with scraped data.
#handles different potential HTTP errors and reports number of successful and failed scrapes.
def scrape_all(cards, message_callback=None, progress_callback=None):

    #wraps print within report. prints message to terminal and sends message to message_callback for use in main thread GUI updating
    def report(message):
        print(message)

        if message_callback is not None:
            message_callback(message)

    #reset scraping status data and request attempts (which is used for implementing a delay at right time)
    successful_scrapes = 0
    failed_scrapes = 0
    request_attempts = 0

    #enumerates the cards for scraping progress feedback (1 out of 10 cards scraped for example) then loops through all the cards for scraping
    for index, card in enumerate(cards, start=1):

        #uses callback to update the progress bar in the main thread
        if progress_callback is not None:
            progress_callback(index - 1, len(cards))

        #checks the "cache"/csv file to ensure card needs to be scraped. reports processing info.
        if should_we_scrape(card["set"], card["number"]):

            report(f"Processing card {index} of {len(cards)}: {card["name"]}")

            #try to scrape a card that needs to be scraped
            try:
                #if the card to be scraped is NOT the first one, then add a delay to avoid http request timeouts
                if request_attempts > 0:
                    time.sleep(10)

                request_attempts += 1

                #scrape card and store price history data
                historical_prices = scrape_card(card["url"])

                #add card to the csv along with its scraped price history data
                save_card_data(card["set"], card["name"], card["number"], historical_prices)

                successful_scrapes += 1

                report(f"{card["name"]}: {len(historical_prices)} observations processed")

            #handles HTTP errors
            except requests.exceptions.HTTPError as error:
                status_code = error.response.status_code

                #page not found or bad request error, skip card and continue scraping
                if status_code in (400, 404):
                    report(f"HTTP error {status_code} occurred while scraping {card["name"]}. Skipping card.")
                    failed_scrapes += 1
                    continue

                #forbidden access error, stop scraping
                elif status_code == 403:
                    report(f"HTTP error {status_code}: Forbidden access. Scraping terminated.")
                    failed_scrapes += 1
                    break

                #rate limited, stop scraping
                elif status_code == 429:
                    report(f"HTTP error {status_code}: Rate limited by server. Scraping terminated.")
                    failed_scrapes += 1
                    break

                #other HTTP error occurred, stop scraping
                else:
                    report(f"HTTP error {status_code} occurred while scraping {card["name"]}. Scraping terminated.")
                    failed_scrapes += 1
                    break

            #request related error occurred, stop scraping
            except requests.exceptions.RequestException as error:
                report(f"Request error occurred while scraping {card["name"]}: {error}")
                report("Stopping requests to PriceCharting.")
                failed_scrapes += 1
                break

            #error due to inability to scrape historical pricing data, skip card and continue scraping
            except ValueError as error:
                report(f"Data extraction error for {card["name"]}: {error}")
                failed_scrapes += 1
                continue

        #if the card was found in the cache with up-to-date price history, then report that data was already up-to-date
        else:
            report(f"Card {index} of {len(cards)}: {card["name"]} is already up to date.")

    #ensures progress bar only reaches 100% if loop finishes without encountering a break
    else:
        if progress_callback is not None:
            progress_callback(len(cards), len(cards))

    #reports number of successful and failed scrape attempts (doesn't include cards up-to-date in cache)
    report("\nScraping Summary:")
    report(f"Successful scrapes: {successful_scrapes}")
    report(f"Failed scrapes: {failed_scrapes}")
