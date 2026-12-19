PRAGMA foreign_keys = ON;

CREATE TABLE plans (
    plan_id TEXT PRIMARY KEY,
    plan_name TEXT NOT NULL,
    line TEXT NOT NULL,
    monthly_price_inr REAL NOT NULL,
    data_cap_gb REAL NOT NULL
);

CREATE TABLE subscribers (
    subscriber_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    city TEXT NOT NULL,
    plan_id TEXT NOT NULL REFERENCES plans(plan_id),
    contract TEXT NOT NULL CHECK (contract IN ('month-to-month', 'one-year', 'two-year')),
    tenure_months INTEGER NOT NULL CHECK (tenure_months BETWEEN 1 AND 120),
    monthly_charges_inr REAL NOT NULL CHECK (monthly_charges_inr > 0),
    support_calls_30d INTEGER NOT NULL CHECK (support_calls_30d >= 0),
    autopay TEXT NOT NULL CHECK (autopay IN ('Yes', 'No')),
    signup_date TEXT NOT NULL,
    churned INTEGER NOT NULL CHECK (churned IN (0, 1)),
    cancellation_reason TEXT NOT NULL,
    retention_offer_declined INTEGER NOT NULL CHECK (retention_offer_declined IN (0, 1))
);

CREATE TABLE agents (
    agent_id TEXT PRIMARY KEY,
    agent_name TEXT NOT NULL,
    city TEXT NOT NULL,
    hours_before REAL NOT NULL,
    hours_after REAL NOT NULL
);

CREATE TABLE monthly_usage (
    subscriber_id TEXT NOT NULL REFERENCES subscribers(subscriber_id),
    month TEXT NOT NULL,
    data_gb REAL NOT NULL CHECK (data_gb >= 0),
    PRIMARY KEY (subscriber_id, month)
);

CREATE TABLE tickets (
    ticket_id TEXT PRIMARY KEY,
    subscriber_id TEXT NOT NULL REFERENCES subscribers(subscriber_id),
    created_at TEXT NOT NULL,
    category TEXT NOT NULL,
    channel TEXT NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('Low', 'Medium', 'High')),
    city TEXT NOT NULL,
    agent_id TEXT NOT NULL REFERENCES agents(agent_id),
    resolution_hours REAL,
    text TEXT NOT NULL
);