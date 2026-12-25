from collections.abc import Callable
from functools import partial

from labpilot.agent._safety_net import or_nothing
from labpilot.agent.claim import Claim
from labpilot.agent.errors import ClaimsError
from labpilot.agent.state import State


def make_claims_node(
    extract: Callable[[str], tuple[Claim, ...]],
) -> Callable[[State], dict[str, tuple[Claim, ...]]]:
    """A's claims, before the question is made clear (D165).

    The upload stored them, so this normally only reads them; when the upload
    missed them, `extract` makes them once and saves them. A question with no A
    has no claims.
    """

    def claims_node(state: State) -> dict[str, tuple[Claim, ...]]:
        if not state.get("a"):
            return {"claims": ()}
        found = or_nothing(partial(extract, state["a"]), ClaimsError, "claims")
        return {"claims": tuple(found)}

    return claims_node
