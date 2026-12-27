from __future__ import annotations

import os
import secrets
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from urllib.parse import quote, urlsplit, urlunsplit

import psycopg
import pytest
from dotenv import load_dotenv

from labpilot.store import connect, create_schema, database_url


def pytest_addoption(parser):
    parser.addoption(
        "--run-smoke",
        action="store_true",
        default=False,
        help="run tests that call real providers and spend API quota",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-smoke"):
        return

    skip_smoke = pytest.mark.skip(reason="need --run-smoke (spends real API quota)")
    for item in items:
        if "smoke" in item.keywords:
            item.add_marker(skip_smoke)


@pytest.fixture(autouse=True)
def no_real_pool(request, monkeypatch):
    """The app builds a connection pool from DATABASE_URL when it boots.

    A test that runs the app with that variable set would otherwise search the
    REAL database, where its own fixture rows do not exist (they live in a
    throwaway schema). With no pool, the search shares the connection the test
    holds. A test that wants a pool builds one itself, on the test schema.
    """
    if "smoke" in request.keywords:
        return

    from labpilot.store import NotConfigured

    def not_configured():
        raise NotConfigured("tests never open the real pool")

    monkeypatch.setattr("labpilot.api.main.make_pool", not_configured)


@pytest.fixture(autouse=True)
def no_gap_between_calls(request, monkeypatch):
    """A fake call opens no connection, so it does not wait for the one before it."""
    if "smoke" not in request.keywords:
        monkeypatch.setattr("labpilot.llm._doorway.GAP_SECONDS", 0.0)


@pytest.fixture(autouse=True)
def empty_rooms():
    """Start every test with empty rooms, and no account resting or open.

    A room, the rest of an account and the calls open on it are kept for the whole
    process (the minute and the account are shared by every call), so without this
    a test that sends a call through a real Gemma, Token Harbor or LiteRouter tier
    would leave tokens booked or a call "open" for the next test.
    """
    from labpilot.llm import _health, _key_turns, _pacing, _rooms

    _rooms._forget()
    _key_turns._forget()
    _pacing.forget()
    _health.forget()


@pytest.fixture(autouse=True)
def no_live_rerankers(request, monkeypatch):
    """Keep the rerank chain EMPTY for every test that is not a smoke test.

    MEASURED 2026-09-14, and it was live: any test that reached the search
    branch of the ask path went straight through to real providers. Nothing
    stubs the reranker, because rank_pile takes its chain as a DEFAULT ARGUMENT
    captured at import time, so monkeypatching the module attribute does not
    reach it. One integration test was quietly spending four Gemini rerank
    calls and then Cohere on every full run - and Cohere's free tier is 1,000
    calls a MONTH, shared with chat and embed, for the rerank primary.

    An empty chain is not a mock: rerank() walks it, finds nothing, and ends
    in skip(), which is the real degraded path this project already ships.
    So the default behaviour under test is "no reranker was available", and a
    test that wants reranking has to say so and supply its own.
    """
    if "smoke" in request.keywords:
        return

    monkeypatch.setattr("labpilot.api.reranking.CHAIN", ())


@pytest.fixture(autouse=True)
def no_live_decision_models(request, monkeypatch):
    """Keep every test that is not a smoke test away from the decision models.

    The ask path asks them at the start of every question, and their client keeps one
    session for the process, so a patch of `requests.post` does not reach it: on
    2026-12-25 thirteen tests went to the real network with their fake keys. A blocked
    call is a refused connection, which is the real way "no model answered" looks.
    """
    if "smoke" in request.keywords:
        return

    import requests

    from labpilot.llm.decisions import client

    def refused(*args, **kwargs):
        raise requests.ConnectionError("a default test may not ask a decision model")

    monkeypatch.setattr(client._SESSION, "post", refused)


# ---------------------------------------------------------------------------
# A LIVE POSTGRES, IN A SCHEMA THIS RUN OWNS.
#
# MOVED UP FROM tests/integration/conftest.py on 2026-09-19, unchanged. It sat
# in integration/ while only that folder needed a database; `smoke/` now needs
# one too, because the shipped ask path reads its corpus from Postgres and a
# smoke test that cannot store an artifact cannot exercise what we ship.
#
# Nothing here runs unless a test ASKS for one of these fixtures, so unit/ and
# api/ are untouched - including the `load_dotenv` below, which stays inside
# the fixture because five tests/unit/embed/ files manipulate env vars and a
# module-level load would change what they see.
# ---------------------------------------------------------------------------

# One schema PER RUN, never a shared name. Measured 2026-09-05: two test runs
# against the same database - a terminal and the VS Code Testing panel, or two
# terminals - each ran `drop schema ... cascade` on the SAME schema, so one run
# deleted the other's tables mid-test. Reproduced on demand by starting two
# pytest processes at once: both failed, with `relation "chunks" does not
# exist`, writes that read back empty, and duplicate primary keys.
#
# The name carries the pid so a leftover schema can be traced to the run that
# made it. Nothing here ever drops a schema it did not create - that is what
# made the shared name unsafe.
TEST_SCHEMA = f"labpilot_test_{os.getpid()}_{secrets.token_hex(3)}"


def with_search_path(url: str, schema: str) -> str:
    # The search path MUST arrive as a libpq STARTUP option, never as a runtime
    # `set search_path`. Measured 2026-09-04 against the real project: Supabase
    # puts a pooler (Supavisor) in front of Postgres, and 12 separate client
    # connections across 6 suite runs all landed on ONE backend, pid 833757.
    # Recycling that backend issues RESET ALL / DISCARD ALL, which throws away
    # a runtime SET but restores a startup option:
    #
    #   runtime SET     -> after RESET ALL: '"$user", public, extensions'  LOST
    #   startup option  -> after RESET ALL: 'labpilot_test,public'         KEPT
    #
    # With the runtime SET the loss was SILENT, because bare `artifacts` then
    # resolved to the real public schema. That was the flake.
    #
    # `public` stays on the path on purpose: the vector TYPE lives in public on
    # this project, so dropping it makes `v vector` fail to resolve.
    parts = urlsplit(url)
    option = quote(f"-c search_path={schema},public", safe="")
    query = f"{parts.query}&options={option}" if parts.query else f"options={option}"
    return urlunsplit(parts._replace(query=query))


@pytest.fixture(scope="session")
def schema_url() -> Iterator[str]:
    load_dotenv(".env")
    if not os.environ.get("DATABASE_URL", "").strip():
        pytest.skip("needs DATABASE_URL - a live Postgres with pgvector")

    url = with_search_path(database_url(), TEST_SCHEMA)
    with connect(url) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(f"drop schema if exists {TEST_SCHEMA} cascade")
            cur.execute(f"create schema {TEST_SCHEMA}")
            cur.execute("select current_schema()")
            landed = cur.fetchone()[0]

        # Refuse to run rather than create the tables somewhere else. Without
        # this the tests write to the REAL schema and still report green.
        if landed != TEST_SCHEMA:
            raise RuntimeError(
                f"test isolation failed: statements would land in {landed!r}, "
                f"not {TEST_SCHEMA!r}. Refusing to touch the real schema."
            )
        create_schema(conn)

    yield url

    with connect(database_url()) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(f"drop schema if exists {TEST_SCHEMA} cascade")


@pytest.fixture(scope="session")
def schema_name() -> str:
    return TEST_SCHEMA


def _responds(conn: psycopg.Connection) -> bool:
    if conn.closed:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("select 1")
    except psycopg.Error:
        return False
    return True


@pytest.fixture(scope="session")
def live_connection(schema_url: str) -> Iterator[Callable[[], psycopg.Connection]]:
    # "Pre-ping": check the connection before handing it out, and reopen it if
    # the pooler has dropped it. Measured 2026-09-04: a pooled connection held
    # across a module really does die mid-run ("server closed the connection
    # unexpectedly"), and every later test then inherited a [BAD] connection.
    # Reopening per TEST instead would be correct too, but costs ~2s each on
    # this link, so the ping (~0.3s) buys the same safety far cheaper.
    with ExitStack() as stack:
        held: list[psycopg.Connection] = []

        def opened() -> psycopg.Connection:
            conn = stack.enter_context(connect(schema_url))
            conn.autocommit = True
            held.append(conn)
            return conn

        def current() -> psycopg.Connection:
            if held and _responds(held[-1]):
                return held[-1]
            conn = opened()
            # The pooler can hand back a connection that is already dead, so
            # a fresh one still has to prove it answers before it is used.
            return conn if _responds(conn) else opened()

        yield current


@pytest.fixture
def db(live_connection: Callable[[], psycopg.Connection]) -> psycopg.Connection:
    # A pooled connection can die between the ping and the next statement, so
    # the first real statement of every test is also its retry point. One retry
    # only: a second failure is a genuine problem and must be reported.
    for attempt in (1, 2):
        conn = live_connection()
        try:
            return _emptied(conn)
        except psycopg.Error:
            if attempt == 2:
                raise
            conn.close()
    raise AssertionError("unreachable")


def _emptied(conn: psycopg.Connection) -> psycopg.Connection:
    with conn.cursor() as cur:
        # Start every test from an empty corpus, so no test can depend on rows
        # another one left behind; chunks go by cascade. DELETE, not TRUNCATE:
        # truncate needs ACCESS EXCLUSIVE, which conflicts with even a SELECT,
        # and a pooled backend still holding a lock made it block until the
        # 2min statement_timeout - the integration folder went 28s -> 238s.
        cur.execute("delete from artifacts")
    return conn


@pytest.fixture(scope="module")
def chat_tables(live_connection: Callable[[], psycopg.Connection]) -> None:
    """The saver's own tables, made once per module in the test schema.

    setup() takes about 12 seconds over the VPN (it builds three indexes), so
    only a module that really needs a saved chat asks for this.
    """
    from labpilot.api.checkpoints import open_saver

    open_saver(live_connection()).setup()
