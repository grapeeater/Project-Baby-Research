"""Learning binary endpoint predictions from paid membership queries.

The learner sees words, returned bits, the public alphabet and the offered menu.
State names in its compiled machine are induced from observation-equivalent
prefixes. No board dynamics, seed, family, evaluator or target-state count enter.
"""
from collections import Counter
from functools import lru_cache
from itertools import product
from math import log2

import numpy as np

from accounting import resident_bytes


ALPHABET = (0,1,2)
HISTORY_METHODS = ("residual", "version", "suffix")


def words(length):
    return tuple(w for n in range(length+1) for w in product(ALPHABET,repeat=n))


def simulate(machine, word):
    transitions, output = machine
    state = 0
    for a in word:
        state = transitions[state][a]
    return output[state]


def _canonical(table):
    # Number states in order of their first breadth-first encounter. This leaves
    # one representative of each reachable rooted transition graph.
    seen = {0}
    for i,row in enumerate(table):
        if i not in seen:
            return False
        for j in row:
            if j not in seen:
                if j != len(seen):
                    return False
                seen.add(j)
    return True


def _minimal(table, labels):
    partition = labels
    while True:
        blocks = {}
        refined = tuple(blocks.setdefault((labels[i],*(partition[q] for q in nexts)),len(blocks))
                        for i,nexts in enumerate(table))
        if len(set(refined)) == len(table):
            return True
        if len(set(refined)) == len(set(partition)):
            return False
        partition = refined


@lru_cache(maxsize=1)
def bank():
    """Shared fixed comparator search grammar, explicitly included in resource costs."""
    trans, output, sizes = [], [], []
    for n in (1,2,3):
        for flat in product(range(n),repeat=3*n):
            table = tuple(flat[3*i:3*i+3] for i in range(n))
            if not _canonical(table):
                continue
            for label in product((0,1),repeat=n):
                if not _minimal(table,label):
                    continue
                trans.append(flat+(0,)*(9-len(flat)))
                output.append(label+(0,)*(3-len(label)))
                sizes.append(n)
    tables = np.array(trans,dtype=np.uint8).reshape(-1,3,3).copy()
    labels = np.array(output,dtype=np.uint8)
    size = np.array(sizes,dtype=np.uint8)
    del trans,output,sizes
    menu = words(4)
    lookup = {w:i for i,w in enumerate(menu)}
    n=len(tables)
    ends = np.zeros((len(menu),n),dtype=np.uint8)
    idx = np.arange(n)
    answer = np.empty_like(ends)
    for i,w in enumerate(menu):
        if w:
            ends[i] = tables[idx,ends[lookup[w[:-1]]],w[-1]]
        answer[i] = labels[idx,ends[i]]
    # Equal prior mass per state count, uniform over canonical machines within it.
    counts = np.bincount(size,minlength=4)
    priors = np.array([1./(3*int(counts[i])) if i else 0. for i in range(4)])
    for arr in (tables,labels,size,answer,priors):
        arr.flags.writeable=False
    return tables,labels,size,answer,lookup,priors


def bank_bytes():
    return resident_bytes(bank())


def bit_entropy(p):
    return -p*log2(p)-(1-p)*log2(1-p) if 0.<p<1. else 0.


