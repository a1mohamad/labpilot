class ClaimsError(Exception):
    pass


class GateError(Exception):
    pass


class PlanError(Exception):
    pass


class DifferencesError(Exception):
    pass


class BugsError(Exception):
    pass


class ClearError(Exception):
    """No model could write the clear question."""


class DecideError(Exception):
    """Neither a decision model nor a normal model could decide."""


class TurnError(Exception):
    """A turn of the agent that cannot be used, or that no model answered."""


class ResultsError(Exception):
    """An answer about reported numbers that cannot be used."""
