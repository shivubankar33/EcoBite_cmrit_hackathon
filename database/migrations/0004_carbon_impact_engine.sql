-- Versioned food-specific carbon factors and measured-mass audit metadata.
ALTER TABLE food_listings
    ADD COLUMN IF NOT EXISTS unit_weight_kg NUMERIC(10, 4),
    ADD COLUMN IF NOT EXISTS carbon_factor_key VARCHAR(64);

ALTER TABLE reservations
    ADD COLUMN IF NOT EXISTS food_category_snapshot VARCHAR(64),
    ADD COLUMN IF NOT EXISTS quantity_unit_snapshot VARCHAR(32),
    ADD COLUMN IF NOT EXISTS unit_weight_kg_snapshot NUMERIC(10, 4),
    ADD COLUMN IF NOT EXISTS carbon_factor_key_snapshot VARCHAR(64);

ALTER TABLE carbon_impact_records
    ADD COLUMN IF NOT EXISTS source_quantity NUMERIC(10, 2),
    ADD COLUMN IF NOT EXISTS source_quantity_unit VARCHAR(32),
    ADD COLUMN IF NOT EXISTS food_factor_key VARCHAR(64),
    ADD COLUMN IF NOT EXISTS emission_factor_version VARCHAR(128),
    ADD COLUMN IF NOT EXISTS emission_factor_unit VARCHAR(64),
    ADD COLUMN IF NOT EXISTS estimation_basis TEXT;
