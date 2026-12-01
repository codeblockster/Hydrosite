import os
from model_integration.common import OUT, ROOT, CHECKPOINT
ORIGINS=os.getenv("HYDROSITE_ORIGINS","http://localhost:3000,http://127.0.0.1:3000").split(",")
LIMITATIONS=["Surface elevation and modeled discharge support exploratory screening."]
