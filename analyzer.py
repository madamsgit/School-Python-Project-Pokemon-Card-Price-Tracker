'''
Matthew Adams
Python Project - analyzer.py - CSV Reader and Data Analyzer

Purpose: Backend module for analyzing the card data and running linear and weighted linear regression in order to predict pricing in the future.
Also consolidates all of the predicted price changes as percentages and averages them to createa an overall market trend prediction.
Can read the CSV and retrieve historical pricing data for a particular card, get a set of unique card entries fron the CSV, get all of the pricing data
in the csv and pair it with the unique entry for each card, convert the pricing data into datapoints (x and y values) to be used for regression,
perform linear and weighted linear regression to get prediction lines, predict a cards price in 30, 90, and 180 days since its last recorded card price,
create a graph of the price history data points including regression predictions lines for the GUI, and predict overall market trend using card data.
'''

import csv 
from matplotlib.figure import Figure #creates regression graphs for the GUI
from datetime import datetime 
from pathlib import Path

#reads from csv "price_history.csv" contained in same folder as .py scripts and finds all pricing data for specific card, then returns list of tuples of (datetime, price)
def read_csv(card_set, card_number):

    file_name = Path(__file__).resolve().parent / "price_history.csv"

    if not file_name.exists():
        return []

    with open(file_name, "r", newline = "", encoding = "utf-8") as file:

        reader = csv.DictReader(file)

        #Using card number and set, read each row of csv and find matches, then take date and price of match and add to list as tuple
        historical_prices = [(datetime.strptime(row["Date"], "%Y-%m-%d"), float(row["Price"])) for row in reader if row["Set"].strip().casefold() == card_set.strip().casefold() and row["Card Number"].strip() == str(card_number).strip()]

    #sort by the first value in the tuple which is the date
    historical_prices.sort()

    return historical_prices

#reads from csv "price_history.csv" and collects unique card entries into a set of tuples to easily eliminate duplicates
def get_unique_entries():

    file_name = Path(__file__).resolve().parent / "price_history.csv"

    if not file_name.exists():
        return set()

    #returns a set that only contains unique card entries for set, card, and number by adding it to a set which will automatically prevent duplicate entries from being added
    with open(file_name, "r", newline = "", encoding = "utf-8") as file:
    
            reader = csv.DictReader(file)

            unique_entries = {(row["Set"], row["Card"], row["Card Number"]) for row in reader}

    return unique_entries

#gets and organizes all card data by having a single entry (set, name, number) for each unique card as well as its entire price history (dates and prices) - 3 strings and a list of tuples per entry
def get_all_prices():

    unique_entries = sorted(get_unique_entries())

    all_historical_prices = []

    #creates a list of cards (tuples) that contain just once instance of a cards set, name, and number, along with a list of tuples containing the historical pricing data (date, price)
    for entry in unique_entries:
        card_set, card_name, card_number = entry
        all_historical_prices.append((card_set, card_name, card_number, read_csv(card_set, card_number)))

    return all_historical_prices


#creates x (time) and y (price) lists for regression. Converts dates in historical prices list of tuples into days elapsed since first record.
def convert_to_datapoints(historical_prices):

    if not historical_prices:
        raise ValueError("Historical pricing data does not exist.")

    #grabs the initial date for pricing history for a card
    start_time = historical_prices[0][0]

    #creates a list containing dates converted into days from initial pricing data available
    days_from_start = [(date - start_time).days for date, price in historical_prices]

    prices = [price for date, price in historical_prices]

    return days_from_start, prices

#calculates a prediction line using linear regression
def linear_regression(x_values, y_values):

    if len(x_values) != len(y_values) or len(x_values) < 2:
        raise ValueError("Not sufficient data for regression calculation.")

    x_mean = sum(x_values) / len(x_values)
    y_mean = sum(y_values) / len(y_values)

    numer = sum((x-x_mean) * (y-y_mean) for x,y in zip(x_values, y_values))
    denom = sum((x-x_mean)**2 for x in x_values)

    if denom == 0:
        raise ValueError("Not sufficient data for regression calculation.")

    m = numer / denom
    b = y_mean - m * x_mean

    return m, b

#calculates a prediction line using simple weighted linear regression with emphasis on recency. 
def weighted_linear_regression(x_values, y_values):

    #need same number of x and y values, needs at least 2 data points
    if len(x_values) != len(y_values) or len(x_values) < 2:
        raise ValueError("Not sufficient data for regression calculation.")

    #creates a list of weights [1,2,3,...,total_number_of_datapoints]
    weights = list(range(1, len(x_values) + 1))

    #sum the weights for data normalization
    total_weight = sum(weights)

    #calculate mean, but use weights. This puts more emphasis or "weight" on more recent price data points
    x_mean = sum(w*x for w,x in zip(weights, x_values)) / total_weight
    y_mean = sum(w*y for w,y in zip(weights, y_values)) / total_weight

    #numerator and denominator for the slope of the prediction line, uses weights
    numer = sum(w * (x-x_mean) * (y-y_mean) for w,x,y in zip(weights, x_values, y_values))
    denom = sum(w * (x-x_mean)**2 for w,x in zip(weights, x_values))

    #dividing by 0 is a bad time, throw and error instead
    if denom == 0:
        raise ValueError("Not sufficient data for regression calculation.")

    #calculate the weighted slope and y-intercept of the regression prediction line
    m = numer / denom
    b = y_mean - m * x_mean

    return m, b

