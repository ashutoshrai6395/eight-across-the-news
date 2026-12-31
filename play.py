"""Export a standalone, offline human playtest. No Javascript libraries."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
games = [json.loads((root/f'output/final-{i}.json').read_text(encoding='utf8')) for i in (1,2,3)]
template = (root/'play.html').read_text(encoding='utf8')
dest = root/'output/play.html'
dest.write_text(template.replace('/*DATA*/[]',json.dumps(games).replace('<','\\u003c')),encoding='utf8')
print('Open', dest, 'in your browser.')
