CREATE TABLE IF NOT EXISTS saved_recipes (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(180) NOT NULL,
    recipe_hash VARCHAR(64) NOT NULL,
    recipe_data JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_saved_recipes_user_hash UNIQUE (user_id, recipe_hash)
);

CREATE INDEX IF NOT EXISTS ix_saved_recipes_user_created
    ON saved_recipes (user_id, created_at);