#plots the regression lines along with the actual data points, returns as an object for use by the GUI
def reg_plotter(x_values, y_values, m, b, weighted_m, weighted_b):

    lin_predict = [m*x +b for x in x_values]
    weight_predict = [weighted_m*x + weighted_b for x in x_values]

    fig = Figure(figsize=(10,6))
    ax = fig.add_subplot(111)

    ax.plot(x_values, y_values, "o-", label="Historical Prices")
    ax.plot(x_values, lin_predict, "--", label="Linear Regression")
    ax.plot(x_values, weight_predict, "--", label="Weighted Regression")

    ax.set_xlabel("Time elapsed (Days)")
    ax.set_ylabel("Price ($)")
    ax.set_title("Pokémon Card Price Regression Comparison")
    ax.legend()
    ax.grid(True)

    fig.tight_layout()
    return fig

#creates a list of predictions for 30, 90, and 180 days out from latest price using line of best fit data from either linear or weighted linear regression
def predict(x_values, m, b):

    #get most recent date with historical pricing data for a card
    last = max(x_values)

    #predictions will be 30, 90, and 180 days out from last (or most recent date with pricing data)
    future = [30,90,180]

    predictions = []

    #gets price prediction for a card at 30, 90, and 180 days into the future
    for days in future:
        future_x = last + days
        pred_price = m * future_x + b
        #adds predictions, if prediction is negative, then instead add $0 as the prediction since negative value makes no sense here
        predictions.append((days, max(0, pred_price)))

    return predictions

#main engine function for analyzing the price history data and making predictions. Will run linear and weighted regression on all cards individually
#as well as calculate the 30, 90, 180 day predictions for both models. Creates a dictionary for each card containing all accumulated data for the card
#and regression/prediction data to be used by the GUI. Returns the list of dictionaries for all analyzed cards
def analyze(all_prices):

    card_results = []

    for card_set, card_name, card_number, prices in all_prices:

        try:
            #converts dates to days since first pricing data for regression calculation, stores as the x and y values for regression
            x_values, y_values = convert_to_datapoints(prices)

            #gets the slope and y-intercept for the prediction line using linear and weighted linear regression
            m, b = linear_regression(x_values, y_values)
            w_m, w_b = weighted_linear_regression(x_values, y_values)

            #uses prediction line info and days (x values) to find price at 30, 90, and 180 days in the future (since latest price)
            linear_pred = predict(x_values, m, b)
            weighted_pred = predict(x_values, w_m, w_b)

            #store the latest price to be used as a cards current price
            last_price = prices[-1][1]

            #this shouldn't happen but just in case it does, then throw error. All scraped prices are already checked and skipped if they are 0 or negative.
            #protects against manually entered incorrect pricing data.
            if last_price <= 0:
                raise ValueError("Invalid card data analyzed: Last reported card price must be greater than $0")

            #comprehensive dictionary representing all the cards data, price history, and price prediction information
            card_results.append({
                "set": card_set,
                "name": card_name,
                "number": card_number, 
                "last_price": last_price, 
                "prices": prices, 
                "x_values": x_values, 
                "y_values": y_values, 
                "linear_m": m,
                "linear_b": b,
                "weighted_m": w_m,
                "weighted_b": w_b,
                "linear_prediction": linear_pred,
                "weighted_prediction": weighted_pred
                })

        #skips card analysis if an error occurs during the regression/prediction processes
        except ValueError as error:
            print(f"Cannot analyze card {card_name} number {card_number} from set {card_set}.\n{error} Skipping card.")
            continue

    return card_results


#takes the dictionary of all analyzed cards and runs a market trend prediction by converting all prediction comparisons to each cards latest price,
#converting into percentages, summing all the percentages and then averaging them to get market predictions for 30. 90, and 180 days for both linear
#regression predictions and weighted linear regression predictions. Returns the market prediction data for use by the GUI.
def predict_market(card_results):

    if not card_results:
        return {}

    #store the market prediction as a dictionary with the prediction time as the key and the linear/weighted prediction prices as the values
    market_prediction = {30:[0,0], 90:[0,0], 180:[0,0]}

    for card in card_results:
        last_price = card["last_price"]
        lin_predict = card["linear_prediction"]
        w_predict = card["weighted_prediction"]

        for linear, weighted in zip(lin_predict, w_predict):
            days, lpred = linear
            _, wpred = weighted

            #calculate percentages for both models of the change using latest price and future predicted prices
            lin_percent = (lpred - last_price)/last_price * 100
            w_percent = (wpred - last_price)/last_price * 100

            #sum all of the predicted percentage changes over time
            market_prediction[days][0] += lin_percent
            market_prediction[days][1] += w_percent

    #average the values for the summed linear prediction percentages and weighted prediction percentages
    for value in market_prediction.values():
        value[0] /= len(card_results)
        value[1] /= len(card_results)

    return market_prediction
    