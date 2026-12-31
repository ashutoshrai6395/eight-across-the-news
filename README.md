# Eight Across the News

A crossword creator learns how much of a daily puzzle should be answerable from headlines. Three readers see different portions of the same newsroom feed. A referee checks their guesses. Only the creator keeps state across days.

## Reproduce in one command

Use Python 3.10 or later (tested on 3.12). Run in this directory, with no packages, account, model download or network connection.

```sh
python run.py
```

This starts from the prior, plays five days, freezes the policy, then writes three new puzzles and paired controls. It replaces the generated JSON files under `output/`. On Windows the command can also be run with `py`. Use `python run.py --out scratch` to keep a separate run. To play as a human, run `python play.py` and open `output/play.html` locally. The root HTML is a template. The human playtest has a reveal button and is entirely separate from the agent.

### Check the run

```sh
python -m unittest -v
python evaluate.py
```

The tests rescan every grid, match every completed clue with its dated article, replay the attempts, check the three information boundaries and test memory reset, crossings, stopping and counterfactual feedback. The diagnostic reruns paired alternatives on seeds 11, 22 and 33. It never writes or chooses a submission.

For the independent assignment validator, put the original `check_puzzle.py` in this directory and run these commands. The starter files belong to the assignment provider and are separate from this repository.

```sh
python check_puzzle.py output/final-1.json
python check_puzzle.py output/final-2.json
python check_puzzle.py output/final-3.json
```

## Results for the 31 December 2026 submission snapshot

| Edition | Sports | Entertainment | Current affairs | Headline entries |
|---|---:|---:|---:|---:|
| 23 Dec | 4 | 4 | 4 | 2 |
| 24 Dec | 6 | 5 | 5 | 4 |
| 25 Dec | 5 | 6 | 5 | 4 |
| 26 Dec | 5 | 5 | 6 | 4 |
| 27 Dec | 6 | 5 | 5 | 4 |
| 28 Dec, frozen | 5 | 5 | 6 | 4 |
| 29 Dec, frozen | 5 | 5 | 6 | 4 |
| 30 Dec, frozen | 5 | 5 | 6 | 4 |

On the same three final dates and seeds the unchanged starting policy got 4/4/4 each day. Its mean distance to the nearest acceptable score was 1.0 word, versus 0 for the trained policy. Measured per play, distance is max(5 − solved, solved − 6, 0). The objective penalises overshooting too.

**Stronger control.** On three additional layout seeds per final day the prior hit the band 0/27 times. Both a hand-set four-headline mix and the learned mix hit 27/27. The learner discovered a good simple strategy. There is no evidence here that it beats a well-informed editor. These are repeated simulations on just three dates, not 27 independent people.

## Follow one guess through the system

1. **News input.** Each daily file contains six original short news briefs, two per beat, written from date-specific reporting. Each contains an editorial headline, the full short body and upstream title, date and URL. The input is prepared ahead of the run with AI assistance. The app does not scrape live sites or redistribute their full articles. The reader's specialist material is the complete local brief. No answer, clue, word list, target score or grid is stored in the input.
2. **Creator.** `creator.extract` masks eligible 3–9 letter tokens, removes common words and prevents detail answers appearing in headlines. One gap reconstructs one source sentence. `layouts` grows a connected component by matching letters. It rejects side touching, parallel overlaps, overflow and extensions. Search is bounded to five deterministic restarts of 450 nodes each and favours distinct stories, crossings and named entities. Only legal layouts compete. The player is never consulted in layout search.
3. **Reader.** `run.public_view` exposes only slot IDs, clues, coordinates, headlines and the reader's own beat text. `reader.py` has no answer-key argument. It ranks words of matching length by nearby context, text overlap and confirmed crossings. It attempts the highest-confidence remaining slot once, abstaining when evidence is weak. It gets no corrected letters when wrong. The referee counts empty guesses, resets after a hit and stops at 3, 4 or 6 consecutive misses. A new reader starts each game. The reader cannot see the source metadata or the solution grid via its interface. This is an in-process separation, not a hostile-code sandbox.
4. **Learning.** `Policy.update` estimates success separately for headline, in-beat detail and out-of-beat detail attempts. Each posterior mean is (prior successes + observed hits) / (prior mass + attempts). Priors are 0.9, 0.9 and 0.5 with mass 4. For H headline entries and D details in a persona's beat, predicted solves are H × headline rate + D × specialist rate + (8 − H − D) × visitor rate. The planner enumerates mixes to minimise worst absolute deviation from 5.5 plus mean absolute deviation. Tied mixes favour readers with fewer cumulative solves when the grid permits. Only attempted words update the rates. No round number tells the policy what to select.
5. **Audit.** The first round produced 0/11 successful visitor guesses. The visitor estimate dropped from 0.5 to 0.133 and the plan moved from two headline slots to four. It stayed there as the evidence accumulated. `output/improvement_log.json` records per-round counts, actual detail allocation, posterior means and next plan. `output/traces/` contains full training and control attempts. The three `final-*.json` files use a frozen policy. `comparison.json` reports sports, entertainment and current affairs in that order.

## Replacing a news day

Copy the schema in `data/` to a new YYYY-MM-DD.json. Use accurate independent headlines and full short bodies, real source URLs and matching publication dates. Include multiple stories for each supported beat (sports, entertainment, current_affairs). Use self-contained sentences and avoid abbreviations with internal full stops. The engine checks metadata consistency. Human verification of upstream facts and dates remains necessary.

Run `python run.py --submit YYYY-MM-DD` with the intended sending date. The first five eligible files are training and the last three are final. At least eight distinct days including the previous day are required. No automatic refresh occurs. Use fresh, previously unused days for a new evaluation, retain the original frozen training set, rerun the checks and update the report. The default date pins this example for reproducibility. `--train-only` needs only five days. A sparse pool may produce no valid layout within the budget. Correct the input or increase the budget before a new experiment. Do not substitute stale outputs after errors.

## Limitations and choices

Cloze clues make provenance straightforward, but some gaps test ordinary vocabulary. The near-exact reader is unusually good at sentence recall and weak at world knowledge. This explains much of the repeated pattern. A language model could write richer clues, at the cost of variability and potential prior knowledge leakage. Randomly deciding whether a reader succeeds would make the target easier to manufacture. A human trial with paraphrased clues and a fixed-mix comparison is the next useful experiment.

AI assisted with research, brief writing, implementation, evaluation and documentation.
