"""One-command replay. Python 3.10+, no services or credentials."""
import argparse
import json
# Clues are extracted in creator.py.
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

from creator import Policy, TOPICS, create, path
from reader import Reader, LIMIT

ROOT = Path(__file__).resolve().parent


def load(folder, day):
    articles = json.loads((folder / f"{day}.json").read_text(encoding='utf8'))
    if not articles:
        raise ValueError(f"No articles for {day}")
    for article in articles:
        source = article["source"]
        url = urlparse(source["url"])
        if (source["published_date"] != day or article["topic"] not in TOPICS or
                url.scheme not in ("http","https") or not url.hostname or
                not all(article[field].strip() for field in ("headline","body")) or
                not source["title"].strip()):
            raise ValueError(f"Bad article metadata for {day}")
    return articles


def public_view(articles, words, who):
    lines = [a['headline'] for a in articles]
    for a in articles:
        if who == a['topic']+'_fan':
            lines.extend(a['body'].split('. '))
    slots = [dict(id=w['id'],clue=w['clue'],
                  cells=path(w['row']-1,w['col']-1,int(w['direction']=='down'),len(w['answer'])))
             for w in words]
    return lines, slots


def play(articles, words, who):
    reader = Reader(*public_view(articles, words, who))
    key = {w["id"]: w["answer"] for w in words}
    attempts = []
    misses = solved = 0
    while reader.pending and misses < LIMIT[who]:
        slot, guess = reader.next_move()
        attempts.append(dict(word=slot["id"],guess=guess))
        if guess == key[slot["id"]]:
            reader.accepted(slot,guess)
            solved += 1
            misses = 0
        else:
            misses += 1
    return dict(persona=who,attempts=attempts,gave_up=misses>=LIMIT[who],words_solved=solved)


def puzzle(articles, day, policy, label, seed):
    grid, words, groups = create(articles,policy,seed)
    plays = [play(articles,words,who) for who in LIMIT]
    return dict(puzzle_id=label,news_date=day,grid=grid,words=words,plays=plays), groups


def observations(game, groups):
    key = {w['id']:w for w in game['words']}
    for p in game['plays']:
        for attempt in p['attempts']:
            w = key[attempt['word']]
            kind = ('headline' if not groups[w['id']] else
                    'specialist' if w['topic']+'_fan' == p['persona'] else 'visitor')
            yield kind, attempt['guess']==w['answer']


def scores(game):
    return [p['words_solved'] for p in game['plays']]


def write(out, name, value):
    out.mkdir(exist_ok=True,parents=True)
    tmp = out/(name+'.tmp')
    tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    tmp.replace(out/name)


def train(folder, days, out):
    policy = Policy()
    history = []
    for i, day in enumerate(days,1):
        game, groups = puzzle(load(folder,day),day,policy,f'train-{i}',i)
        before = policy.plan()[0]
        data = list(observations(game,groups))
        policy.update(data,scores(game))
        after = policy.plan()[0]
        stats = {}
        for k, rate in policy.rates().items():
            results = [hit for kind,hit in data if kind==k]
            stats[k] = dict(hits=sum(results),attempted=len(results),posterior=round(rate,4))
        history.append(dict(round=i,date=day,solved=dict(zip(LIMIT,scores(game))),
                            cumulative_solves=dict(zip(LIMIT,policy.support)),
                            weakest=[who for who,n in zip(LIMIT,policy.support) if n==min(policy.support)],
                            actual_detail_split={topic:list(groups.values()).count(t+1) for t,topic in enumerate(TOPICS)},
                            evidence=stats,change=f"Headline slots {before} -> {after}. "
                            f"Balance {8-after} details across topics. Prefer extra exposure for the lowest cumulative score when layouts allow."))
        print('TRAIN',day,scores(game),before,'->',after)
        write(out/'traces',f'train-{i}.json',game)
        write(out,'improvement_log.json',history)
    return policy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data',type=Path,default=ROOT/'data')
    parser.add_argument('--out',type=Path,default=ROOT/'output')
    parser.add_argument('--submit',type=date.fromisoformat,default=date(2026,12,31))
    parser.add_argument('--train-only',action='store_true')
    args = parser.parse_args()
    days = sorted(p.stem for p in args.data.glob('????-??-??.json') if date.fromisoformat(p.stem)<args.submit)
    if len(days)<5:
        parser.error('Need five training dates.')
    if not args.train_only and (len(days)<8 or days[-1]!=str(args.submit-timedelta(days=1))):
        parser.error('Need eight distinct dates including the day before submission.')
    policy = train(args.data,days[:5],args.out)
    if args.train_only:
        return
    # No feedback or trial selection on the test dates. Same search seeds for control.
    report = []
    for i,day in enumerate(days[-3:],1):
        articles = load(args.data,day)
        final,_ = puzzle(articles,day,policy,f'final-{i}',100+i)
        control,_ = puzzle(articles,day,Policy(),f'control-{i}',100+i)
        print('FINAL',day,scores(control),'->',scores(final))
        write(args.out,f'final-{i}.json',final)
        write(args.out/'traces',f'control-{i}.json',control)
        report.append(dict(day=day,control=scores(control),trained=scores(final)))
    for name in ('control','trained'):
        values = [n for row in report for n in row[name]]
        print(name,'in band',sum(5<=n<=6 for n in values),'of 9',
              'mean distance',round(sum(max(5-n,n-6,0) for n in values)/9,3))
    write(args.out,'comparison.json',report)


if __name__ == '__main__':
    main()
