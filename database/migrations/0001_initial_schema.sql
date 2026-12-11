-- EcoBite Initial PostgreSQL Schema (Non-destructive / Idempotent)
-- Safe to run on an existing database: uses IF NOT EXISTS and never drops/overwrites records.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT ck_users_role CHECK (role IN ('consumer', 'producer', 'admin', 'ngo')),
    CONSTRAINT ck_users_email_non_empty CHECK (length(trim(email)) > 0),
    CONSTRAINT ck_users_name_non_empty CHECK (length(trim(name)) > 0)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email_lower ON users (lower(email));
CREATE INDEX IF NOT EXISTS ix_users_role ON users (role);

CREATE TABLE IF NOT EXISTS ngos (
    id SERIAL PRIMARY KEY,
    organization_name VARCHAR(200) NOT NULL,
    contact VARCHAR(120) NOT NULL,
    address TEXT NOT NULL,
    verification_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    CONSTRAINT uq_ngos_organization_name UNIQUE (organization_name),
    CONSTRAINT ck_ngos_verification_status CHECK (verification_status IN ('pending', 'verified', 'rejected', 'suspended'))
);
CREATE INDEX IF NOT EXISTS ix_ngos_verification_status ON ngos (verification_status);

CREATE TABLE IF NOT EXISTS producer_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    business_name VARCHAR(180) NOT NULL,
    business_type VARCHAR(64) NOT NULL,
    address TEXT NOT NULL,
    latitude NUMERIC(9, 6) NOT NULL,
    longitude NUMERIC(9, 6) NOT NULL,
    verification_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    CONSTRAINT uq_producer_profiles_user_id UNIQUE (user_id),
    CONSTRAINT ck_producer_profiles_business_type CHECK (business_type IN ('bakery', 'cafe', 'restaurant', 'grocery', 'supermarket', 'other')),
    CONSTRAINT ck_producer_profiles_verification_status CHECK (verification_status IN ('pending', 'verified', 'rejected', 'suspended')),
    CONSTRAINT ck_producer_latitude_range CHECK (latitude >= -90 AND latitude <= 90),
    CONSTRAINT ck_producer_longitude_range CHECK (longitude >= -180 AND longitude <= 180)
);
CREATE INDEX IF NOT EXISTS ix_producer_profiles_coords ON producer_profiles (latitude, longitude);
CREATE INDEX IF NOT EXISTS ix_producer_profiles_verification_status ON producer_profiles (verification_status);

CREATE TABLE IF NOT EXISTS consumer_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    saved_locations JSONB NOT NULL DEFAULT '[]'::jsonb,
    CONSTRAINT uq_consumer_profiles_user_id UNIQUE (user_id)
);

CREATE TABLE IF NOT EXISTS food_listings (
    id SERIAL PRIMARY KEY,
    producer_id INTEGER NOT NULL REFERENCES producer_profiles(id) ON DELETE CASCADE,
    food_name VARCHAR(180) NOT NULL,
    category VARCHAR(64) NOT NULL,
    description TEXT,
    image_url TEXT,
    original_price NUMERIC(10, 2) NOT NULL,
    discounted_price NUMERIC(10, 2) NOT NULL,
    available_quantity NUMERIC(10, 2) NOT NULL,
    reserved_quantity NUMERIC(10, 2) NOT NULL DEFAULT 0,
    quantity_unit VARCHAR(32) NOT NULL,
    expiry_datetime TIMESTAMPTZ NOT NULL,
    pickup_start TIMESTAMPTZ NOT NULL,
    pickup_end TIMESTAMPTZ NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_food_listings_original_price_non_negative CHECK (original_price >= 0),
    CONSTRAINT ck_food_listings_discounted_price_non_negative CHECK (discounted_price >= 0),
    CONSTRAINT ck_food_listings_discount_lte_original CHECK (discounted_price <= original_price),
    CONSTRAINT ck_food_listings_available_qty_non_negative CHECK (available_quantity >= 0),
    CONSTRAINT ck_food_listings_reserved_qty_non_negative CHECK (reserved_quantity >= 0),
    CONSTRAINT ck_food_listings_pickup_window_valid CHECK (pickup_end > pickup_start),
    CONSTRAINT ck_food_listings_status CHECK (status IN ('draft', 'active', 'sold_out', 'expired', 'cancelled'))
);
CREATE INDEX IF NOT EXISTS ix_food_listings_category ON food_listings (category);
CREATE INDEX IF NOT EXISTS ix_food_listings_producer_status ON food_listings (producer_id, status);
CREATE INDEX IF NOT EXISTS ix_food_listings_status_pickup_end ON food_listings (status, pickup_end);

