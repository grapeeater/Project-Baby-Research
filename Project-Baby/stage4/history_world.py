"""Private predictive-state switchboards. Only endpoint bits are released.

Each query starts from the board's fixed initial state, consumes its word and
reads one light. A board is sampled independently of other boards and policies.
The separate private joint-goal sampler enumerates attainable endpoint goals.
"""
from collections import Counter, deque
from dataclasses import dataclass
from functools import lru_cache
from hashlib import blake2b
from itertools import combinations, product
from random import Random


ALPHABET = (0,1,2)
BOARDS = 3
JOINT_LIMIT = 8


def _rng(seed, *keys):
    data=repr(("predictive-switchboard-IV-v1",seed,*keys)).encode("ascii")
    return Random(int.from_bytes(blake2b(data,digest_size=16).digest(),"big"))


@lru_cache(maxsize=6)
def training_words(max_length=4):
    """Public, complete finite query menu shared with every control."""
    if type(max_length) is not int or not 0 <= max_length <= 6:
        raise ValueError("Training menu length must be 0..6")
    return tuple(w for n in range(max_length+1) for w in product(ALPHABET,repeat=n))


@dataclass(frozen=True,slots=True)
class Board:
    start: int
    transitions: tuple[tuple[int,...],...]
    lights: tuple[int,...]

    def read(self, word):
        state=self.start
        for action in word:
            if type(action) is not int or action not in ALPHABET:
                raise ValueError("Unknown primitive switch")
            state=self.transitions[state][action]
        return self.lights[state]


def _minimal(board):
    reachable={board.start}
    pending=[board.start]
    while pending:
        for state in board.transitions[pending.pop()]:
            if state not in reachable:
                reachable.add(state)
                pending.append(state)
    if len(reachable)!=len(board.transitions):
        return False
    # Standard partition refinement: two states separate when some primitive
    # carries them to previously distinguishable endpoint distributions.
    groups=board.lights
    while True:
        signatures=[(board.lights[i],tuple(groups[s] for s in board.transitions[i])) for i in range(len(groups))]
        ids={sig:i for i,sig in enumerate(dict.fromkeys(signatures))}
        updated=tuple(ids[sig] for sig in signatures)
        if len(set(groups))==len(set(updated)):
            return len(ids)==len(groups)
        groups=updated


def _board(seed, family, index):
    rng=_rng(seed,"laws",family,index)
    if family=="binary":
        # Uniform independent button maps conditioned on including a flip and
        # at least one constant. The unused fourth map may be identity.
        for attempt in range(1,1001):
            maps=[rng.choice(((0,0),(1,1),(0,1),(1,0))) for _ in ALPHABET]
            if (1,0) in maps and ((0,0) in maps or (1,1) in maps):
                light=rng.randrange(2)
                board=Board(rng.randrange(2),tuple(zip(*maps)),(light,1-light))
                return board,attempt
    elif family=="ternary":
        for attempt in range(1,1001):
            trans=tuple(tuple(rng.randrange(3) for _ in ALPHABET) for _ in range(3))
            # Uniform over all 6 nonconstant two-color readouts.
            lights=rng.choice(((0,0,1),(0,1,0),(1,0,0),(1,1,0),(1,0,1),(0,1,1)))
            board=Board(rng.randrange(3),trans,lights)
            if _minimal(board):
                return board,attempt
    else:
        raise ValueError("Unknown private switchboard family")
    raise RuntimeError("Bounded independent board sampling exhausted")


def oracle_word(boards, targets, limit=JOINT_LIMIT):
    """An exact shortest witness over the private product of finite states."""
    if len(boards)!=len(targets) or not boards:
        raise ValueError("One terminal light requested per board")
    start=tuple(b.start for b in boards)
    queue=deque([(start,())])
    seen={start}
    while queue:
        states,word=queue.popleft()
        if tuple(b.lights[s] for b,s in zip(boards,states))==tuple(targets):
            return word
        if len(word)<limit:
            for action in ALPHABET:
                nxt=tuple(b.transitions[s][action] for b,s in zip(boards,states))
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt,word+(action,)))
    return None


