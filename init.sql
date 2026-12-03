-- Applied automatically only when the PostgreSQL data volume is first initialized.
-- Existing installations should apply migrations/001_ai_analysis.sql separately.
CREATE TABLE IF NOT EXISTS articles (
    id           SERIAL PRIMARY KEY,
    source_id    TEXT,
    source_name  TEXT,
    author       TEXT,
    title        TEXT NOT NULL,
    description  TEXT,
    content      TEXT,
    url          TEXT UNIQUE NOT NULL,
    published_at TIMESTAMP NOT NULL,
    collected_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_articles_published ON articles (published_at);
CREATE INDEX IF NOT EXISTS idx_articles_source ON articles (source_name);

CREATE TABLE IF NOT EXISTS article_ai_analysis (
    article_id       INTEGER PRIMARY KEY REFERENCES articles(id) ON DELETE CASCADE,
    sentiment_label  TEXT CHECK (sentiment_label IN ('positive', 'neutral', 'negative')),
    sentiment_score  DOUBLE PRECISION CHECK (sentiment_score IS NULL OR sentiment_score BETWEEN 0 AND 1),
    topic_label      TEXT,
    topic_score      DOUBLE PRECISION CHECK (topic_score IS NULL OR topic_score BETWEEN 0 AND 1),
    keywords         JSONB NOT NULL DEFAULT '[]'::jsonb,
    sentiment_model  TEXT,
    topic_model      TEXT,
    analyzed_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_sentiment ON article_ai_analysis (sentiment_label);
CREATE INDEX IF NOT EXISTS idx_ai_topic ON article_ai_analysis (topic_label);
CREATE INDEX IF NOT EXISTS idx_ai_analyzed_at ON article_ai_analysis (analyzed_at);

CREATE OR REPLACE VIEW v_news_daily_volume AS
SELECT published_at::date AS published_date, COUNT(*) AS article_count
FROM articles GROUP BY published_at::date;

CREATE OR REPLACE VIEW v_news_source_counts AS
SELECT COALESCE(source_name, 'Unknown') AS source_name, COUNT(*) AS article_count
FROM articles GROUP BY COALESCE(source_name, 'Unknown');

CREATE OR REPLACE VIEW v_news_sentiment_by_day AS
SELECT a.published_at::date AS published_date,
       ai.sentiment_label,
       COUNT(*) AS article_count
FROM articles a
JOIN article_ai_analysis ai ON ai.article_id = a.id
GROUP BY a.published_at::date, ai.sentiment_label;

CREATE OR REPLACE VIEW v_news_topic_counts AS
SELECT COALESCE(ai.topic_label, 'Unclassified') AS topic_label, COUNT(*) AS article_count
FROM articles a
LEFT JOIN article_ai_analysis ai ON ai.article_id = a.id
GROUP BY COALESCE(ai.topic_label, 'Unclassified');

CREATE OR REPLACE VIEW v_news_articles_ai AS
SELECT a.id, a.source_name, a.author, a.title, a.description, a.url,
       a.published_at, a.collected_at,
       ai.sentiment_label, ai.sentiment_score, ai.topic_label, ai.topic_score,
       ai.keywords, ai.sentiment_model, ai.topic_model, ai.analyzed_at
FROM articles a
LEFT JOIN article_ai_analysis ai ON ai.article_id = a.id;
