import os
import argparse
from dotenv import load_dotenv

def parse_args():
    p = argparse.ArgumentParser(description="Gmail JSON invoices → Google Sheets journal entries")
    p.add_argument("--after", required=True, help="Inclusive start date (YYYY-MM-DD)")
    p.add_argument("--before", required=True, help="Exclusive end date (YYYY-MM-DD)")
    p.add_argument("--spreadsheet-id", help="Target Google Sheet ID")
    p.add_argument("--spreadsheet-name", help="Target Google Sheet name; created if missing")
    p.add_argument("--dry-run-dir", help="Parse *.json from local directory instead of Gmail")
    p.add_argument("--default-payment-account", default=None, help="Fallback payment account label (overrides env)")
    return p.parse_args()

def load_env():
    load_dotenv()
    env = {
        "SPREADSHEET_ID": os.getenv("SPREADSHEET_ID", ""),
        "SPREADSHEET_NAME": os.getenv("SPREADSHEET_NAME", "Accounting_Invoices"),
        "DEFAULT_PAYMENT_ACCOUNT": os.getenv("DEFAULT_PAYMENT_ACCOUNT", "BAC TC"),
    }
    return env