def _endpoint_counts(boards,limit):
    # Exactly count the outcome of each possible response word up to the
    # common maximum length. This random-response reference sees no laws.
    counts=Counter({tuple(b.start for b in boards):1})
    outcomes=Counter()
    for n in range(limit+1):
        following=Counter()
        for state,mass in counts.items():
            out=tuple(b.lights[s] for b,s in zip(boards,state))
            outcomes[out]+=mass
            if n<limit:
                for a in ALPHABET:
                    nxt=tuple(b.transitions[s][a] for b,s in zip(boards,state))
                    following[nxt]+=mass
        counts=following
    return outcomes


class HistoryWorld:
    """Seeded experiment, including evaluator-only eligibility and base rates."""
    def __init__(self, seed, family):
        self.seed=seed
        generated=tuple(_board(seed,family,i) for i in range(BOARDS))
        self.boards=tuple(pair[0] for pair in generated)
        self.law_sampling_attempts=tuple(pair[1] for pair in generated)
        self._catalog={}
        self._pool={}
        self._eligibility={}
        self._prepare_goals()

    def prediction_words(self, i):
        """Each board gets one query-free held-out word of length 5 through 12."""
        if type(i) is not int or not 0<=i<1944:
            raise ValueError("Held-out index must be 0..1943 (unique words per board)")
        words=[]
        for j in range(BOARDS):
            order=_rng(self.seed,"test-length",j).sample(range(5,13),8)
            length=order[i%8]
            count=3**length
            rng=_rng(self.seed,"test-word-permutation",j,length)
            factor=3*rng.randrange(count//3)+rng.choice((1,2))
            rank=(factor*(i//8)+rng.randrange(count))%count
            word=[]
            for _ in range(length):
                rank,button=divmod(rank,3)
                word.append(button)
            words.append(tuple(word))
        return tuple(words)

    def _prepare_goals(self):
        for size in (2,3):
            catalog=[]
            for indices in combinations(range(BOARDS),size):
                boards=tuple(self.boards[i] for i in indices)
                frequency=_endpoint_counts(boards,JOINT_LIMIT)
                for target in product((0,1),repeat=size):
                    witness=oracle_word(boards,target)
                    if witness is None:
                        continue
                    drops=[]
                    for k in range(size):
                        shorter=oracle_word(boards[:k]+boards[k+1:],target[:k]+target[k+1:])
                        drops.append(len(shorter))
                    info=dict(min_length=len(witness), drop_lengths=tuple(drops),
                              strict_joint=all(x<len(witness) for x in drops),
                              random_success=frequency[target]/frequency.total())
                    entry=(indices,target,JOINT_LIMIT)
                    self._catalog[entry]=info
                    if witness:
                        catalog.append(entry)
            strict=[entry for entry in catalog if self._catalog[entry]["strict_joint"]]
            pool=strict if strict else catalog
            if not pool:
                raise RuntimeError("All individual boards were constant from initial state")
            self._pool[size]=tuple(pool)
            reachable=sum(len(key[0])==size for key in self._catalog)
            self._eligibility[size]=dict(possible=(3 if size==2 else 1)*(2**size),
                    reachable=reachable,nonempty_required=len(catalog),strict_joint_count=len(strict),
                    used_fallback=not bool(strict))

    def challenge(self,i):
        """Even episodes target two boards, odd episodes three. Common length cap.

        Cycle through eligible tuples before repeating. If no target in this
        world's size stratum requires every board, retain the world, use its
        nonempty reachable targets and mark that stratum as a fallback.
        """
        if type(i) is not int or i<0:
            raise ValueError("Negative challenge index")
        size=2+i%2
        pool=self._pool[size]
        cycle,pos=divmod(i//2,len(pool))
        return _rng(self.seed,"challenge-order",size,cycle).sample(pool,len(pool))[pos]

    def challenge_info(self,i):
        challenge=self.challenge(i)
        return dict(**self._catalog[challenge],**self._eligibility[len(challenge[0])])
