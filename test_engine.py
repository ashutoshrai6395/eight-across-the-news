"""Run after python run.py. Independent checks on the artefacts and agent contracts."""
import copy
import json
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from creator import Policy, fits, path
from reader import LIMIT, Reader
from run import ROOT, load, play, public_view


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


class Contracts(unittest.TestCase):
    def test_geometry_and_evidence(self):
        files = list((ROOT/"output").rglob("*-?.json"))
        self.assertEqual(len(files), 11)
        for f in files:
            p = read(f)
            grid = p['grid']
            self.assertEqual(len(grid),9)
            self.assertTrue(all(re.fullmatch('[A-Z#]{9}',row) for row in grid))
            runs = []
            for v in [0,1]:
                rows = [''.join(line) for line in zip(*grid)] if v else grid
                for i, row in enumerate(rows):
                    for m in re.finditer('[A-Z]{2,}',row):
                        rc = (m.start(),i) if v else (i,m.start())
                        runs.append((rc,v,m.group()))
            self.assertEqual(len(runs),8)
            starts = sorted({rc for rc,_,_ in runs})
            self.assertEqual(len(set(w['answer'] for w in p['words'])),8)
            docs = load(ROOT/'data',p['news_date'])
            cells = []
            for w in p['words']:
                rc = w['row']-1,w['col']-1
                v = int(w['direction']=='down')
                self.assertIn((rc,v,w['answer']),runs)
                self.assertEqual(w['id'],str(starts.index(rc)+1)+'AD'[v])
                cells.append(set(path(*rc,v,len(w['answer']))))
                doc = next(d for d in docs if d['source']==w['source'])
                self.assertEqual(doc['topic'],w['topic'])
                completed = w['clue'].replace('___',w['answer']).upper()
                self.assertIn(completed,(doc['headline']+' '+doc['body']).upper())
                self.assertEqual(w['clue'].count('___'),1)
            reached = cells[0].copy()
            for _ in cells:
                for cell_set in cells:
                    if reached & cell_set:
                        reached.update(cell_set)
            self.assertEqual(reached,{(r,c) for r,row in enumerate(grid)
                                      for c,ch in enumerate(row) if ch!='#'})
            for record in p['plays']:
                self.assertEqual(record,play(docs,p['words'],record['persona']))

    def test_view_and_key_invariance(self):
        p = read(ROOT/'output/final-1.json')
        docs = load(ROOT/'data',p['news_date'])
        fake = copy.deepcopy(p['words'])
        for w in fake:
            w['answer'] = 'Z'*len(w['answer'])
            w['source'] = {}
        for who in LIMIT:
            view = public_view(docs,p['words'],who)
            self.assertEqual(view,public_view(docs,fake,who))
            self.assertTrue(all(set(s)=={'id','clue','cells'} for s in view[1]))
            for d in docs:
                self.assertIn(d['headline'],view[0])
                self.assertEqual(d['body'].split('. ')[0] in view[0],who==d['topic']+'_fan')

    def test_no_memory_and_crossings(self):
        slots = [dict(id="1A",clue="A ___",cells=path(0,0,0,3))]
        a = Reader(["A CAT","A BAT"],slots)
        b = Reader(["A CAT","A BAT"],slots)
        a.accepted(dict(cells=[(0,0)]),"B")
        self.assertEqual(a.next_move()[1],"BAT")
        self.assertEqual(b.next_move()[1],"CAT")
        self.assertFalse(b.ink)

    def test_streak_reset_and_empty_guess(self):
        p=read(ROOT/'output/final-1.json')
        for who, limit in LIMIT.items():
            with patch.object(Reader,'predict',return_value=(0,'')):
                record=play([],p['words'],who)
                self.assertEqual(len(record['attempts']),limit)
                self.assertTrue(record['gave_up'])
        answers = iter(['','',p['words'][2]['answer'],'','','','',''])
        def scripted(self):
            return self.pending.pop(0),next(answers)
        with patch.object(Reader,'next_move',scripted):
            self.assertEqual(len(play([],p['words'],'sports_fan')['attempts']),6)

    def test_policy_reacts_to_opposite_feedback(self):
        hard, easy = Policy(), Policy()
        for agent,hit in [(hard,False),(easy,True)]:
            agent.update([('headline',True)]*6+[('specialist',True)]*6+
                         [('visitor',hit)]*12,[4,4,4] if not hit else [8,8,8])
        self.assertGreater(hard.plan()[0],easy.plan()[0])

    def test_no_side_touch_or_overrun(self):
        self.assertFalse(fits({(2,2):'A'},path(3,1,0,3),0,'CAT'))
        self.assertFalse(fits({},path(8,7,0,3),0,'CAT'))

    def test_bad_source(self):
        with patch.object(Path,'read_text',return_value='[]'):
            with self.assertRaises(ValueError):
                load(ROOT,'2026-12-01')


if __name__=='__main__':
    unittest.main()
