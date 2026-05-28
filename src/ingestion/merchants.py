"""UK merchant catalogue for synthetic Open Banking transaction generation."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

TransactionDirection = Literal["DEBIT", "CREDIT"]
Cadence = Literal["daily", "weekly", "biweekly", "monthly", "quarterly", "yearly", "random"]


@dataclass(frozen=True)
class Merchant:
    name: str
    raw_description: str
    category_hint: str
    amount_min: float
    amount_max: float
    direction: TransactionDirection
    cadence: Cadence
    probability: float = 1.0


UK_MERCHANTS: list[Merchant] = [
    # Income
    Merchant("ACME Payroll", "ACME LTD SALARY", "Income", 3800.0, 3800.0, "CREDIT", "monthly"),
    Merchant("HMRC", "HMRC TAX REFUND", "Income", 80.0, 350.0, "CREDIT", "yearly", 0.3),

    # Rent / Housing
    Merchant("Foxtons", "FOXTONS RENT DD", "Rent", 1450.0, 1450.0, "DEBIT", "monthly"),
    Merchant("Octopus Energy", "OCTOPUS ENERGY DD", "Bills", 65.0, 130.0, "DEBIT", "monthly"),
    Merchant("Thames Water", "THAMES WATER DD", "Bills", 28.0, 42.0, "DEBIT", "monthly"),
    Merchant("Hyperoptic", "HYPEROPTIC BROADBAND", "Bills", 30.0, 35.0, "DEBIT", "monthly"),
    Merchant("Vodafone UK", "VODAFONE UK MOBILE", "Bills", 18.0, 28.0, "DEBIT", "monthly"),
    Merchant("LB Hackney Council", "LB HACKNEY COUNCIL TAX", "Bills", 145.0, 145.0, "DEBIT", "monthly"),

    # Groceries
    Merchant("Tesco", "TESCO STORES 2456", "Groceries", 8.0, 65.0, "DEBIT", "weekly", 2.5),
    Merchant("Sainsburys", "SAINSBURYS S/MKTS", "Groceries", 12.0, 70.0, "DEBIT", "weekly", 1.5),
    Merchant("Lidl", "LIDL GB LONDON", "Groceries", 6.0, 40.0, "DEBIT", "weekly", 1.0),
    Merchant("M&S Food", "M&S SIMPLY FOOD", "Groceries", 4.0, 25.0, "DEBIT", "weekly", 0.8),

    # Transport
    Merchant("TfL", "TFL TRAVEL CH", "Transport", 1.75, 9.40, "DEBIT", "daily", 1.4),
    Merchant("National Rail", "TRAINLINE.COM", "Transport", 8.0, 65.0, "DEBIT", "random", 0.3),
    Merchant("Uber", "UBER *TRIP HELP.UBER", "Transport", 6.0, 28.0, "DEBIT", "random", 0.5),
    Merchant("Bolt", "BOLT.EU", "Transport", 5.0, 22.0, "DEBIT", "random", 0.3),

    # Eating out / coffee
    Merchant("Pret a Manger", "PRET A MANGER 0123", "Eating Out", 4.50, 12.0, "DEBIT", "weekly", 2.0),
    Merchant("Greggs", "GREGGS PLC", "Eating Out", 3.0, 8.0, "DEBIT", "weekly", 1.0),
    Merchant("Caffe Nero", "CAFFE NERO LONDON", "Eating Out", 3.50, 9.0, "DEBIT", "weekly", 1.0),
    Merchant("Starbucks", "STARBUCKS COFFEE CO", "Eating Out", 4.0, 11.0, "DEBIT", "weekly", 0.7),
    Merchant("Deliveroo", "DELIVEROO LONDON", "Eating Out", 12.0, 38.0, "DEBIT", "weekly", 0.8),
    Merchant("Nandos", "NANDOS LONDON", "Eating Out", 14.0, 32.0, "DEBIT", "random", 0.4),
    Merchant("Wagamama", "WAGAMAMA", "Eating Out", 16.0, 42.0, "DEBIT", "random", 0.3),

    # Subscriptions
    Merchant("Spotify", "SPOTIFY UK", "Subscriptions", 11.99, 11.99, "DEBIT", "monthly"),
    Merchant("Netflix", "NETFLIX.COM", "Subscriptions", 10.99, 17.99, "DEBIT", "monthly"),
    Merchant("Amazon Prime", "AMAZON PRIME", "Subscriptions", 8.99, 8.99, "DEBIT", "monthly"),
    Merchant("ChatGPT Plus", "OPENAI *CHATGPT", "Subscriptions", 20.0, 20.0, "DEBIT", "monthly"),
    Merchant("Gym Group", "THE GYM GROUP LTD", "Subscriptions", 24.99, 24.99, "DEBIT", "monthly"),

    # Shopping
    Merchant("Amazon UK", "AMAZON.CO.UK", "Shopping", 6.0, 95.0, "DEBIT", "random", 0.9),
    Merchant("ASOS", "ASOS.COM", "Shopping", 18.0, 120.0, "DEBIT", "random", 0.3),
    Merchant("Uniqlo", "UNIQLO REGENT ST", "Shopping", 25.0, 110.0, "DEBIT", "random", 0.15),
    Merchant("Boots", "BOOTS PHARMACY", "Shopping", 4.0, 35.0, "DEBIT", "random", 0.4),

    # Entertainment / leisure
    Merchant("Vue Cinemas", "VUE CINEMAS", "Entertainment", 9.0, 18.0, "DEBIT", "random", 0.2),
    Merchant("Tate Modern", "TATE GALLERY SHOP", "Entertainment", 12.0, 30.0, "DEBIT", "random", 0.1),

    # Transfers / savings
    Merchant("Vanguard ISA", "VANGUARD INVESTOR DD", "Savings", 200.0, 200.0, "DEBIT", "monthly"),
    Merchant("Monzo Pot", "MONZO POT TRANSFER", "Savings", 50.0, 200.0, "DEBIT", "monthly"),
]