CREATE TABLE IF NOT EXISTS reservations (
    id SERIAL PRIMARY KEY,
    consumer_id INTEGER NOT NULL REFERENCES consumer_profiles(id) ON DELETE RESTRICT,
    listing_id INTEGER NOT NULL REFERENCES food_listings(id) ON DELETE RESTRICT,
    quantity NUMERIC(10, 2) NOT NULL,
    total_amount NUMERIC(10, 2) NOT NULL,
    reservation_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_reservations_quantity_positive CHECK (quantity > 0),
    CONSTRAINT ck_reservations_total_amount_non_negative CHECK (total_amount >= 0),
    CONSTRAINT ck_reservations_status CHECK (reservation_status IN ('pending', 'confirmed', 'redeemed', 'cancelled', 'expired'))
);
CREATE INDEX IF NOT EXISTS ix_reservations_consumer_created ON reservations (consumer_id, created_at);
CREATE INDEX IF NOT EXISTS ix_reservations_listing_status ON reservations (listing_id, reservation_status);

CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    reservation_id INTEGER NOT NULL REFERENCES reservations(id) ON DELETE CASCADE,
    gateway_order_id VARCHAR(128),
    gateway_payment_id VARCHAR(128),
    amount NUMERIC(10, 2) NOT NULL,
    payment_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    CONSTRAINT uq_payments_reservation_id UNIQUE (reservation_id),
    CONSTRAINT uq_payments_gateway_order_id UNIQUE (gateway_order_id),
    CONSTRAINT uq_payments_gateway_payment_id UNIQUE (gateway_payment_id),
    CONSTRAINT ck_payments_amount_non_negative CHECK (amount >= 0),
    CONSTRAINT ck_payments_status CHECK (payment_status IN ('pending', 'created', 'authorized', 'captured', 'failed', 'refunded'))
);
CREATE INDEX IF NOT EXISTS ix_payments_status ON payments (payment_status);

CREATE TABLE IF NOT EXISTS pickup_tokens (
    id SERIAL PRIMARY KEY,
    reservation_id INTEGER NOT NULL REFERENCES reservations(id) ON DELETE CASCADE,
    token_hash VARCHAR(128) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    redeemed_at TIMESTAMPTZ,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    CONSTRAINT uq_pickup_tokens_reservation_id UNIQUE (reservation_id),
    CONSTRAINT uq_pickup_tokens_token_hash UNIQUE (token_hash),
    CONSTRAINT ck_pickup_tokens_status CHECK (status IN ('active', 'redeemed', 'expired', 'revoked'))
);
CREATE INDEX IF NOT EXISTS ix_pickup_tokens_status_expires ON pickup_tokens (status, expires_at);

CREATE TABLE IF NOT EXISTS carbon_impact_records (
    id SERIAL PRIMARY KEY,
    reservation_id INTEGER NOT NULL REFERENCES reservations(id) ON DELETE CASCADE,
    food_category VARCHAR(64) NOT NULL,
    rescued_quantity NUMERIC(10, 3) NOT NULL,
    quantity_unit VARCHAR(32) NOT NULL,
    emission_factor NUMERIC(10, 4) NOT NULL,
    emission_factor_source VARCHAR(255) NOT NULL,
    estimated_co2e NUMERIC(12, 4) NOT NULL,
    calculation_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_carbon_impact_reservation_id UNIQUE (reservation_id),
    CONSTRAINT ck_carbon_rescued_qty_positive CHECK (rescued_quantity > 0),
    CONSTRAINT ck_carbon_emission_factor_non_negative CHECK (emission_factor >= 0),
    CONSTRAINT ck_carbon_estimated_co2e_non_negative CHECK (estimated_co2e >= 0)
);
CREATE INDEX IF NOT EXISTS ix_carbon_impact_category_date ON carbon_impact_records (food_category, calculation_date);

CREATE TABLE IF NOT EXISTS favourites (
    id SERIAL PRIMARY KEY,
    consumer_id INTEGER NOT NULL REFERENCES consumer_profiles(id) ON DELETE CASCADE,
    producer_id INTEGER NOT NULL REFERENCES producer_profiles(id) ON DELETE CASCADE,
    CONSTRAINT uq_favourites_consumer_producer UNIQUE (consumer_id, producer_id)
);
CREATE INDEX IF NOT EXISTS ix_favourites_consumer_id ON favourites (consumer_id);
CREATE INDEX IF NOT EXISTS ix_favourites_producer_id ON favourites (producer_id);

CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    read_status BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_notifications_message_non_empty CHECK (length(trim(message)) > 0)
);
CREATE INDEX IF NOT EXISTS ix_notifications_user_read_created ON notifications (user_id, read_status, created_at);
