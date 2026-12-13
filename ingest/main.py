import os
import time

def get_config():
    return {
        "mongo_uri": os.environ.get("MONGO_URI", "mongodb://mongo:27017"),
        "mongo_db": os.environ.get("MONGO_DB", "albert_planner"),
    }

def main():
    config = get_config()
    print(f"ingest placeholder running, db={config['mongo_db']}", flush=True)
    while True: 
        time.sleep(3600)

if __name__ == "__main__":
    main()