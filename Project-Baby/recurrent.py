"""An independently trained GRU supplies an ordinary planner's advisory model."""
from collections import Counter

import torch
from torch import nn

TOKENS = ['read', 'out0', 'out1', '?', '0', '1']
MARKS = ('?', '0', '1')


class RecurrentModel:
    exact = False

    def __init__(self):
        torch.set_num_threads(1)
        torch.manual_seed(703)
        self.ids = {token: i for i, token in enumerate(TOKENS)}
        self.network = nn.ModuleDict(dict(embed=nn.Embedding(64, 12), cell=nn.GRU(12, 24, batch_first=True), head=nn.Linear(24, 1)))
        self.samples = {}
        self.readers = {}
        self.masks = {}
        self.versions = Counter()

    def _ids(self, record):
        for field in record:
            if field not in self.ids:
                if len(self.ids) >= 64:
                    raise ValueError('typed alphabet budget exceeded')
                self.ids[field] = len(self.ids)
        return [self.ids[field] for field in record]

    def observe(self, board, goal, state, action, emitted, success):
        if action == 'read':
            key = ('station.' + board.nodes[state.node].badge, state.mark, action)
            outcome = int(emitted != '-')
        elif action.startswith('out') and success is not None:
            key = ('caller.' + goal, state.mark, action)
            outcome = int(success)
        else:
            return []
        self._ids(key)
        self.samples.setdefault(key, [0, 0])[outcome] += 1
        return []

    def _logits(self, features):
        inputs = self.network['embed'](features)
        _, h = self.network['cell'](inputs)
        return self.network['head'](h[-1]).flatten()

    def fit(self, steps):
        if not self.samples:
            return []
        keys = sorted(self.samples)
        data = torch.tensor([self._ids(k) for k in keys])
        counts = torch.tensor([self.samples[k] for k in keys], dtype=torch.float)
        weights = counts.sum(1)
        targets = counts[:, 1] / weights
        optimizer = torch.optim.Adam(self.network.parameters(), lr=0.025, foreach=False)
        for _ in range(steps):
            optimizer.zero_grad(set_to_none=True)
            loss = nn.functional.binary_cross_entropy_with_logits(self._logits(data), targets, reduction='none')
            (weights * loss).sum().div(weights.sum()).backward()
            optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        badges = sorted({k[0][8:] for k in keys if k[0].startswith('station.')})
        goals = sorted({k[0][7:] for k in keys if k[0].startswith('caller.')})
        # Evaluate only previously exposed token types. No hidden labels are available.
        queries = [('station.'+b, '?', 'read') for b in badges]
        queries += [('caller.'+g, mark, act) for g in goals for mark in MARKS for act in ('out0','out1')]
        with torch.no_grad():
            scores = self._logits(torch.tensor([self._ids(q) for q in queries])).sigmoid().tolist()
        p = dict(zip(queries, scores))
        changes = []
        for b in badges:
            score = p[('station.'+b, '?', 'read')]
            typ = 'live' if score >= 0.95 else 'silent' if score <= 0.05 else 'unknown'
            if typ != self.sensor(b):
                self.versions[b] += 1
                changes.append(f'{b}: {self.sensor(b)} → {typ} (GRU estimate)')
            self.readers[b] = typ
        for g in goals:
            masks = [sum(1 << i for i in range(2) if p[('caller.'+g, mark, f'out{i}')] >= 0.95) for mark in MARKS]
            masks[0] &= masks[1] & masks[2]
            self.masks[g] = tuple(masks)
        return changes

    def sensor(self, badge):
        return self.readers.get(badge, 'unknown')

    def sensor_version(self, badge):
        return self.versions[badge]

    def output_masks(self, goal):
        return self.masks.get(goal, (0, 0, 0))
