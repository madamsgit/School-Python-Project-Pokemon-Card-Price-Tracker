'''
Matthew Adams
Python Project - cardlist_manager.py - Card List Manager

Purpose: Backend module to manage cards.txt. Loads the data from, adds a card to, removes a card from cards.txt. Can also generate URL using card info for scraping.
'''

from pathlib import Path

#searches for the file "cards.txt" and creates/returns a list of dictionary objects containing the card info. Returns an empty list if the file is not found.
def load_cards():

    file_name = Path(__file__).resolve().parent / "cards.txt"

    card_list = []

    if file_name.exists():
        with open(file_name, "r", newline = "", encoding = "utf-8") as file:

            for line in file:
                split_line = line.strip().split(",")

                if len(split_line) != 4:
                    print(f"Invalid card: {line.strip()}. Skipping card")
                    continue

                card_list.append({"set" : split_line[0], "name" : split_line[1], "number" : split_line[2], "url" : split_line[3]})

    else:
        print("\nFile not found.")

    return card_list


#adds a card to the "cards.txt" file based on the given card info. Checks for duplicate entry and prevents card addition if duplicate. Creates "cards.txt" if it doesn't already exist.
def add_card(card_set, card_name, card_number, url = None):

    card_set = card_set.strip()
    card_name = card_name.strip()
    card_number = str(card_number).strip()

    if url == None:
        url = make_url(card_set, card_name, card_number)

    url = url.strip()

    existing_cards = load_cards()
    card_found = False

    for card in existing_cards:
        if card["set"].strip().casefold() == card_set.casefold() and card["number"].strip() == card_number:
            card_found = True
            break

    if card_found:
        print("Card is already on the list.")

    else:
        file_name = Path(__file__).resolve().parent / "cards.txt"

        with open(file_name, "a", newline = "", encoding = "utf-8") as file:
            file.write(f"{card_set},{card_name},{card_number},{url}\n")


#removes a card from the list of existing cards as well as from the cards.txt file by rewriting cards.txt to exclude card removed
def remove_card(card_set, card_number):

    card_set = card_set.strip()
    card_number = str(card_number).strip()

    existing_cards = load_cards()
    card_found = False

    for card in existing_cards:
        if card["set"].strip().casefold() == card_set.casefold() and card["number"].strip() == card_number:
            card_found = True
            existing_cards.remove(card)
            break

    if not card_found:
        print("Card not found.")

    else:
        file_name = Path(__file__).resolve().parent / "cards.txt"

        with open(file_name, "w", encoding = "utf-8") as file:
            for card in existing_cards:
                file.write(f"{card["set"]},{card["name"]},{card["number"]},{card["url"]}\n")

        print("Card removed successfully.")


#creates and returns a properly formatted url using provided card data (ONLY WORKS FOR MOST POKEMON CARDS ON PRICECHARTING)
def make_url(card_set, card_name, card_number):

    card_set = card_set.strip().lower().replace(" ", "-")
    card_name = card_name.strip().lower().replace(" ", "-")
    card_number = str(card_number).strip()

    url = f"https://www.pricecharting.com/game/pokemon-{card_set}/{card_name}-{card_number}"

    return url