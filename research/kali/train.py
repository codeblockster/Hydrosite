from pathlib import Path
from model_integration import edsr
d=Path('research/kali')
edsr.DEST=d/'heldout_model'
edsr.TILES=[p for p in edsr.TILES if p.name not in (d/'exclude.txt').read_text().splitlines()]
edsr.train()
