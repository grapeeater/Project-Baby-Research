import unittest

from stage5.analysis import promotion_routes


def bounds(accuracy, joint, saving):
    return {metric: {"interval": [low, 1.0]} for metric, low in (
        ("accuracy", accuracy), ("joint", joint), ("cost_saving", saving))}


class PromotionRoutes(unittest.TestCase):
    def test_different_routes_across_families_cannot_qualify(self):
        routes = promotion_routes([bounds(.04, .05, 0), bounds(0, 0, .2)])
        self.assertFalse(any(routes.values()))

    def test_cost_advantage_requires_both_noninferiority_bounds(self):
        at_limit = bounds(-.02, -.02, .10)
        self.assertTrue(promotion_routes([at_limit, at_limit])["interaction_saving"])
        below = bounds(-.02, -.021, .10)
        self.assertFalse(promotion_routes([at_limit, below])["interaction_saving"])