class HistoryLearner:
    def __init__(self,method="residual"):
        if method not in HISTORY_METHODS:
            raise ValueError("Unknown inductive method "+str(method))
        self.method=method
        self.obs={}
        self.S=[()]
        self.E=[()]
        self.hypothesis=(((0,0,0),),(0,))
        self.pending=None
        self.counterexamples=[]
        self.search=None
        self.compiled=False
        self.memo={}
        self.last={}
        self.suffix_estimates=None
        self.alive=None
        if method=="version":
            self.alive=np.arange(len(bank()[0]),dtype=np.int32)

    def __setstate__(self,state):
        self.__dict__.update(state)
        if self.alive is not None:
            self.alive=self.alive.copy()

    def _boundary(self):
        return sorted({s+(a,) for s in self.S for a in ALPHABET} - set(self.S),key=lambda w:(len(w),w))

    def _row(self,s):
        return tuple(self.obs.get(s+e) for e in self.E)

    def _representatives(self):
        # A missing suffix result is an unknown, never a distinct observation.
        # Merge partially filled rows only when every shared bit is compatible.
        reps=[]
        rows=[]
        ordered=sorted(self.S,key=lambda s:(sum(v is None for v in self._row(s)),len(s),s))
        for s in ordered:
            row=self._row(s)
            compatible=[i for i,r in enumerate(rows)
                        if all(x is None or y is None or x==y for x,y in zip(r,row))]
            if compatible:
                i=compatible[0]
                rows[i]=tuple(x if x is not None else y for x,y in zip(rows[i],row))
                if not s:
                    reps[i]=s
            else:
                reps.append(s)
                rows.append(row)
        # Initial abstract state always names the empty access history.
        zero=reps.index(())
        reps[0],reps[zero]=reps[zero],reps[0]
        rows[0],rows[zero]=rows[zero],rows[0]
        return reps, rows

    def _make_machine(self):
        reps,rows=self._representatives()
        def index(s):
            vals=self._row(s)
            def mismatch(row):
                common=[(x,y) for x,y in zip(vals,row) if x is not None and y is not None]
                return (sum(x!=y for x,y in common),-len(common))
            return min(range(len(rows)),key=lambda j:mismatch(rows[j]))
        return (tuple(tuple(index(s+(a,)) for a in ALPHABET) for s in reps),
                tuple(self.obs.get(s,self.obs.get((),0)) for s in reps))

    def _split_counterexample(self, candidates):
        # Compare suffix outcomes attached to access histories along the failed
        # prediction. The two end labels differ. An adjacent disagreement
        # yields a suffix distinguishing a boundary from its old representative.
        if self.search is None:
            return None
        word,queries=self.search
        evidence=[(i,self.obs[q]) for i,q in enumerate(queries) if q in self.obs]
        for (lo,b0),(hi,b1) in zip(evidence,evidence[1:]):
            if b0==b1:
                continue
            if hi==lo+1:
                suffix=word[hi:]
                if suffix not in self.E:
                    self.E.append(suffix)
                else:
                    # A budget-truncated table can already include that suffix.
                    for j in range(1,len(word)+1):
                        if word[:j] not in self.S:
                            self.S.append(word[:j])
                self.search=None
                return None
            options=[i for i in range(lo+1,hi) if queries[i] in candidates]
            if options:
                return queries[min(options,key=lambda i:(abs(2*i-hi-lo),len(queries[i]),i))]
        # Finite menus sometimes exclude all separating queries. Retain the
        # actual counterexample as explicit prefix evidence in that case.
        for j in range(1,len(word)+1):
            if word[:j] not in self.S:
                self.S.append(word[:j])
        self.search=None
        return None

    def _refine(self, permitted):
        """Closure and consistency of a bounded, paid Angluin observation table."""
        while True:
            boundary=self._boundary()
            required={s+e for s in self.S+boundary for e in self.E}
            missing=(required-set(self.obs)) & permitted
            if missing:
                return min(missing,key=lambda w:(len(w),w))
            complete={s for s in self.S+boundary if None not in self._row(s)}
            rows=[self._row(s) for s in self.S]
            def distinguished(s):
                row=self._row(s)
                return all(any(x is not None and y is not None and x!=y for x,y in zip(row,other))
                           for other in rows)
            new=next((s for s in boundary if distinguished(s)),None)
            if new is not None:
                self.S.append(new)
                continue
            new_suffix=None
            for i,s in enumerate(self.S):
                if s not in complete:
                    continue
                for t in self.S[:i]:
                    if t not in complete or self._row(s)!=self._row(t):
                        continue
                    for a in ALPHABET:
                        for e in self.E:
                            x,y=self.obs.get(s+(a,)+e),self.obs.get(t+(a,)+e)
                            if x is not None and y is not None and x!=y:
                                new_suffix=(a,)+e
                                break
                        if new_suffix is not None:
                            break
                    if new_suffix is not None:
                        break
                if new_suffix is not None:
                    break
            if new_suffix is not None and new_suffix not in self.E:
                self.E.append(new_suffix)
                continue
            return None

    def _validation(self,candidates):
        # Characteristic tests exercise short continuations after learned
        # access prefixes. Spread verification over adjacent transition pairs
        # instead of repeatedly testing the same predicted state/action pair.
        machine=self.hypothesis
        def visits(w):
            t,_=machine
            state=0
            trip=[]
            previous=None
            for action in w:
                edge=(state,action)
                if previous is not None:
                    trip.append((*previous,*edge))
                state=t[state][action]
                previous=edge
            return tuple(trip)
        coverage=Counter(pair for w in self.obs for pair in set(visits(w)))
        def priority(w):
            pairs=set(visits(w))
            novelty=sum(1/(1+coverage[p]) for p in pairs)
            return (-novelty/((1+len(w))**1.35),len(w),w)
        return min(candidates,key=priority)

    def _exact_answer(self,word):
        tables,labels,size,answers,lookup,priors=bank()
        if word in lookup:
            return answers[lookup[word],self.alive]
        current=np.zeros(len(self.alive),dtype=np.uint8)
        for a in word:
            current=tables[self.alive,current,a]
        return labels[self.alive,current]

    def _exact_probability(self,w):
        size,priors=bank()[2],bank()[5]
        weights=priors[size[self.alive]]
        return float(weights @ self._exact_answer(w) / weights.sum())

    def choose_query(self,menu,remaining_cost):
        candidates={tuple(w) for w in menu if len(w)+1<=remaining_cost and tuple(w) not in self.obs}
        self.pending=None
        if not candidates:
            self.last={"mode":"stop"}
            return None
        ordered=sorted(candidates,key=lambda w:(len(w),w))
        if self.method=="version":
            if len(self.alive)==1:
                self.last={"mode":"identified"}
                return None
            # A weighted count for each possible paid experiment. Dot product
            # is over hypothetical machines with their posterior masses.
            tables,labels,size,answers,lookup,priors=bank()
            weights=priors[size[self.alive]]
            # Sum the two response masses separately to preserve zero entropy
            # at unanimous queries despite floating-point reduction error.
            best=None
            for w in ordered:
                bits=self._exact_answer(w)
                if not np.any(bits) or np.all(bits):
                    continue
                ones=weights[bits.astype(bool)].sum()
                p=ones/weights.sum()
                value=bit_entropy(p)/(1+len(w))
                if best is None or value>best[0]+1e-12:
                    best=(value,w)
            if best is None:
                self.last={"mode":"no_informative_affordable_query"}
                return None
            q=best[1]
            self.last={"mode":"entropy_per_cost","survivors":len(self.alive)}
        elif self.method=="suffix":
            # Sample separate short suffix contexts before extending them.
            # Seedless deterministic tie break matches the other methods.
            q=min(ordered,key=lambda w:(len(w),sum(k==w[-1:] for k in
                      (x[-1:] for x in self.obs)) if w else 0.,w))
            self.last={"mode":"suffix_coverage"}
        else:
            q=self._split_counterexample(candidates)
            if q is not None:
                self.last={"mode":"separate_failed_prediction"}
                return q
            q=self._refine(candidates)
            self.hypothesis=self._make_machine()
            self.compiled=True
            if q is None:
                q=self._validation(ordered)
                reps,_=self._representatives()
                state=0
                bridges=[q]
                for i,a in enumerate(q):
                    state=self.hypothesis[0][state][a]
                    bridges.append(reps[state]+q[i+1:])
                self.pending=(q,self.hypothesis[1][state],tuple(bridges))
                self.last={"mode":"validation","predicted":self.pending[1]}
            else:
                self.last={"mode":"observation_table"}
        return q

    def observe(self,word,bit):
        word=tuple(word)
        if word in self.obs or bit not in (0,1):
            raise ValueError("Expected a new word and a binary endpoint")
        self.obs[word]=int(bit)
        self.suffix_estimates=None
        self.memo.clear()
        self.compiled=False
        if self.method=="version":
            self.alive=self.alive[self._exact_answer(word)==bit].copy()
            if not len(self.alive):
                raise ValueError("No machine in the control grammar explains the public data")
        elif self.pending and self.pending[:2]==(word,1-bit):
            self.counterexamples.append(word)
            self.search=(word,self.pending[2])
        self.pending=None

    def predict(self,word):
        word=tuple(word)
        if word in self.obs:
            return self.obs[word]
        if word in self.memo:
            return self.memo[word]
        if self.method=="version":
            if len(self.alive)==1:
                tables,labels,*_=bank()
                h=self.alive[0]
                state=0
                for a in word:
                    state=tables[h,state,a]
                estimate=int(labels[h,state])
            else:
                estimate=int(self._exact_probability(word)>.5)
        elif self.method=="residual":
            if not self.compiled:
                self._refine(set())
                self.hypothesis=self._make_machine()
                self.compiled=True
            estimate=simulate(self.hypothesis,word)
        else:
            if self.suffix_estimates is None:
                counts=Counter()
                for w,bit in self.obs.items():
                    for n in range(1,len(w)+1):
                        counts[w[-n:]]+=2*bit-1
                self.suffix_estimates={suffix:int(v>0) for suffix,v in counts.items()}
            estimate=self.obs.get((),0)
            for n in range(min(len(word),max(map(len,self.obs),default=0)),0,-1):
                suffix=word[-n:]
                if suffix in self.suffix_estimates:
                    estimate=self.suffix_estimates[suffix]
                    break
        if len(self.memo)>=512:
            self.memo.clear()
        self.memo[word]=estimate
        return estimate

    def learned_state(self):
        # Normalize table closure at the training/inference boundary. Temporary
        # dynamic-programming caches never serve as additional training evidence.
        if self.method=="residual" and not self.compiled:
            self._refine(set())
            self.hypothesis=self._make_machine()
            self.compiled=True
        return dict(method=self.method,evidence=[[list(w),y] for w,y in self.obs.items()],
                    prefixes=list(map(list,self.S)),suffixes=list(map(list,self.E)),
                    counterexamples=list(map(list,self.counterexamples)),
                    pending_split=self.search,
                    machine=self.hypothesis if self.method=="residual" else None,
                    surviving_ids=self.alive.tolist() if self.alive is not None else None)

    def public_report(self):
        return dict(method=self.method,queries=len(self.obs),cost=sum(len(w)+1 for w in self.obs),
                    states=len(self.hypothesis[1]) if self.method=="residual" else None,
                    counterexamples=len(self.counterexamples),
                    surviving=len(self.alive) if self.alive is not None else None)


def plan(models,targets,limit):
    """Shortest predicted word meeting every board's requested bit; no world calls."""
    if not models or len(models)!=len(targets) or limit<0:
        raise ValueError("Plan needs boards, matched goals and a nonnegative budget")
    for n in range(limit+1):
        for word in product(ALPHABET,repeat=n):
            if all(model.predict(word)==bit for model,bit in zip(models,targets,strict=True)):
                return word
    return None
