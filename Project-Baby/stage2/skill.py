"""Load a frozen output binding from Stage I's public discovery experience."""
import gzip
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from brain import Model
from common import State

TRACE = Path(__file__).resolve().parents[1] / 'results/official/traces/1907-baby-source.jsonl.gz'


@lru_cache(maxsize=1)
def binding():
    if hashlib.sha256(TRACE.read_bytes()).hexdigest() != SOURCE_TRACE_SHA256:
        raise ValueError('Stage I source trace integrity check failed')
    model = Model()
    goals = set()
    with gzip.open(TRACE, 'rt', encoding='utf8') as records:
        for line in records:
            row = json.loads(line)
            if row['stage'] != 'discover' or not row['action'].startswith('out'):
                continue
            v = row['observation']
            public = State(v['node'],v['remaining'],v['mark'],v['used'])
            # Terminal row updates only consume goal, mark, action and observed pass/fail.
            model.observe(None,row['goal'],public,row['action'],None,row['success'])
            goals.add(row['goal'])
    for goal in sorted(goals):
        unknown, zero, one = model.output_masks(goal)
        if (unknown,zero,one)==(0,1,2):
            return {str(i): 'out'+str(mask.bit_length()-1) for i,mask in enumerate((zero,one))}
    raise ValueError('Stage I observations do not support the direct dispatch skill')


SOURCE_TRACE_SHA256 = '655319aed170200c5b2b6947b5175a224e219d2da3daf2b04608927ee33289a6'
