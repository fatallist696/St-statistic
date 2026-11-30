-- Steam Analytics database schema

CREATE TABLE IF NOT EXISTS games (
    app_id BIGINT PRIMARY KEY,
    name TEXT NOT NULL,
    app_type VARCHAR(50),
    release_date DATE,
    is_free BOOLEAN,
    required_age INTEGER,
    metacritic_score INTEGER,
    developer TEXT,
    publisher TEXT,
    owners_estimate TEXT,
    source VARCHAR(50),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS game_genres (
    app_id BIGINT NOT NULL REFERENCES games(app_id),
    genre VARCHAR(150) NOT NULL,
    PRIMARY KEY (app_id, genre)
);

CREATE TABLE IF NOT EXISTS game_platforms (
    app_id BIGINT PRIMARY KEY REFERENCES games(app_id),
    windows BOOLEAN,
    mac BOOLEAN,
    linux BOOLEAN
);

CREATE TABLE IF NOT EXISTS game_player_history (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    app_id BIGINT NOT NULL REFERENCES games(app_id),
    player_count INTEGER NOT NULL CHECK (player_count >= 0),
    collected_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_player_history_game_time ON game_player_history (app_id, collected_at DESC);

CREATE TABLE IF NOT EXISTS game_review_stats (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    app_id BIGINT NOT NULL REFERENCES games(app_id),
    total_reviews BIGINT,
    total_positive BIGINT,
    total_negative BIGINT,
    review_score INTEGER,
    review_score_desc VARCHAR(100),
    collected_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_review_stats_game_time ON game_review_stats (app_id, collected_at DESC);

CREATE TABLE IF NOT EXISTS reviews (
    review_id BIGINT PRIMARY KEY,
    app_id BIGINT NOT NULL REFERENCES games(app_id),
    language VARCHAR(50),
    review_text TEXT,
    recommended BOOLEAN,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    playtime_forever_minutes INTEGER,
    playtime_at_review_minutes INTEGER,
    helpful_votes INTEGER,
    funny_votes INTEGER,
    weighted_vote_score NUMERIC(20,12)
);
CREATE INDEX IF NOT EXISTS idx_reviews_game ON reviews(app_id);
CREATE INDEX IF NOT EXISTS idx_reviews_created ON reviews(created_at DESC);

CREATE TABLE IF NOT EXISTS game_price_history (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    app_id BIGINT NOT NULL REFERENCES games(app_id),
    region VARCHAR(2) NOT NULL,
    currency VARCHAR(3),
    initial_price BIGINT,
    final_price BIGINT,
    discount_percent INTEGER CHECK (discount_percent BETWEEN 0 AND 100),
    collected_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_price_history_game_region ON game_price_history(app_id,region,collected_at DESC);

CREATE TABLE IF NOT EXISTS tracked_games (
    app_id BIGINT PRIMARY KEY REFERENCES games(app_id) ON DELETE CASCADE,
    enabled_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS saved_game_lists (
    list_name VARCHAR(16) NOT NULL CHECK (list_name IN ('favorites', 'comparison')),
    app_id BIGINT NOT NULL REFERENCES games(app_id) ON DELETE CASCADE,
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (list_name, app_id)
);
