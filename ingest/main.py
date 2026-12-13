import os
import time

def get_config():
    return {
        "mongo_uri": os.environ.get("MONGO_URI", "mongodb://mongo:27017"),
        "mongo_db": os.environ.get("MONGO_DB", "albert_planner"),
    }

def main(max_loops=None):
    config = get_config()
    print(f"ingest placeholder running, db={config['mongo_db']}", flush=True)
    loops = 0
    while max_loops is None or loops < max_loops:
        time.sleep(3600)  
        loops += 1

if __name__ == "__main__":
    main()