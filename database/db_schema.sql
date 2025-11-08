DO
$do$
DECLARE
    r RECORD;
BEGIN
    FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public') LOOP
        EXECUTE 'DROP TABLE IF EXISTS public.' || quote_ident(r.tablename) || ' CASCADE';
    END LOOP;
END
$do$;


-- 1. competitors
CREATE TABLE competitors (
    competitor_id BIGSERIAL PRIMARY KEY,
    competitor_domain VARCHAR(255) UNIQUE NOT NULL,
    competitor_name VARCHAR(255),
	robots_txt TEXT,
	sitemap_data JSONB,
	feed_data JSONB,
    category VARCHAR(50) DEFAULT 'local', -- e.g. 'local', 'non-local'
    priority VARCHAR(20) DEFAULT 'medium'  -- low / medium / high
);

-- 2. competitor_pages
CREATE TABLE competitor_pages (
    competitor_page_id BIGSERIAL PRIMARY KEY,
    competitor_id BIGINT REFERENCES competitors(competitor_id) ON DELETE CASCADE,
    url TEXT UNIQUE NOT NULL,
    page_type VARCHAR(100),
    meta_title TEXT,
    meta_description TEXT,
    last_hash VARCHAR(255),
    last_scraped TIMESTAMP,
    status_code INT,
    competitor_page_data JSONB,
    html_snapshot_path TEXT
);
CREATE INDEX idx_competitor_pages_competitor_id ON competitor_pages(competitor_id);
CREATE INDEX idx_competitor_pages_url ON competitor_pages(url);

-- 3. backlinks
CREATE TABLE backlinks (
    backlink_id BIGSERIAL PRIMARY KEY,
    source_url TEXT NOT NULL,
    source_domain VARCHAR(255),
    target_url TEXT NOT NULL,
    target_domain TEXT NOT NULL,
    anchor_text TEXT,
    surround_text TEXT,
    link_region VARCHAR(50), -- 'boilerplate' or 'body'
    rel_attr VARCHAR(100),
    first_seen TIMESTAMP,
    last_checked TIMESTAMP,
    alive BOOLEAN DEFAULT TRUE,

	CONSTRAINT unique_source_target UNIQUE (source_url, target_url)

);
CREATE INDEX idx_backlinks_source_domain ON backlinks(source_domain);
CREATE INDEX idx_backlinks_target_url ON backlinks(target_url);

-- 4. citations
CREATE TABLE citations (
    citation_id BIGSERIAL PRIMARY KEY,
    business_domain VARCHAR(255) NOT NULL,
    business_name VARCHAR(255),
    citation_site VARCHAR(255),
    citation_profile_url TEXT,
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    citation_data JSONB,

	CONSTRAINT unique_citation UNIQUE (business_domain, citation_site)

);
CREATE INDEX idx_citations_domain ON citations(business_domain);

-- 5. referring_domains
CREATE TABLE referring_domains (
    referring_domain_id BIGSERIAL PRIMARY KEY,
    domain_ VARCHAR(255) UNIQUE NOT NULL,
    backlink_count INT,
    inbody_link_count INT,
    last_updated TIMESTAMP,
	local_authority_raw NUMERIC,	
    authority_score NUMERIC
);

-- 6: Function to update LAS
CREATE OR REPLACE FUNCTION upsert_referring_domains_and_update_las()
RETURNS VOID AS $$
DECLARE
    min_raw NUMERIC;
    max_raw NUMERIC;
