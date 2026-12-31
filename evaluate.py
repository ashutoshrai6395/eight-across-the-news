"""Robustness diagnostic only. Never writes to the submission or selects a seed."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory
from run import ROOT, Policy, Path, load, train, puzzle, scores


def main():
    days = sorted(p.stem for p in (ROOT/'data').glob('*.json'))
    with TemporaryDirectory() as work, redirect_stdout(StringIO()):
        learned = train(ROOT/'data',days[:5],Path(work))
    class Fixed(Policy):
        def plan(self):
            return 4,1,1,2
    for name, policy in [('prior',Policy()),('fixed-four',Fixed()),('learned',learned)]:
        values = Counter()
        for day in days[-3:]:
            for seed in (11,22,33):
                news = load(ROOT/'data',day)
                game,_ = puzzle(news,day,policy,'diagnostic',seed)
                values.update(scores(game))
        print(name,dict(sorted(values.items())), 'in band', values[5]+values[6], '/',sum(values.values()))


if __name__ == '__main__':
    main()
