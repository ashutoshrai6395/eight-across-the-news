"""Editorial policy and bounded crossword construction."""
import itertools
import re
from dataclasses import dataclass
from random import Random

TOPICS = ("sports", "entertainment", "current_affairs")
# A light prior prevents a single surprise from dominating a tiny sample.
PRIOR = {"headline": (3.6, 4), "specialist": (3.6, 4), "visitor": (2, 4)}


class Policy:
    def __init__(self):
        self.counts = dict(PRIOR)
        self.support = [0, 0, 0]

    def rates(self):
        return {k: a / b for k, (a, b) in self.counts.items()}

    def plan(self):
        # Minimax calibration: penalise the worst-off persona before mean error.
        r = self.rates()
        def loss(detail):
            h = 8 - sum(detail)
            errors = [abs(h*r["headline"] + d*r["specialist"] +
                          (8-h-d)*r["visitor"] - 5.5) for d in detail]
            return max(errors) + sum(errors)/3, max(detail)-min(detail)
        detail = min((v for v in itertools.product(range(5), repeat=3)
                      if sum(v) <= 8), key=loss)
        return (8-sum(detail), *detail)

    def update(self, feedback, solved):
        # Among equally good plans, give extra specialist exposure to readers
        # who have solved fewer entries over the training run.
        self.support = [n + d for n, d in zip(self.support, solved)]
        for kind, hit in feedback:
            a, b = self.counts[kind]
            self.counts[kind] = a+int(hit), b+1


STOP = set("""
above across action actor actress after against all also among and another are
away beat before behind between both brings came ceremony claims close comes could
crosses date day down during each early enough fans film first five floor for
former from games gave gets gives had has have head hears heavy held helped helps
her here him his hits hosts how into issue its join joined just last late later
leaders looks made mark matter may meet men more most move much named new news
next not now off officials one only opening other others out over pair part passes
per photo picked picks place plans played player police prices put puts reaches
report rising roles row said says sent serve served serving set seven shared
sharing she shines show side since some spoke still such support take takes tally
team teams than that the their there these they third this those three time times
tipped together took top trusts trying two under was wedding well while who wife
will wins with work would year years yet youth
""".upper().split())


@dataclass(frozen=True)
class Entry:
    answer: str
    clue: str
    group: int
    article: int
    topic: str
    merit: float


def extract(articles):
    headlines = set(re.findall('[A-Z]+', ' '.join(a['headline'] for a in articles).upper()))
    pool = []
    for i, a in enumerate(articles):
        for j, line in enumerate([a["headline"], *a["body"].split(". ")]):
            line = line.rstrip(".")
            for m in re.finditer(r"\b[A-Za-z]{3,9}\b", line):
                if line[max(0,m.start()-1):m.start()] == "-" or line[m.end():m.end()+1] == "-":
                    continue
                token = m.group()
                answer = token.upper()
                if len(token) < 5 and token.islower():
                    continue
                if answer in STOP or (j and answer in headlines):
                    continue
                clue = line[:m.start()] + '___' + line[m.end():]
                if answer in re.sub('[^A-Z]', '', clue.upper()):
                    continue
                group = 1+TOPICS.index(a["topic"]) if j else 0
                merit = (2.2 if token[0].isupper() else 0) + min(len(token),6)/5
                if not m.start() and token.istitle():
                    merit -= .6
                pool.append(Entry(answer, clue, group, i, a['topic'], merit))
    return pool


def path(row, col, vertical, n):
    return tuple((row + vertical*i, col + (1-vertical)*i) for i in range(n))


def fits(board, cells, vertical, word):
    dr, dc = vertical, 1-vertical
    r, c = cells[0]
    y, x = cells[-1]
    if min(r,c) < 0 or max(y,x) > 8 or (r-dr,c-dc) in board or (y+dr,x+dc) in board:
        return False
    for (r,c), ch in zip(cells, word):
        if (r,c) in board:
            if board[r,c] != ch or (r-dr,c-dc) in board or (r+dr,c+dc) in board:
                return False
        elif (r-dc,c-dr) in board or (r+dc,c+dr) in board:
            return False
    return True