BEGIN
    -- Step 1: Insert or update referring_domains from backlinks
	
    INSERT INTO referring_domains (domain_, backlink_count, inbody_link_count, last_updated)
    SELECT
        b.target_domain AS domain_,
        COUNT(*) AS backlink_count,
		SUM(CASE WHEN b.link_region = 'body' THEN 1 ELSE 0 END) AS inbody_link_count,
        NOW() AS last_updated
    FROM backlinks b
    GROUP BY b.target_domain
    ON CONFLICT (domain_)
    DO UPDATE SET
        backlink_count = EXCLUDED.backlink_count,
        inbody_link_count = EXCLUDED.inbody_link_count,
        last_updated = NOW();

    -- Step 2: Compute raw Local Authority Score
    
    UPDATE referring_domains
    SET local_authority_raw =
        LOG(backlink_count + 1)
        + (COALESCE(inbody_link_count, 0) * 0.6)
        + COALESCE((
            SELECT COUNT(*)
            FROM citations c
            WHERE c.business_domain = referring_domains.domain_
        ), 0) * 0.3;

    -- Step 3: Normalize LAS (0–100)

    SELECT MIN(local_authority_raw), MAX(local_authority_raw)
    INTO min_raw, max_raw
    FROM referring_domains;

    UPDATE referring_domains
    SET authority_score =
        CASE
            WHEN max_raw = min_raw THEN 50
            ELSE 100 * (local_authority_raw - min_raw) / (max_raw - min_raw)
        END;

    RAISE NOTICE 'Referring domains updated and LAS recalculated successfully.';
END;
$$ LANGUAGE plpgsql;


-- 7. page_audits
CREATE TABLE page_audits (
    page_audit_id BIGSERIAL PRIMARY KEY,
    page_url TEXT NOT NULL,
    page_domain VARCHAR(255),
    audit_date TIMESTAMP DEFAULT NOW(),
    status_code INT,
    performance_proxy JSONB,
    issues_found BOOLEAN,
    issues_found_num INT,
	detailed_data JSONB,
    notes TEXT
);
CREATE INDEX idx_page_audits_domain ON page_audits(page_domain);

-- 8. audit_issues
CREATE TABLE audit_issues (
    audit_issue_id BIGSERIAL PRIMARY KEY,
    page_audit_id BIGINT REFERENCES page_audits(page_audit_id) ON DELETE CASCADE,
    audit_issue_type VARCHAR(255),
    description TEXT,
    severity VARCHAR(100) DEFAULT 'medium',
    fixed BOOLEAN DEFAULT FALSE,
    fixed_date TIMESTAMP
);
CREATE INDEX idx_audit_issues_page_audit_id ON audit_issues(page_audit_id);

-- 9. serp_snapshots
CREATE TABLE serp_snapshots (
    serp_snapshot_id BIGSERIAL PRIMARY KEY,
    query TEXT NOT NULL,
    snapshot_date TIMESTAMP DEFAULT NOW(),
    search_engine VARCHAR(50) DEFAULT 'google',
    our_rank INT
);

-- 10. serp_results
CREATE TABLE serp_results (
    serp_result_id BIGSERIAL PRIMARY KEY,
    serp_snapshot_id BIGINT REFERENCES serp_snapshots(serp_snapshot_id) ON DELETE CASCADE,
    serp_result_rank INT,
    url TEXT,
    title TEXT,
    snippet TEXT,
    result_domain VARCHAR(255),
    is_ours BOOLEAN
);

CREATE INDEX idx_serp_results_snapshot ON serp_results(serp_snapshot_id);

-- 11. serp_people_also_ask
CREATE TABLE serp_people_also_ask (
    serp_people_also_ask_id BIGSERIAL PRIMARY KEY,
    serp_snapshot_id BIGINT REFERENCES serp_snapshots(serp_snapshot_id) ON DELETE CASCADE,
    question TEXT,
    answer TEXT,
    article_title TEXT,
    website_name VARCHAR(255),
    website_url TEXT,
    website_domain VARCHAR(255)
);

-- 12. serp_ai_overview
CREATE TABLE serp_ai_overview (
    serp_ai_overview_id BIGSERIAL PRIMARY KEY,
    serp_snapshot_id BIGINT REFERENCES serp_snapshots(serp_snapshot_id) ON DELETE CASCADE,
    ai_overview_text TEXT,
    ai_overview_links JSONB
);

-- 13. serp_answer_section
CREATE TABLE serp_answer_section (
    serp_answer_section_id BIGSERIAL PRIMARY KEY,
    serp_snapshot_id BIGINT REFERENCES serp_snapshots(serp_snapshot_id) ON DELETE CASCADE,
    answer_text TEXT,
    answer_links JSONB
);
