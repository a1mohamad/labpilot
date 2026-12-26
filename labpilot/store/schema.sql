-- Shape A: one table, one UNDIMENSIONED vector column.
--
-- Measured on the real project 2026-09-03 (PostgreSQL 17.6, pgvector 0.8.2):
--   `v vector` with no width really stores different widths side by side, and
--   `<=>` works on it. It CANNOT be indexed -- "column does not have
--   dimensions". That is accepted on purpose. Slice 8 has not chosen the
--   embedder, and steps 1-2 of slice 4 use EXACT search, which needs no index.
--   Choosing an index shape means choosing a model, so it waits for step 3.

create extension if not exists vector;

-- embedding_model and dim live on the ARTIFACT, never on the chunk. One
-- artifact has one model, so its rows CANNOT disagree and there is nothing
-- left to detect. Put a rule where it cannot be broken, not where it can be
-- checked.
create table if not exists artifacts (
    id              text        primary key,
    name            text        not null,
    side            char(1)     not null check (side in ('A', 'B')),
    embedding_model text        not null,
    dim             int         not null check (dim > 0),
    created_at      timestamptz not null default now()
);

-- No `side` column: one artifact has one side, so artifact_id already decides
-- it, and the side filter IS the artifact filter -- one predicate, not two.
-- No `chunk_count` column: count(*) gives it, and a second copy of the truth
-- drifts.
-- No separate index on artifact_id: it is the primary key's LEADING column,
-- so `where artifact_id = $1` already uses that B-tree. A second index would
-- be a second copy of the same thing.
create table if not exists chunks (
    artifact_id text   not null references artifacts (id) on delete cascade,
    chunk_index int    not null,
    text        text   not null,
    header      text   not null default '',
    source      text   not null,
    start_line  int    not null,
    end_line    int    not null,
    v           vector not null,
    primary key (artifact_id, chunk_index)
);
-- The keyword half, slice 5. GENERATED, so it cannot drift from the text it
-- indexes, and it reads `header || ' ' || text` -- NOT text alone. The
-- benchmark scored `embed_text`, which is header plus text, so a tsvector over
-- text alone would lose every file and function name and the measured numbers
-- would not transfer. Verified 2026-09-07: 'clip' and 'train.py' from a header
-- really do land in the tsvector.
--
-- `to_tsvector` MUST take two arguments. The one-argument form reads
-- default_text_search_config, so it is only STABLE, and a generated column
-- demands IMMUTABLE -- measured, Postgres refuses it with "generation
-- expression is not immutable".
--
-- A separate `alter table`, because `create table if not exists` does NOT add
-- a column to a table that already exists. Both statements are idempotent, so
-- test_applying_the_schema_again_keeps_the_data still passes.
alter table chunks add column if not exists tsv tsvector
    generated always as (to_tsvector('english', header || ' ' || text)) stored;

create index if not exists chunks_tsv on chunks using gin (tsv);


-- Supabase opens every table in `public` to its web API, and the roles anon and
-- authenticated get full rights on new tables. With row level security ON and no
-- policy, that API sees nothing. Our app connects as `postgres`, which skips it.
alter table artifacts enable row level security;
alter table chunks enable row level security;

-- D104: what a step made for one or two stored files (the claims of A, the
-- differences of A and B, the bugs of B), saved once and read again by the next
-- message or the next chat with the same files. `key` names the step, the files
-- and the instruction versions, so a new instruction is never answered from an
-- old result. The bytes are written and read by `api/`; the store cannot read
-- them. The rows go with their artifacts.
create table if not exists saved_results (
    key        text        primary key,
    kind       text        not null,
    payload    bytea       not null,
    artifact_a text        not null references artifacts (id) on delete cascade,
    artifact_b text        references artifacts (id) on delete cascade,
    created_at timestamptz not null default now()
);
alter table saved_results enable row level security;

-- The whole text of every file of an artifact, exactly as it was read (2026-12-25).
-- The chunks are made for the SEARCH: a piece that stands in two files is stored once,
-- so the files cannot be rebuilt from them (23% of the lines of one repository were
-- missing, and "B never does it" was wrong for a file whose piece was the copy). Every
-- step that reads code reads this table; the search reads the chunks.
create table if not exists files (
    artifact_id text not null references artifacts (id) on delete cascade,
    source      text not null,
    text        text not null,
    primary key (artifact_id, source)
);
alter table files enable row level security;

-- What was used of a free allowance that lasts a day or a month (2026-12-26). It stands
-- in the database, because a restart of the app would forget a month.
create table if not exists free_use (
    pool   text             not null,
    period text             not null,
    used   double precision not null,
    primary key (pool, period)
);
alter table free_use enable row level security;
