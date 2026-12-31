"""Fixed retrieval agent. No file access, answer key, source URLs or training state."""
import re

LIMIT = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}


def tokens(text):
    return re.findall(r"[A-Z0-9]+|___", text.upper())


class Reader:
    def __init__(self, articles, slots):
        self.lines = [tokens(line) for line in articles]
        self.pending = list(slots)
        self.ink = {}

    def predict(self, slot):
        cue = tokens(slot["clue"])
        pivot = cue.index("___")
        cells = slot["cells"]
        pattern = [self.ink.get(pt) for pt in cells]
        best = (0, "")
        for line in self.lines:
            common = set(line) & set(cue)
            if not common and not any(pattern):
                continue
            for i, word in enumerate(line):
                if len(word) != len(cells) or not word.isalpha() or word in cue:
                    continue
                if any(ch and ch != w for ch, w in zip(pattern, word)):
                    continue
                # Reward matching neighbours, allowing context on either side of a gap.
                near = sum(3 - abs(j) for j in (-2, -1, 1, 2)
                           if 0 <= i+j < len(line) and 0 <= pivot+j < len(cue)
                           and line[i+j] == cue[pivot+j])
                score = near * 2 + len(common) + 2 * sum(bool(x) for x in pattern)
                best = max(best, (score, word))
        return best if best[0] >= 3 else (0, "")

    def next_move(self):
        ranked = [(self.predict(slot), -i) for i, slot in enumerate(self.pending)]
        (_, guess), index = max(ranked)
        return self.pending.pop(-index), guess

    def accepted(self, slot, guess):
        self.ink.update(zip(slot["cells"], guess))
