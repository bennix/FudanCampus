"""One campus registration for both teaching buildings and their courtyard."""
import json
from pathlib import Path
CONFIG=json.loads((Path(__file__).resolve().parents[1]/'config/handan-registration.json').read_text())
def fit_x(x):return CONFIG['anchorX']+CONFIG['xScale']*(x-CONFIG['anchorX'])
def placements():
    return [
        ('library','56',(64/52,1,1),(0,-17.6,.22),(-96.8,0,-80.8)),
        ('teaching2','61',((56.8/43.2)*CONFIG['xScale'],1.1,1),(0,-5.5,.40),(fit_x(20),0,-68.8)),
        ('teaching3',None,(1.1*CONFIG['xScale'],1,1),(fit_x(21.6),103.3,.40),(0,0,0))]
