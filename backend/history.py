import json
import os

HISTORY_FILE =  "data/monitoring_history.json"

def save_result(result):
    os.makedirs("data", exist_ok=True)

    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE,"r") as file:
            history = json.load(file)

    else:
        history = []

    history.append(result)

    with open(HISTORY_FILE,"w") as file:
        json.dump(history, file, indent=4)

def get_history():

    if not os.path.exists(HISTORY_FILE):
        return []

    with open(HISTORY_FILE, "r") as file:
        return json.load(file)

