-- Create required schemas
CREATE SCHEMA IF NOT EXISTS cards;
CREATE SCHEMA IF NOT EXISTS trades;
CREATE SCHEMA IF NOT EXISTS users;

-- Create 'cards' table
CREATE TABLE IF NOT EXISTS cards.cards (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    rarity INT NOT NULL CHECK (rarity >= 0 AND rarity <= 9),
    set_name TEXT NOT NULL,
    pack TEXT NOT NULL,
    image_url TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS card_pkey ON cards.cards (id);
CREATE INDEX IF NOT EXISTS card_rarity ON cards.cards (id, rarity);

-- Create 'users' table
CREATE TABLE IF NOT EXISTS users.users (
    discord_id BIGINT PRIMARY KEY,
    username TEXT NOT NULL,
    friend_code BIGINT UNIQUE
);
CREATE INDEX IF NOT EXISTS users_fcode ON users.users (discord_id, friend_code);

-- Create 'users_cards' table
CREATE TABLE IF NOT EXISTS users.users_cards (
    discord_id BIGINT NOT NULL,
    card_id TEXT NOT NULL,
    quantity INT NOT NULL,
    for_trade BOOLEAN,
    PRIMARY KEY (discord_id, card_id),
    FOREIGN KEY (card_id) REFERENCES cards.cards(id) ON DELETE CASCADE,
    FOREIGN KEY (discord_id) REFERENCES users.users(discord_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS users_cards_owned ON users.users_cards (discord_id, card_id, quantity);

-- Create 'trade_requests' table
CREATE TABLE IF NOT EXISTS trades.trade_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    discord_id BIGINT NOT NULL,
    offered_card_id TEXT,
    wanted_card_id TEXT NOT NULL,
    rarity INT NOT NULL,
    status VARCHAR(1) NOT NULL DEFAULT 'P',
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    updated_at TIMESTAMP NOT NULL DEFAULT now(),
    FOREIGN KEY (discord_id) REFERENCES users.users(discord_id) ON DELETE CASCADE,
    FOREIGN KEY (offered_card_id) REFERENCES cards.cards(id) ON DELETE CASCADE,
    FOREIGN KEY (wanted_card_id) REFERENCES cards.cards(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS trade_match_index ON trades.trade_requests (offered_card_id, wanted_card_id, rarity, status);

-- Create 'trade_matches' table
CREATE TABLE IF NOT EXISTS trades.trade_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trade_request_1_id UUID NOT NULL,
    trade_request_2_id UUID NOT NULL,
    discord_user_1_id BIGINT NOT NULL,
    discord_user_2_id BIGINT NOT NULL,
    offered_card_1_id TEXT NOT NULL,
    wanted_card_1_id TEXT NOT NULL,
    offered_card_2_id TEXT NOT NULL,
    wanted_card_2_id TEXT NOT NULL,
    rarity INT NOT NULL,
    created_at TIMESTAMP DEFAULT now(),
    status VARCHAR(1) DEFAULT 'P',
    FOREIGN KEY (trade_request_1_id) REFERENCES trades.trade_requests(id) ON DELETE CASCADE,
    FOREIGN KEY (trade_request_2_id) REFERENCES trades.trade_requests(id) ON DELETE CASCADE,
    CHECK (status IN ('P', 'C', 'F', 'M'))
);

-- Create the trigger function that enforces the rarity match
CREATE OR REPLACE FUNCTION public.enforce_rarity_match()
RETURNS TRIGGER AS $$
BEGIN
    -- Ensure that the offered card's rarity matches the specified rarity in the request
    IF (SELECT rarity FROM cards.cards WHERE id = NEW.offered_card_id) <> NEW.rarity THEN
        RAISE EXCEPTION 'Offered card rarity does not match the specified rarity';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Attach the trigger to 'trade_requests' table
DROP TRIGGER IF EXISTS trg_enforce_rarity_match ON trades.trade_requests;
CREATE TRIGGER trg_enforce_rarity_match
BEFORE INSERT OR UPDATE ON trades.trade_requests
FOR EACH ROW EXECUTE FUNCTION public.enforce_rarity_match();
