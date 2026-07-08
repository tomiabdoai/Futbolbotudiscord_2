# Configuration options for the Discord Football Match Bot

TOKEN = "YOUR_BOT_TOKEN_HERE"  # Set this in your environment variables on Render
DEFAULT_PREFIX = "!"

# Value Tiers for Multipliers
# 1-50M€ -> 1
# 50-100M€ -> 2
# 100-150M€ -> 3
# 150-200M€ -> 4
# Max 200M€
def get_multiplier(val_m):
    if val_m <= 50:
        return 1
    elif val_m <= 100:
        return 2
    elif val_m <= 150:
        return 3
    else:
        return 4

# Available Formations (10 different tactical options)
FORMATIONS = {
    "4-4-2": ["KL", "SLB", "STP1", "STP2", "SĞB", "SLKNT", "MDO1", "MDO2", "SĞKNT", "SNT1", "SNT2"],
    "4-3-3": ["KL", "SLB", "STP1", "STP2", "SĞB", "MDO", "OOS1", "OOS2", "SLKNT", "SNT", "SĞKNT"],
    "4-2-3-1": ["KL", "SLB", "STP1", "STP2", "SĞB", "MDO1", "MDO2", "SLKNT", "OOS", "SĞKNT", "SNT"],
    "3-5-2": ["KL", "STP1", "STP2", "STP3", "SLKNT", "MDO1", "MDO2", "OOS", "SĞKNT", "SNT1", "SNT2"],
    "4-1-2-1-2": ["KL", "SLB", "STP1", "STP2", "SĞB", "MDO", "MO1", "MO2", "OOS", "SNT1", "SNT2"],
    "4-5-1": ["KL", "SLB", "STP1", "STP2", "SĞB", "SLKNT", "MDO1", "MDO2", "MDO3", "SĞKNT", "SNT"],
    "5-3-2": ["KL", "SLB", "STP1", "STP2", "STP3", "SĞB", "MDO1", "MDO2", "OOS", "SNT1", "SNT2"],
    "3-4-3": ["KL", "STP1", "STP2", "STP3", "SLKNT", "MDO1", "MDO2", "SĞKNT", "SNT1", "SNT2", "SNT3"],
    "4-2-4": ["KL", "SLB", "STP1", "STP2", "SĞB", "MDO1", "MDO2", "SLKNT", "SNT1", "SNT2", "SĞKNT"],
    "5-4-1": ["KL", "SLB", "STP1", "STP2", "STP3", "SĞB", "SLKNT", "MDO1", "MDO2", "SĞKNT", "SNT"]
}
