"""Make the stored summary of every upload that has none (D110, D144, D161).

A question only READS the summary that the upload stored. A file uploaded before
SUMMARY_VERSION 2, or whose summary failed at upload, has none, so its gate is
skipped and the planner reads no summary. This makes the missing ones once, the
same way the upload does (map-reduce, the "summary" route). It calls models:
check the network first (CLAUDE.md).

    python -m scripts.setup.backfill_summaries            # every stored upload
    python -m scripts.setup.backfill_summaries A-1 B-2    # only these
"""

from __future__ import annotations

import sys

from dotenv import load_dotenv

from labpilot.api.saved import SavedResults, summary_key
from labpilot.api.summaries import store_summary
from labpilot.llm import LLMClient
from labpilot.store import connect


def main(wanted: list[str]) -> None:
    load_dotenv()
    client = LLMClient()
    with connect(autocommit=True) as conn:
        if not wanted:
            with conn.cursor() as cur:
                cur.execute("select id from artifacts order by id")
                wanted = [row[0] for row in cur.fetchall()]
        saved = SavedResults(conn)
        for artifact_id in wanted:
            if saved.read(summary_key(artifact_id)) is not None:
                print(f"{artifact_id}: already stored")
                continue
            made = store_summary(conn, client, artifact_id)
            print(f"{artifact_id}: {'made' if made else 'FAILED (see the log)'}")


if __name__ == "__main__":
    main(sys.argv[1:])