def layouts(pool, quotas, seed, budget=3500):
    rng = Random(seed)
    index = {}
    for e in pool:
        for i, ch in enumerate(e.answer):
            index.setdefault(ch, []).append((e,i))
    visits = 0

    def search(board, chosen, left):
        nonlocal visits
        visits += 1
        if not sum(left):
            if len({e.article for e,_,_ in chosen}) >= min(5,len({e.article for e in pool})):
                return board, chosen
            return
        if visits > budget:
            return
        allowed = set()
        for e in pool:
            if not left[e.group]:
                continue
            if sum(c.article==e.article for c,_,_ in chosen) >= 2:
                continue
            if any(c.answer==e.answer or c.answer in e.clue.upper() or
                   e.answer in c.clue.upper() for c,_,_ in chosen):
                continue
            allowed.add(e)
        if any(n and not any(e.group==i for e in allowed) for i,n in enumerate(left)):
            return
        options = []
        def add(e, r, c, v):
            if r<0 or c<0 or r+v*len(e.answer)>9 or c+(1-v)*len(e.answer)>9:
                return
            cells = path(r,c,v,len(e.answer))
            if not fits(board,cells,v,e.answer):
                return
            fresh = not any(k.article==e.article for k,_,_ in chosen)
            gain = e.merit + 2*fresh + 2*sum(pt in board for pt in cells) + rng.random()*2
            gain += left[e.group]*.32
            options.append((gain,e,cells,v))
        if not board:
            for e in pool:
                if e in allowed:
                    add(e, rng.choice([2,3,4,5,6]), (9-len(e.answer))//2, 0)
        else:
            for (r,c), ch in board.items():
                for v in (0,1):
                    if (r-v,c-1+v) in board or (r+v,c+1-v) in board:
                        continue
                    for e,i in index[ch]:
                        if e in allowed:
                            add(e,r-i*v,c-i*(1-v),v)
        seen = set()
        for _, e, cells, v in sorted(options,key=lambda item:-item[0]):
            if visits > budget:
                break
            if (e,cells) in seen:
                continue
            seen.add((e,cells))
            remain = list(left)
            remain[e.group] -= 1
            res = search({**board, **dict(zip(cells,e.answer))},
                         chosen+[(e,cells,v)], remain)
            if res:
                return res
    return search({},[],quotas)


def create(articles, policy, seed):
    pool = extract(articles)
    q = policy.plan()
    # Equal-cost permutations avoid consistently favouring one specialist.
    possibilities = sorted(set(itertools.permutations(q[1:])))
    rng = Random(seed)
    rng.shuffle(possibilities)
    def burden(v):
        return sum(n*d for n,d in zip(policy.support, v))
    possibilities.sort(key=burden)
    best = None
    for trial in range(5):
        target = (q[0], *possibilities[trial % len(possibilities)])
        result = layouts(pool, target, rng.randrange(10**9), budget=450)
        if not result:
            continue
        board, chosen = result
        cross = sum(len(e.answer) for e,_,_ in chosen)-len(board)
        score = (len({e.article for e,_,_ in chosen})*3 + cross*2 +
                 sum(e.merit for e,_,_ in chosen) + len(board)*.2)
        score -= 4*(burden(target[1:])-burden(possibilities[0]))
        if not best or score > best[0]:
            best = score, board, chosen
    if best is None:
        raise ValueError("No legal eight-word layout within search budget. Supply richer news.")
    _, board, chosen = best
    grid = [''.join(board.get((r,c),'#') for c in range(9)) for r in range(9)]
    starts = sorted({p[0] for _,p,_ in chosen})
    words, groups = [], {}
    for e, cells, v in sorted(chosen,key=lambda t:(t[1][0],t[2])):
        r,c = cells[0]
        key = str(starts.index((r,c))+1) + 'AD'[v]
        groups[key] = e.group
        words.append(dict(id=key,direction=('across','down')[v],row=r+1,col=c+1,
                          answer=e.answer,clue=e.clue,topic=e.topic,
                          source=articles[e.article]['source']))
    return grid, words, groups
