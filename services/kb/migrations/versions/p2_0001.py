"""Add isolated KB schema and indexes; no destructive M2 operations."""

from alembic import op

revision = "p2_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE SCHEMA IF NOT EXISTS kb")
    op.execute("""CREATE TABLE kb.cards (
      id TEXT PRIMARY KEY, source TEXT NOT NULL, source_id TEXT NOT NULL,
      canonical_url TEXT NOT NULL UNIQUE, content_hash TEXT NOT NULL UNIQUE,
      data JSONB NOT NULL, provenance JSONB NOT NULL, published_at DATE,
      fetched_at TIMESTAMPTZ NOT NULL, niche_tags TEXT[] NOT NULL,
      UNIQUE(source,source_id));
      CREATE TABLE kb.card_sources (
        source TEXT NOT NULL, source_id TEXT NOT NULL, card_id TEXT NOT NULL REFERENCES kb.cards(id),
        provenance JSONB NOT NULL, PRIMARY KEY(source,source_id));
      CREATE TABLE kb.chunks (
        evidence_id TEXT PRIMARY KEY, card_id TEXT NOT NULL REFERENCES kb.cards(id) ON DELETE CASCADE,
        quote TEXT NOT NULL, embedding vector(384) NOT NULL, embedding_version TEXT NOT NULL,
        document TSVECTOR GENERATED ALWAYS AS (to_tsvector('english',quote)) STORED);
      CREATE INDEX kb_chunks_lexical ON kb.chunks USING gin(document);
      CREATE INDEX kb_chunks_vector ON kb.chunks USING hnsw(embedding vector_cosine_ops);
      CREATE INDEX kb_cards_source_date ON kb.cards(source,published_at);
      CREATE INDEX kb_cards_niches ON kb.cards USING gin(niche_tags);
      CREATE TABLE kb.ingestion_runs (run_id TEXT PRIMARY KEY,payload_hash TEXT NOT NULL,data JSONB NOT NULL);
      CREATE TABLE kb.state (id INTEGER PRIMARY KEY CHECK(id=1),version BIGINT NOT NULL);
      INSERT INTO kb.state VALUES(1,0);
      CREATE TABLE kb.niche_snapshots (corpus_version TEXT PRIMARY KEY,data JSONB NOT NULL,created_at TIMESTAMPTZ NOT NULL DEFAULT now());
    """)


def downgrade() -> None:
    # Explicit rollback is scoped to KB only; operational deployments never invoke it automatically.
    op.execute("DROP SCHEMA kb CASCADE")
