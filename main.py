'''
Matthew Adams
Python Project - main.py - Pokemon Price Tracker App

Purpose: Frontend GUI interface and main execution loop. Uses a class to represent the whole app.  Includes all GUI elements
and allows for backend calls through user interaction with app buttons. Allows for user to initiate card scraping, modifying of
the tracked card list (and cards.txt), removing from the historical pricing data (price_history.csv), and navigation between tabs
that show the card manager, the analyzed card data for a user selected card, and a market prediction tab showing the market prediction
based on the data in the price_history.csv.
Also initiates a background thread and the scraping process on the thread to ensure app responsiveness, while disabling interactable
features of the app that may cause app failures or data issues during scrape. Majority of the code for GUI elements was generated using AI.
GUI/frontend implementation was done with assistance from AI.
'''

import tkinter as tk #handles/creates GUI window and widgets
from tkinter import ttk, messagebox #themed widgets and popup dialog boxes
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg #embeds Matplotlib graphs into Tkniter

import threading #used to scrape on a background thread to reduce impact on GUI

#imports from the other .py modules
from cardlist_manager import load_cards, add_card, remove_card
from analyzer import get_all_prices, analyze, predict_market, reg_plotter, get_unique_entries
from scraper import remove_card_data, scrape_all


# Partially AI generated class with AI assisted writing here and there. 
# All uses of AI are referenced in comments above individual methods
# Main application class responsible for managing the GUI,
# coordinating data collection and analysis, and handling user interactions.
class PriceTrackerApp:

    def __init__(self, root):

        self.root = root

        #cards in cards.txt
        self.cards = []

        #analyzed card data
        self.card_results = []

        #market predictions
        self.market_prediction = {}


        #following attributes are shared and updated between threads using callbacks:
        #boolean to set the proper state of the app when scraping/not scraping
        self.is_scraping = False
        #lock for the thread to prevent simultaneous access to shared scraping attributes
        self.scrape_lock = threading.Lock()
        #holds the status message sent from scraper
        self.scrape_message = ""
        #number of cards scraped/processed
        self.scrape_completed = 0
        #total number of cards to scrape/process
        self.scrape_total = 0
        #boolean to show if scraping has finished or not
        self.scrape_finished = False
        #Stores exceptions from scraping
        self.scrape_error = None


        #sets app window title, initial launch size, and minimum size - AI assisted
        self.root.title("Pokémon Price Tracker")
        self.root.geometry("1200x1000")
        self.root.minsize(950, 800)

        #AI - Color palette
        self.background = "#111827"
        self.surface = "#1E293B"
        self.border = "#334155"
        self.text = "#F8FAFC"
        self.secondary_text = "#94A3B8"
        self.accent = "#2563EB"
        self.positive = "#34D399"
        self.negative = "#F87171"

        self.root.configure(bg=self.background)

        #AI - Build the GUI when app is created in main
        self.configure_styles()
        self.create_header()
        self.create_toolbar()
        self.create_status_bar()
        self.create_tabs()

        #Loads data from existing cards.txt and price_history.csv, updates GUI with # of tracked cards, performs regression, predictions, and market predictions on dataset if available
        self.refresh_data()

        #register window closing event - allows for override of function handling exiting app (clicking the X) - AI generated
        self.root.protocol("WM_DELETE_WINDOW", self.close_application)


    #loads the data from cards.txt and price_history.csv into app, counts number of loaded cards, fetches prices from csv and runs the analyze to store into card_results
    #uses card_results with predict_market function to return and store market predictions 
    def refresh_data(self):

        #loads cards from cards.txt
        self.cards = load_cards()

        #counts cards that were loaded and updates the GUI to show the number of cards being tracked (cards in cards.txt)
        self.tracked_count.configure(text=f"{len(self.cards)} tracked cards")

        #get the price list for each card in the price_history.csv and run analyze() to calculate linear and weighted regression predictive data for each card
        self.card_results = analyze(get_all_prices())

        #runs a market prediction via predict_market on entire set of card data and stores the 30, 90, and 180 day % growth or decline predictions of card market.
        self.market_prediction = predict_market(self.card_results)

        #if card_results is populated, enable market and analysis tabs, else keep tabs disabled.
        if self.card_results:
            self.notebook.tab(self.market_tab, state="normal")
            self.notebook.tab(self.analysis_tab, state="normal")

            #update GUI to display the card market overview obtained through predict_market()
            self.create_market_overview()

            #update GUI to display the individual card analysis obtained through analyze(), including individual card predictions and graphs
            self.create_card_analysis()

        else:
            self.notebook.select(self.manage_tab)
            self.notebook.tab(self.market_tab, state="disabled")
            self.notebook.tab(self.analysis_tab, state="disabled")

        #populates the manage cards tab with GUI features and cards currently in cards.txt and price_history.csv in order to add and remove cards
        self.create_manage_cards()

    #callback methods for safely sharing data between the background scraping thread and the main GUI thread
    #updates the scraping status message, uses lock to ensure no interference from messages being passed between threads (app and scraping)
    def update_scrape_message(self, message):

        with self.scrape_lock:
            self.scrape_message = message

    #updates the progress bar attributes for scraping, uses lock to ensure no interference from updates to shared attributes being simultaneously accessed by both threads
    def update_scrape_progress(self, completed, total):

        with self.scrape_lock:
            self.scrape_completed = completed
            self.scrape_total = total


    #AI - Prevents the application from closing during an active scraping operation
    def close_application(self):

        if self.is_scraping:
            messagebox.showwarning(
                "Scraping in Progress",
                "Please wait for scraping to finish before closing the application."
            )
            return

        self.root.destroy()


    #AI generated GUI design functions for building the GUI
    def configure_styles(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TFrame",
            background=self.background
        )

        style.configure(
            "TLabel",
            background=self.background,
            foreground=self.text,
            font=("Segoe UI", 11)
        )

        style.configure(
            "Title.TLabel",
            font=("Segoe UI", 24, "bold")
        )

        style.configure(
            "Subtitle.TLabel",
            foreground=self.secondary_text,
            font=("Segoe UI", 11)
        )

        style.configure(
            "TButton",
            background=self.surface,
            foreground=self.text,
            borderwidth=0,
            padding=(15, 10),
            font=("Segoe UI", 10)
        )

        style.map(
            "TButton",
            background=[
                ("disabled", self.border),
                ("active", self.border)
            ]
        )

        style.configure(
            "Accent.TButton",
            background=self.accent,
            foreground=self.text
        )

        style.map(
            "Accent.TButton",
            background=[
                ("disabled", self.border),
                ("active", "#1D4ED8")
            ]
        )

        style.configure(
            "TNotebook",
            background=self.background,
            borderwidth=0
        )

        style.configure(
            "TNotebook.Tab",
            background=self.surface,
            foreground=self.secondary_text,
            padding=(25, 12),
            font=("Segoe UI", 11)
        )

        style.map(
            "TNotebook.Tab",
            background=[
                ("selected", self.border),
                ("active", self.border)
            ],
            foreground=[
                ("disabled", "#475569"),
                ("selected", self.text)
            ],
            padding=[
                ("selected", (25, 16)),
                ("!selected", (25, 8))
            ]
        )

        style.configure(
            "Horizontal.TProgressbar",
            background=self.accent,
            troughcolor=self.surface,
            borderwidth=0
        )

        style.configure(
            "Surface.TFrame",
            background=self.surface
        )

        style.configure(
            "Section.TLabel",
            font=("Segoe UI", 20, "bold")
        )

        style.configure(
            "Surface.TLabel",
            background=self.surface,
            foreground=self.text
        )

        style.configure(
            "MetricTitle.TLabel",
            background=self.surface,
            foreground=self.secondary_text,
            font=("Segoe UI", 11)
        )

        style.configure(
            "MetricValue.TLabel",
            background=self.surface,
            foreground=self.text,
            font=("Segoe UI", 26, "bold")
        )

        style.configure(
            "Positive.TLabel",
            background=self.surface,
            foreground=self.positive,
            font=("Segoe UI", 24, "bold")
        )

        style.configure(
            "Negative.TLabel",
            background=self.surface,
            foreground=self.negative,
            font=("Segoe UI", 24, "bold")
        )

        style.configure(
            "TCombobox",
            fieldbackground=self.surface,
            background=self.surface,
            foreground=self.text,
            arrowcolor=self.text,
            bordercolor=self.border,
            padding=8
        )

        style.map(
            "TCombobox",
            fieldbackground=[("readonly", self.surface)],
            foreground=[("readonly", self.text)],
            selectbackground=[("readonly", self.surface)],
            selectforeground=[("readonly", self.text)]
        )

        self.root.option_add(
            "*TCombobox*Listbox.background",
            self.surface
        )

        self.root.option_add(
            "*TCombobox*Listbox.foreground",
            self.text
        )

        self.root.option_add(
            "*TCombobox*Listbox.selectBackground",
            self.accent
        )

        style.configure(
            "Treeview",
            background=self.surface,
            fieldbackground=self.surface,
            foreground=self.text,
            bordercolor=self.border,
            rowheight=28,
            font=("Segoe UI", 10)
        )

        style.configure(
            "Treeview.Heading",
            background=self.border,
            foreground=self.text,
            font=("Segoe UI", 10, "bold"),
            padding=8
        )

        style.map(
            "Treeview",
            background=[("selected", self.accent)],
            foreground=[("selected", self.text)]
        )

        style.map(
            "Treeview.Heading",
            background=[("active", self.border)]
        )

        style.configure(
            "TEntry",
            fieldbackground=self.background,
            foreground=self.text,
            insertcolor=self.text,
            bordercolor=self.border,
            lightcolor=self.border,
            darkcolor=self.border,
            padding=6
        )

        style.configure(
            "Danger.TButton",
            background="#991B1B",
            foreground=self.text
        )

        style.map(
            "Danger.TButton",
            background=[
                ("disabled", self.border),
                ("active", "#B91C1C")
            ]
        )

    #AI - creates the header
    def create_header(self):

        header = ttk.Frame(self.root, padding=(25, 10))
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Pokémon Price Tracker",
            style="Title.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            header,
            text="Historical pricing and market predictions",
            style="Subtitle.TLabel"
        ).pack(anchor="w")

    #AI - creates toolbar at the top
    def create_toolbar(self):

        toolbar = ttk.Frame(self.root, padding=(25, 5))
        toolbar.pack(fill="x")

        self.scrape_button = ttk.Button(
            toolbar,
            text="Collect Pricing Data",
            style="Accent.TButton",
            command=self.start_scraping
        )
        self.scrape_button.pack(side="left")

        self.progress_bar = ttk.Progressbar(
            toolbar,
            mode="determinate",
            length=250
        )
        self.progress_bar.pack(side="left", padx=20)

        self.tracked_count = ttk.Label(
            toolbar,
            text="0 tracked cards",
            style="Subtitle.TLabel"
        )
        self.tracked_count.pack(side="right")

    #AI - creates the tabs and tab behaviors
    def create_tabs(self):

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=10
        )

        self.market_tab = ttk.Frame(self.notebook)
        self.analysis_tab = ttk.Frame(self.notebook)
        self.manage_tab = ttk.Frame(self.notebook)

        self.notebook.add(
            self.manage_tab,
            text="Manage Cards"
        )

        self.notebook.add(
            self.analysis_tab,
            text="Card Analysis"
        )

        self.notebook.add(
            self.market_tab,
            text="Market Overview"
        )

        # Disable analysis tabs until data is available
        self.notebook.tab(self.market_tab, state="disabled")
        self.notebook.tab(self.analysis_tab, state="disabled")

        self.notebook.select(self.manage_tab)

    #AI - creates status bar for scraping
    def create_status_bar(self):

        status_bar = ttk.Frame(self.root, padding=(25, 10))
        status_bar.pack(fill="x", side="bottom")

        self.status_label = ttk.Label(
            status_bar,
            text="Ready",
            style="Subtitle.TLabel"
        )
        self.status_label.pack(side="left")

        ttk.Label(
            status_bar,
            text="Data source: PriceCharting",
            style="Subtitle.TLabel"
        ).pack(side="right")

    #AI - creates the market overview tab contents
    def create_market_overview(self):

        # Clear existing widgets before rebuilding the tab
        for widget in self.market_tab.winfo_children():
            widget.destroy()

        container = ttk.Frame(self.market_tab, padding=25)
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text="Market Overview",
            style="Section.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            container,
            text="Projected market performance based on historical pricing data",
            style="Subtitle.TLabel"
        ).pack(anchor="w", pady=(5, 20))

        # Number of analyzed cards
        summary = ttk.Frame(
            container,
            style="Surface.TFrame",
            padding=20
        )
        summary.pack(fill="x", pady=(0, 20))

        ttk.Label(
            summary,
            text="Cards analyzed",
            style="MetricTitle.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            summary,
            text=str(len(self.card_results)),
            style="MetricValue.TLabel"
        ).pack(anchor="w")

        # Container for the three prediction panels
        forecasts = ttk.Frame(container)
        forecasts.pack(fill="x")

        for column, days in enumerate((30, 90, 180)):

            forecasts.columnconfigure(
                column,
                weight=1,
                uniform="forecast"
            )

            panel = ttk.Frame(
                forecasts,
                style="Surface.TFrame",
                padding=20
            )

            panel.grid(
                row=0,
                column=column,
                sticky="nsew",
                padx=5
            )

            ttk.Label(
                panel,
                text=f"{days}-Day Forecast",
                style="Surface.TLabel",
                font=("Segoe UI", 14, "bold")
            ).pack(anchor="w", pady=(0, 20))

            linear, weighted = self.market_prediction[days]

            for model, prediction in (
                ("Linear Regression", linear),
                ("Weighted Regression", weighted)
            ):

                ttk.Label(
                    panel,
                    text=model,
                    style="MetricTitle.TLabel"
                ).pack(anchor="w")

                if prediction > 0:
                    value_style = "Positive.TLabel"
                elif prediction < 0:
                    value_style = "Negative.TLabel"
                else:
                    value_style = "MetricValue.TLabel"

                ttk.Label(
                    panel,
                    text=f"{prediction:+.2f}%",
                    style=value_style
                ).pack(anchor="w", pady=(0, 15))

        ttk.Label(
            container,
            text="Predictions represent the average projected percentage change across all successfully analyzed cards.",
            style="Subtitle.TLabel",
            wraplength=850
        ).pack(anchor="w", pady=20)

    #AI - creates the card analysis tab contents
    def create_card_analysis(self):

        # Clear existing widgets
        for widget in self.analysis_tab.winfo_children():
            widget.destroy()

        # Create a scrollable canvas for the Card Analysis tab
        canvas = tk.Canvas(
            self.analysis_tab,
            background=self.background,
            highlightthickness=0
        )

        self.analysis_canvas = canvas

        page_scrollbar = ttk.Scrollbar(
            self.analysis_tab,
            orient="vertical",
            command=canvas.yview
        )

        canvas.configure(yscrollcommand=page_scrollbar.set)

        page_scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        # Create the container inside the scrollable canvas
        container = ttk.Frame(canvas, padding=15)

        canvas_window = canvas.create_window(
            (0, 0),
            window=container,
            anchor="nw"
        )

        # Update the scrollable area when the content changes
        container.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        # Keep the container width equal to the canvas width
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(
                canvas_window,
                width=event.width
            )
        )

        ttk.Label(
            container,
            text="Card Analysis",
            style="Section.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            container,
            text="Select a card to view historical pricing and predictions.",
            style="Subtitle.TLabel"
        ).pack(anchor="w", pady=(5, 15))

        # Generate dropdown options
        card_options = [
            f"{card['set']} - {card['name']} (#{card['number']})"
            for card in self.card_results
        ]

        self.card_dropdown = ttk.Combobox(
            container,
            values=card_options,
            state="readonly",
            font=("Segoe UI", 11)
        )

        self.card_dropdown.pack(fill="x", pady=(0, 15))

        self.card_dropdown.bind(
            "<<ComboboxSelected>>",
            self.display_card_analysis
        )

        # Container for selected card information
        self.card_details = ttk.Frame(container)
        self.card_details.pack(fill="both", expand=True)

        # Select the first card by default
        if card_options:
            self.card_dropdown.current(0)
            self.display_card_analysis()

        self.bind_analysis_mousewheel(canvas)

    #AI - Scroll the Card Analysis page using the mouse wheel
    def scroll_analysis_page(self, event):

        canvas = self.analysis_canvas

        if canvas.bbox("all")[3] > canvas.winfo_height():
            canvas.yview_scroll(
                -int(event.delta / 120),
                "units"
            )

        return "break"

    #AI - Bind mouse-wheel scrolling to Card Analysis widgets
    def bind_analysis_mousewheel(self, widget):

        if isinstance(widget, (ttk.Combobox, ttk.Scrollbar)):
            return

        widget.bind("<MouseWheel>", self.scroll_analysis_page)

        for child in widget.winfo_children():
            self.bind_analysis_mousewheel(child)
            
    #AI - displays to the card analysis tab
    def display_card_analysis(self, event=None):

        selected_index = self.card_dropdown.current()

        if selected_index == -1:
            return

        card = self.card_results[selected_index]

        if hasattr(self, "graph_canvas"):
            self.graph_canvas.figure.clear()
            del self.graph_canvas

        # Clear information from the previous selection
        for widget in self.card_details.winfo_children():
            widget.destroy()

        top_panel = ttk.Frame(self.card_details)
        top_panel.pack(fill="x", pady=(0, 10))

        # Latest historical price
        summary = ttk.Frame(
            top_panel,
            style="Surface.TFrame",
            padding=15
        )
        summary.pack(side="left", fill="y", padx=(0, 10))

        ttk.Label(
            summary,
            text="Latest Historical Price",
            style="MetricTitle.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            summary,
            text=f"${card['last_price']:,.2f}",
            style="MetricValue.TLabel"
        ).pack(anchor="w")

        # Prediction table
        predictions = ttk.Frame(
            top_panel,
            style="Surface.TFrame",
            padding=10
        )
        predictions.pack(side="left", fill="both", expand=True)

        headers = (
            "Time Frame",
            "Linear Regression",
            "Weighted Regression"
        )

        for column, heading in enumerate(headers):

            predictions.columnconfigure(
                column,
                weight=1,
                uniform="prediction"
            )

            ttk.Label(
                predictions,
                text=heading,
                style="MetricTitle.TLabel"
            ).grid(
                row=0,
                column=column,
                pady=(0, 10)
            )

        for row, (linear, weighted) in enumerate(
            zip(
                card["linear_prediction"],
                card["weighted_prediction"]
            ),
            start=1
        ):

            days, linear_price = linear
            _, weighted_price = weighted

            ttk.Label(
                predictions,
                text=f"{days} days",
                style="Surface.TLabel"
            ).grid(row=row, column=0, pady=2)

            for column, price in enumerate(
                (linear_price, weighted_price),
                start=1
            ):

                if price > card["last_price"]:
                    color = self.positive

                elif price < card["last_price"]:
                    color = self.negative

                else:
                    color = self.text

                ttk.Label(
                    predictions,
                    text=f"${price:,.2f}",
                    style="Surface.TLabel",
                    foreground=color
                ).grid(row=row, column=column, pady=2)

        self.display_regression_graph(card)
        self.bind_analysis_mousewheel(self.card_details)


    #AI - displays the regression graph from reg_plotter() into the GUI
    def display_regression_graph(self, card):

        #calls the reg_plotter function in analyzer.py to create a figure object of the graph
        fig = reg_plotter(
            card["x_values"],
            card["y_values"],
            card["linear_m"],
            card["linear_b"],
            card["weighted_m"],
            card["weighted_b"]
        )

        fig.set_size_inches(10, 5)

        # Apply dark theme to the graph
        fig.set_facecolor(self.surface)

        ax = fig.axes[0]
        ax.set_facecolor(self.surface)

        ax.title.set_color(self.text)
        ax.xaxis.label.set_color(self.secondary_text)
        ax.yaxis.label.set_color(self.secondary_text)

        ax.tick_params(colors=self.secondary_text)

        for spine in ax.spines.values():
            spine.set_color(self.border)

        ax.grid(True, color=self.border, alpha=0.6)

        # Set line colors
        ax.lines[0].set_color("#60A5FA")
        ax.lines[1].set_color("#FBBF24")
        ax.lines[2].set_color("#34D399")

        # Apply dark theme to legend
        ax.legend(
            facecolor=self.surface,
            edgecolor=self.border,
            labelcolor=self.text
        )

        fig.set_layout_engine("tight")

        # Embed the figure inside Tkinter
        self.graph_canvas = FigureCanvasTkAgg(
            fig,
            master=self.card_details
        )

        self.graph_canvas.get_tk_widget().configure(height=500)
        self.graph_canvas.get_tk_widget().pack(fill="x")
        self.graph_canvas.draw_idle()

    #AI GENERATED METHOD:
    # Creates the Manage Cards tab, allowing the user to view, add, and remove
    # tracked cards, as well as permanently delete historical pricing data.
    # Uses a scrollable canvas to keep all sections accessible on smaller windows.
    def create_manage_cards(self):

        # Clear existing widgets before rebuilding the Manage Cards tab
        for widget in self.manage_tab.winfo_children():
            widget.destroy()

        # Create a canvas and vertical scrollbar for the entire Manage Cards tab
        canvas = tk.Canvas(
            self.manage_tab,
            background=self.background,
            highlightthickness=0
        )

        page_scrollbar = ttk.Scrollbar(
            self.manage_tab,
            orient="vertical",
            command=canvas.yview
        )

        # Connect the canvas and scrollbar so they update together
        canvas.configure(yscrollcommand=page_scrollbar.set)

        page_scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        # Create the main container inside the scrollable canvas
        container = ttk.Frame(canvas, padding=15)

        canvas_window = canvas.create_window(
            (0, 0),
            window=container,
            anchor="nw"
        )

        # Update the scrollable area whenever the container changes size
        container.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        # Adjust the container width whenever the canvas changes size
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(
                canvas_window,
                width=event.width
            )
        )

        # Scroll the Manage Cards page when the mouse wheel is used but only when content exceeds visible canvas height
        def scroll_page(event):

            if container.winfo_height() > canvas.winfo_height():
                canvas.yview_scroll(int(-event.delta / 120), "units")

            return "break"


        # Display the page heading and description
        ttk.Label(
            container,
            text="Manage Cards",
            style="Section.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            container,
            text="Add or remove tracked cards and manage historical pricing data.",
            style="Subtitle.TLabel"
        ).pack(anchor="w", pady=(5, 15))

        # Create the tracked cards section
        tracked_panel = ttk.Frame(
            container,
            style="Surface.TFrame",
            padding=10
        )
        tracked_panel.pack(fill="both", expand=True, pady=(0, 10))

        # Display the number of currently tracked cards
        ttk.Label(
            tracked_panel,
            text=f"Tracked Cards ({len(self.cards)})",
            style="Surface.TLabel",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(0, 10))

        # Create a separate container for the tracked cards table and its scrollbar
        table_frame = ttk.Frame(
            tracked_panel,
            style="Surface.TFrame"
        )
        table_frame.pack(fill="both", expand=True)

        # Create a table that allows the user to select one tracked card at a time
        self.tracked_table = ttk.Treeview(
            table_frame,
            columns=("set", "name", "number"),
            show="headings",
            selectmode="browse",
            height=5
        )

        # Define the table column headings
        self.tracked_table.heading("set", text="Set")
        self.tracked_table.heading("name", text="Card Name")
        self.tracked_table.heading("number", text="Number")

        # Configure the width and alignment of each table column
        self.tracked_table.column("set", width=250)
        self.tracked_table.column("name", width=300)
        self.tracked_table.column("number", width=100, anchor="center")

        # Create a vertical scrollbar specifically for the tracked cards table
        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tracked_table.yview
        )

        # Connect the table and its scrollbar
        self.tracked_table.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(side="right", fill="y")

        self.tracked_table.pack(
            side="left",
            fill="both",
            expand=True
        )

        # Populate the table with all currently tracked cards
        for card in self.cards:

            self.tracked_table.insert(
                "",
                "end",
                values=(
                    card["set"],
                    card["name"],
                    card["number"]
                )
            )

        # Create a button that removes the selected card from the tracked cards list
        self.remove_button = ttk.Button(
            tracked_panel,
            text="Remove Selected Card",
            command=self.remove_selected_card
        )

        self.remove_button.pack(anchor="w", pady=(10, 0))

        # Create the Add Card section
        add_panel = ttk.Frame(
            container,
            style="Surface.TFrame",
            padding=10
        )
        add_panel.pack(fill="x", pady=(0, 10))

        ttk.Label(
            add_panel,
            text="Add a Card",
            style="Surface.TLabel",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(0, 10))

        # Create a container for the required card information fields
        fields = ttk.Frame(
            add_panel,
            style="Surface.TFrame"
        )
        fields.pack(fill="x")

        # Allow all three columns to expand equally when resizing the window
        for column in range(3):
            fields.columnconfigure(column, weight=1)

        # Create the set name input field
        ttk.Label(
            fields,
            text="Set Name",
            style="MetricTitle.TLabel"
        ).grid(row=0, column=0, sticky="w")

        self.set_entry = ttk.Entry(fields)
        self.set_entry.grid(
            row=1, column=0, sticky="ew", padx=(0, 10)
        )

        # Create the card name input field
        ttk.Label(
            fields,
            text="Card Name",
            style="MetricTitle.TLabel"
        ).grid(row=0, column=1, sticky="w")

        self.name_entry = ttk.Entry(fields)
        self.name_entry.grid(
            row=1, column=1, sticky="ew", padx=(0, 10)
        )

        # Create the card number input field
        ttk.Label(
            fields,
            text="Card Number",
            style="MetricTitle.TLabel"
        ).grid(row=0, column=2, sticky="w")

        self.number_entry = ttk.Entry(fields)
        self.number_entry.grid(
            row=1, column=2, sticky="ew"
        )

        # Create an optional input field for a custom PriceCharting URL
        ttk.Label(
            add_panel,
            text="PriceCharting URL (optional)",
            style="MetricTitle.TLabel"
        ).pack(anchor="w", pady=(10, 0))

        self.url_entry = ttk.Entry(add_panel)
        self.url_entry.pack(fill="x")

        # Inform the user that the URL can be generated automatically
        ttk.Label(
            add_panel,
            text="Leave the URL blank to generate it automatically.",
            style="MetricTitle.TLabel"
        ).pack(anchor="w", pady=(3, 10))

        # Create a button that adds the entered card to the tracked cards list
        self.add_button = ttk.Button(
            add_panel,
            text="Add Card",
            style="Accent.TButton",
            command=self.add_new_card
        )

        self.add_button.pack(anchor="w")

        # Create the Historical Data Management section
        history_panel = ttk.Frame(
            container,
            style="Surface.TFrame",
            padding=10
        )
        history_panel.pack(fill="x")

        ttk.Label(
            history_panel,
            text="Historical Data Management",
            style="Surface.TLabel",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(0, 5))

        # Inform the user of the purpose of historical data deletion
        ttk.Label(
            history_panel,
            text="Permanently delete stored pricing history for a card.",
            style="MetricTitle.TLabel"
        ).pack(anchor="w", pady=(0, 10))

        # Retrieve and sort all unique cards with stored historical pricing data
        self.history_entries = sorted(get_unique_entries())

        # Format each card into a readable string for the dropdown menu
        history_options = [
            f"{card_set} - {card_name} (#{card_number})"
            for card_set, card_name, card_number
            in self.history_entries
        ]

        # Create a dropdown menu containing all cards with historical data
        self.history_dropdown = ttk.Combobox(
            history_panel,
            values=history_options,
            state="readonly",
            font=("Segoe UI", 11)
        )

        self.history_dropdown.pack(fill="x", pady=(0, 10))

        # Create a button that permanently deletes the selected card's pricing history
        self.delete_button = ttk.Button(
            history_panel,
            text="Delete Historical Data",
            style="Danger.TButton",
            command=self.delete_historical_data
        )

        self.delete_button.pack(anchor="w")

        # Display a selection prompt if historical data exists.
        # Otherwise, disable the dropdown and deletion button.
        if history_options:
            self.history_dropdown.set(
                "Select a card with historical data"
            )
        else:
            self.history_dropdown.set(
                "No historical data available"
            )
            self.history_dropdown.configure(state="disabled")
            self.delete_button.configure(state="disabled")

        # Recursively bind mouse-wheel scrolling to the page widgets,
        # excluding the tracked cards table and dropdown menu
        def bind_mousewheel(widget):

            if isinstance(widget, (ttk.Treeview, ttk.Combobox, ttk.Scrollbar)):
                return

            widget.bind("<MouseWheel>", scroll_page)

            for child in widget.winfo_children():
                bind_mousewheel(child)

        bind_mousewheel(canvas)


    #Some AI assistance
    #removes card from tracked cards after prompting user for confirmation (cards.txt)
    #does not remove historical pricing data (price_history.csv)
    def remove_selected_card(self):

        selected = self.tracked_table.selection()

        if not selected:
            messagebox.showwarning(
                "No Card Selected",
                "Please select a card to remove."
            )
            return

        card_set, card_name, card_number = (
            self.tracked_table.item(selected[0], "values")
        )

        confirmed = messagebox.askyesno(
            "Remove Tracked Card",
            f"Remove {card_name} (#{card_number}) from tracked cards?\n\n"
            "Existing historical pricing data will be preserved."
        )

        if not confirmed:
            return

        #function call to remove the card
        remove_card(card_set, card_number)

        #verify that the card was removed
        remaining_cards = load_cards()

        card_found = any(
            card["set"].strip().casefold() == card_set.strip().casefold()
            and str(card["number"]).strip() == str(card_number).strip()
            for card in remaining_cards
        )

        if card_found:
            messagebox.showerror(
                "Removal Failed",
                "The card could not be removed."
            )
            return

        #reload the data to account for removed card
        self.refresh_data()

        self.status_label.configure(
            text=f"{card_name} removed from tracked cards."
        )

    #Some AI assistance
    #adds card to the tracked card list (cards.txt), does not add card to price_history.csv, thats done through scraping
    def add_new_card(self):

        card_set = self.set_entry.get().strip()
        card_name = self.name_entry.get().strip()
        card_number = self.number_entry.get().strip()
        url = self.url_entry.get().strip()

        # Validate required fields
        if not all((card_set, card_name, card_number)):
            messagebox.showwarning(
                "Missing Information",
                "Set name, card name, and card number are required."
            )
            return

        # Prevent commas from interfering with cards.txt
        if any("," in value for value in (
            card_set, card_name, card_number, url
        )):
            messagebox.showwarning(
                "Invalid Input",
                "Card information cannot contain commas."
            )
            return

        # Check for duplicate cards
        card_found = any(
            card["set"].strip().casefold() == card_set.casefold()
            and str(card["number"]).strip() == card_number
            for card in self.cards
        )

        if card_found:
            messagebox.showwarning(
                "Duplicate Card",
                "This card is already being tracked."
            )
            return

        # Generate URL automatically if left blank
        if not url:
            url = None

        #uses add_card function from cardlist_manager.py to add the card
        add_card(card_set, card_name, card_number, url)

        # Verify that the card was added
        updated_cards = load_cards()

        card_found = any(
            card["set"].strip().casefold() == card_set.casefold()
            and str(card["number"]).strip() == card_number
            for card in updated_cards
        )

        if not card_found:
            messagebox.showerror(
                "Addition Failed",
                "The card could not be added."
            )
            return

        #refresh the GUI
        self.refresh_data()

        self.status_label.configure(
            text=f"{card_name} added to tracked cards."
        )

    #AI - removes card data from price_history.csv after prompting user for confirmation
    def delete_historical_data(self):

        selected_index = self.history_dropdown.current()

        if selected_index == -1:
            messagebox.showwarning(
                "No Card Selected",
                "Please select a card whose historical data you want to delete."
            )
            return

        card_set, card_name, card_number = (
            self.history_entries[selected_index]
        )

        confirmed = messagebox.askyesno(
            "Delete Historical Data",
            f"Permanently delete all historical pricing data for "
            f"{card_name} (#{card_number}) from {card_set}?\n\n"
            "This will not remove the card from tracked cards.\n\n"
            "This action cannot be undone.",
            icon="warning"
        )

        if not confirmed:
            return

        #call to scraper.py's remove_card_data function that will remove a card's data from price_history.csv
        remove_card_data(card_set, card_number)

        # Verify that historical data was removed
        remaining_entries = get_unique_entries()

        card_found = any(
            existing_set.strip().casefold() == card_set.strip().casefold()
            and str(existing_number).strip() == str(card_number).strip()
            for existing_set, _, existing_number in remaining_entries
        )

        if card_found:
            messagebox.showerror(
                "Deletion Failed",
                "The historical data could not be deleted."
            )
            return

        #refresh the GUI
        self.refresh_data()

        self.status_label.configure(
            text=f"Historical data deleted for {card_name}."
        )




    #used at start of scraping process to set app into "scraping mode" i.e. disable buttons that may interfere with scrape data, reset
    #the progress bar, ensure we can scrape, update shared class attributes using lock, create new thread for scraping,
    #calling the class function that will perform the scrape, and schedule GUI to update progress bar every 100 miliseconds
    def start_scraping(self):

        #prevents multiple scrapes from running simultaneously
        if self.is_scraping:
            return

        #ensures there are cards to scrape
        if not self.cards:
            messagebox.showwarning(
                "No Tracked Cards",
                "Add at least one card before collecting pricing data."
            )
            return

        #scraping is go for launch
        self.is_scraping = True

        #resets the shared scraping attributes
        with self.scrape_lock:
            self.scrape_message = "Starting scrape..."
            self.scrape_completed = 0
            self.scrape_total = len(self.cards)
            self.scrape_finished = False
            self.scrape_error = None

        #AI GUI stuff to keep buttons/tabs from being accessible during scrape
        # Reset progress bar and status message
        self.progress_bar.configure(value=0, maximum=len(self.cards))

        self.status_label.configure(
            text="Starting scrape..."
        )

        # Disable buttons to prevent simultaneous file modifications
        self.scrape_button.configure(state="disabled")
        self.add_button.configure(state="disabled")
        self.remove_button.configure(state="disabled")
        self.delete_button.configure(state="disabled")

        # Disable analysis tabs during scraping
        self.notebook.select(self.manage_tab)
        self.notebook.tab(self.analysis_tab, state="disabled")
        self.notebook.tab(self.market_tab, state="disabled")


        #creates background thread for scraping using run_scraping method sending in a tuple containing the cards.txt info to scrape
        self.scrape_thread = threading.Thread(target=self.run_scraping, args=(self.cards,))

        #start the background thread for scraping
        self.scrape_thread.start()

        # Schedule the GUI to check scraping progress
        self.root.after(100, self.check_scrape_progress)


    #the execution of the scraping process. This will be run in a background thread as per the start_scraping function
    def run_scraping(self, cards):

        #calls the scrape_all method in scraper.py, this starts the actual scraping process
        try:
            scrape_all(cards, message_callback=self.update_scrape_message, progress_callback=self.update_scrape_progress)

        #if an accounted for exception occurs, sets scrape_error shared attribute to a string representing the error
        except Exception as error:
            with self.scrape_lock:
                self.scrape_error = str(error)

        #occurs no matter which block executes. Ensures that it executes in case of unexpected exceptions or a return occurs for some reason.
        #this communicates the update from the background thread that scraping is finished by updating the shared attribute with a lock
        finally:
            with self.scrape_lock:
                self.scrape_finished = True


    #GUI thread (main thread) reading of shared attributes that are updated by the background scraping thread
    def check_scrape_progress(self):

        #read shared scraping attributes while holding the lock
        with self.scrape_lock:
            message = self.scrape_message
            completed = self.scrape_completed
            total = self.scrape_total
            finished = self.scrape_finished
            error = self.scrape_error

        #update GUI with the latest scraping information - AI assisted
        self.status_label.configure(text=message)
        self.progress_bar.configure(value=completed, maximum=total)

        #continue checking progress every 100 miliseconds if scraping is still running - AI assisted
        if not finished:
            self.root.after(100, self.check_scrape_progress)
            return

        #restore the application after scraping has ended
        self.is_scraping = False
        self.refresh_data()
        self.scrape_button.configure(state="normal")

        #report the outcome of the scraping. updates the labels in the GUI based on finished scraping status - AI assisted
        if error is not None:
            self.status_label.configure(text="Scraping failed.")
            messagebox.showerror("Scraping Error", error)

        elif completed < total:
            self.status_label.configure(text="Scraping terminated early.")

        else:
            self.status_label.configure(text="Finished processing tracked cards.")


#Runs the app!

if __name__ == "__main__":

    #create the app window using Tkinter
    root = tk.Tk()

    #initializes the app
    app = PriceTrackerApp(root)

    #start the GUI event loop
    root.mainloop()