"""Every game value lives here, so gameplay is easy to tweak at will"""

# Board
GRID_START = 3  # Starting grid is GRID_START x GRID_START
GRID_MAX = 5  # Largest grid after expanding

# Starting resources
START_ENERGY = 5
START_COINS = 10
START_SCORE = 0

# Season
SEASON_DAYS = 30

# Crops
RIPE_GROWTH = 5  # Growth level at which a crop can be harvested

# Action costs and rewards
PLANT_ENERGY = 1
PLANT_COINS = 2  # Takes 2 coins
HARVEST_ENERGY = 1
HARVEST_COINS = 5  # Yields 5 coins
HARVEST_SCORE = 10
SWAT_ENERGY = 1
SWAT_SCORE = 5

# Bugs
EAT_PENALTY = 5  # Score lost when a bug eats a ripe crop
SPREAD_CHANCE = 0.5  # Daily chance a bug spreads to one random orthogonal neighbor
BUGS_START_AFTER_DAY = 2  # New bugs appear after this day
BUG_SPAWN_ATTEMPTS = 2
BUG_SPAWN_CHANCE = 0.5  # Independent chance per attempt

# Upgrades
ENERGY_UPGRADE_AMOUNT = 5
ENERGY_UPGRADE_COSTS = [20, 40, 60]  # Cost increases after each upgrade
MAX_ENERGY = 20
EXPAND_COSTS = {4: 30, 5: 60}  # Price to grow the grid to this size
