from itertools import product
from pathlib import Path
import tempfile
import unittest

from . import verify
from .public import Task
from .world import Episode, World, oracle_plan


class ReferenceTests(unittest.TestCase):
    def test_exhaustive_reference_press_and_shortest_solution(self):
        task=Task(((0,1),(1,0)),((0,1),),(1,))
        buttons=((2,3,0),(2,0,1))
        for state in product(range(4),repeat=2):
            initial=Episode(task,state,buttons)
            path=oracle_plan(initial)
            self.assertEqual(len(path),verify.optimum(task,state))
            for station,button in product(range(2),range(4)):
                ep=Episode(task,state,buttons)
                self.assertEqual(ep.step((station,button)),verify.reference_step(task,state,(station,button),buttons))

    def test_only_legal_fields_can_enter_detached_policy(self):
        public=dict(attrs=[[0,1],[0,2]],links=[[1,0]],goals=[0])
        local=verify.detach(public)
        self.assertEqual(local,Task(((0,1),(0,2)),((1,0),),(0,)))
        with self.assertRaises(ValueError):
            verify.detach(public|dict(buttons=[[1,2,3]]))

    def test_reported_skill_must_trace_to_past_real_advances(self):
        reason=dict(mode="procedure",origin=[1,3,4],script=[0,2,1])
        events={1:("source",2,1,0,1,0),3:("source",2,1,1,2,2),4:("source",2,1,2,3,1)}
        claimed=verify.check_skill(reason,(0,2),(1,0),events)
        self.assertEqual(claimed,((0,2,1),("source",2,1)))
        for bad_events in (events|{1:("source",2,1,0,0,0)}, events|{3:("source",3,1,1,2,2)}):
            with self.assertRaises(ValueError):
                verify.check_skill(reason,(0,2),(1,0),bad_events)
        with self.assertRaises(ValueError):
            verify.check_skill(reason,(0,0),(1,0),events)

    def test_composition_requires_distinct_procedures_on_necessary_stations(self):
        first=((0,2,1),("source",2,1))
        second=((1,2,1),("source",5,0))
        def levels(record):
            return dict.fromkeys(range(3),record)
        combined={0:levels(first),1:levels(second)}
        self.assertEqual(verify.composition_counts(combined,{0,1})["two_distinct_independently_acquired"],1)
        self.assertEqual(verify.composition_counts(combined,{0})["two_distinct_independently_acquired"],0)
        incomplete={0:levels(first),1:{1:second,2:second}}
        self.assertEqual(verify.composition_counts(incomplete,{0,1})["two_distinct_independently_acquired"],0)
        duplicate={0:levels(first),1:levels(first)}
        self.assertEqual(verify.composition_counts(duplicate,{0,1})["two_distinct_independently_acquired"],0)

    def test_physical_goals_are_invariant_to_renamed_station_addresses(self):
        ep=World(149).episode("composition",3)
        n=len(ep.state)
        task=Task(tuple(reversed(ep.task.attrs)),
                  tuple((n-1-parent,n-1-child) for parent,child in ep.task.links),
                  tuple(n-1-g for g in ep.task.goals))
        rev=tuple(reversed(ep.state))
        original=ep.state
        for station,button in oracle_plan(ep):
            original=verify.reference_step(ep.task,original,(station,button),ep.buttons)
            rev=verify.reference_step(task,rev,(n-1-station,button),tuple(reversed(ep.buttons)))
            self.assertEqual(rev,tuple(reversed(original)))
        self.assertTrue(verify.reference_goal(task,rev))


if __name__=="__main__":
    unittest.main()
