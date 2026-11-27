import pandas as pd
from pathlib import Path

def load_data(file_path):
    file_path = Path(file_path)
    try:
        data = pd.read_csv(file_path)
        return data
    except Exception as e:
        print(f"Error loading data from {file_path}: {e}")
        return None