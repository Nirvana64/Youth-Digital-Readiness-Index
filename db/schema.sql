-- Youth Digital Readiness Index Database Schema

-- Countries reference table
CREATE TABLE IF NOT EXISTS countries (
    iso3 VARCHAR(3) PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL,
    region VARCHAR(50),
    income_group VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Raw indicators from various sources
CREATE TABLE IF NOT EXISTS indicators_raw (
    id SERIAL PRIMARY KEY,
    iso3 VARCHAR(3) REFERENCES countries(iso3),
    year INTEGER NOT NULL,
    indicator_code VARCHAR(50) NOT NULL,
    indicator_name VARCHAR(200),
    value DECIMAL(15,4),
    source VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(iso3, year, indicator_code)
);

-- Processed features for index calculation
CREATE TABLE IF NOT EXISTS readiness_features (
    id SERIAL PRIMARY KEY,
    iso3 VARCHAR(3) REFERENCES countries(iso3),
    year INTEGER NOT NULL,
    -- Education indicators (normalized 0-1)
    secondary_enrollment DECIMAL(5,4),
    youth_literacy DECIMAL(5,4),
    -- Digital access indicators
    internet_users DECIMAL(5,4),
    mobile_subscriptions DECIMAL(5,4),
    -- Financial inclusion indicators
    account_ownership DECIMAL(5,4),
    mobile_money_usage DECIMAL(5,4),
    -- Employment indicators
    youth_unemployment DECIMAL(5,4), -- inverted for readiness
    neet_rate DECIMAL(5,4), -- inverted for readiness
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(iso3, year)
);

-- Final index scores
CREATE TABLE IF NOT EXISTS index_scores (
    id SERIAL PRIMARY KEY,
    iso3 VARCHAR(3) REFERENCES countries(iso3),
    year INTEGER NOT NULL,
    composite_score DECIMAL(5,4) NOT NULL,
    education_subindex DECIMAL(5,4),
    digital_subindex DECIMAL(5,4),
    finance_subindex DECIMAL(5,4),
    employment_subindex DECIMAL(5,4),
    methodology VARCHAR(20) DEFAULT 'weighted', -- 'pca' or 'weighted'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(iso3, year, methodology)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_indicators_country_year ON indicators_raw(iso3, year);
CREATE INDEX IF NOT EXISTS idx_features_country_year ON readiness_features(iso3, year);
CREATE INDEX IF NOT EXISTS idx_scores_year ON index_scores(year);

-- Sample African countries data
INSERT INTO countries (iso3, country_name, region, income_group) VALUES
('NGA', 'Nigeria', 'Sub-Saharan Africa', 'Lower middle income'),
('KEN', 'Kenya', 'Sub-Saharan Africa', 'Lower middle income'),
('GHA', 'Ghana', 'Sub-Saharan Africa', 'Lower middle income'),
('ZAF', 'South Africa', 'Sub-Saharan Africa', 'Upper middle income'),
('ETH', 'Ethiopia', 'Sub-Saharan Africa', 'Low income'),
('UGA', 'Uganda', 'Sub-Saharan Africa', 'Low income'),
('TZA', 'Tanzania', 'Sub-Saharan Africa', 'Lower middle income'),
('RWA', 'Rwanda', 'Sub-Saharan Africa', 'Low income'),
('SEN', 'Senegal', 'Sub-Saharan Africa', 'Lower middle income'),
('CMR', 'Cameroon', 'Sub-Saharan Africa', 'Lower middle income')
ON CONFLICT (iso3) DO NOTHING;