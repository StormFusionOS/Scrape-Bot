# AI SEO SCRAPER Documentation

## Overview

AI SEO SCRAPER is a comprehensive Python-based web intelligence platform designed to extract, analyze, and monitor SEO-critical data from competitor websites. The system performs automated crawling, SERP analysis, backlink extraction, citation monitoring, and technical SEO audits to provide actionable competitive intelligence.

## Table of Contents

1. [System Architecture](#system-architecture)
2. [Prerequisites](#prerequisites)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Core Components](#core-components)
6. [Database Schema](#database-schema)
7. [Usage Guide](#usage-guide)
8. [Data Extraction Workflow](#data-extraction-workflow)
9. [Troubleshooting](#troubleshooting)

---

## System Architecture

The system is built with a modular architecture consisting of 8 primary components:

```
AI SEO SCRAPER
├── proxy (proxy rotation & management)
├── drivers (custom Selenium & requests configuration)
├── custom_logging (structured logging system)
├── config (centralized configuration management)
├── crawler (core crawling engine)
├── citations (business listing extractors)
├── page_auditor (technical SEO analysis)
└── database (PostgreSQL data layer)
```

---

## Prerequisites

### Required Software
- **Python**: Version 3.11.9 or higher
- **PostgreSQL**: Any recent version
- **Chrome/Chromium**: For Selenium WebDriver

### Python Dependencies
See `requirements.txt` for the complete list of required packages.

---

## Installation

### 1. Set Up Database

Create the PostgreSQL database and tables using the provided schema in database dir:


### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Settings

Edit `config/config.ini` to match your environment and crawling preferences (see [Configuration](#configuration) section).

---

## Configuration

The `config.ini` file contains all system settings organized into sections:

| Section | Parameter | Type | Description | Default/Example |
|---------|-----------|------|-------------|---------|
| OUR BUSINESS |`business_name ` | String | Your business Name | ` ABC` |
| OUR BUSINESS |`business_url ` | URL | Your Business url | ` https://www.example.com` |
| PROXY |`proxy_list ` | List | List of proxy servers in format `user:pass@host:port`. <br><br>Empty list `[]` means no proxies will be used | ` [user:password@123.456.78.9:8080, 12.12.11.11]` |
| PROXY |`proxy_number ` | Integer | Used by Proxy class for proxy rotation. No need to change this | ` 0` |
| LOGGING |`log_dir ` | Path | The path to store the app.log file that contains log data | ` /custom_logging` |
| DRIVERS |`headless_mode ` | BOOLEAN | Driver visible window(GUI) preference. If True, windows are not visible | ` True` |
| DRIVERS |`bbb_driver_wait_time ` | Integer | Wait time (seconds) for BBB page elements | ` 5` |
| DRIVERS |`google_results_page_driver_wait_time ` | Integer | Wait time for Google SERP elements | ` 5` |
| DRIVERS |`yelp_driver_wait_time ` | Integer | Wait time for Yelp page elements | ` 5` |
| DRIVERS |`serp_driver_wait_time ` | Integer | General SERP wait time | ` 3` |
| DRIVERS |`seleniumbase_driver_setup_retry_attempts ` | Integer | Retry attempts for seleniumbase driver setup | ` 3` |
| DRIVERS |`yellowpages_driver_setup_retry_attempts ` | Integer | Retry attempts for yellowpages driver setup | ` 3` |
| DRIVERS |`yelp_driver_setup_retry_attempts ` | Integer | Retry attempts for yelp driver setup | ` 3` |
| DRIVERS |`google_business_profiles_driver_setup_retry_attempts ` | Integer | Retry attempts for Google business driver setup | ` 3` |
| DRIVERS |`bbb_driver_setup_retry_attempts ` | Integer | Retry attempts for bbb driver setup | ` 3` |
| DRIVERS |`google_results_page_driver_setup_retry_attempts ` | Integer | Retry attempts for SERPs driver setup | ` 3` |
| DRIVERS |`google_business_wait_time ` | Integer | Wait time for GBP profile elements | ` 5` |
| DRIVERS |`google_business_profile_wait_time ` | Integer | Wait time for GBP profile elements | ` 5` |
| GOOGLE BUSINESS PROFILE |`timeout ` | Integer | Request timeout in seconds | ` 5` |
| GOOGLE BUSINESS PROFILE |`num_reviews_to_get ` | Integer | Maximum number of reviews to extract | ` 10` |
| YELLOWPAGES |`num_pages_to_search_listing ` | Integer | Number of search result pages to check for matching business profile | ` 1` |
| BBB |`num_pages_to_search_listing ` | Integer | Number of search result pages to check for matching business profile | ` 1` |
| YELP |`num_pages_to_search_listing ` | Integer | Number of search result pages to check for matching business profile | ` 1` |
| YELP |`base_url ` | URL | Yelp base URL to use | ` https://www.yelp.co.uk` |
| CRAWLER PREFERENCES |`number_of_page_per_site ` | Integer | Maximum pages to crawl per website | ` 5` |
| CRAWLER PREFERENCES |`webpages_presedence_preference ` | List | Priority order for page types | ` ['homepage', 'services', 'about', 'blog', 'faq', 'contact']` |
| CRAWLER PREFERENCES |`number_of_concurrent_webpages ` | Integer | Webpages to crawl simultaneously per site | ` 3` |
| CRAWLER PREFERENCES |`number_of_concurrent_websites ` | Integer | Websites to crawl simultaneously | ` 3` |
| BACKLINKS |`max_number_of_google_results_pages_to_extract_backlinks ` | Integer | Max number of Google search result pages to extract backlink for each website | ` 1` |
| BACKLINKS |`excluded_domains ` | LIST | A list of domains to exclude from backlink search(not count as valid backlink) | ` ["facebook.com", "m.facebook.com", "campsite.bio"]` |
| BACKLINKS |`search_by_website_or_brand_name ` | Text | Search by "website" or "brand_name" | ` website` |
| SERP |`serp_keywords ` | LIST | A list of Keywords to search on google for SERPS analysis | ` ["How long should a well installed roof last in nevada?", 'Whats the best time for roof cleaning in nevada??', 'What should I consider most for roofing in in nevada?', 'Professional roofing help in nevada']` |
| SERP |`number_of_PAA_questions_to_expand ` | Integer | Number of People Also Ask questions to extract/expand | ` 5` |
| STORAGE |`hot_snapshots_dir ` | PATH | Absolute path to store hot html snapshots | ` C:\Users\HomePC\Desktop\hot_snapshots_dir` |
| DATABASE |`host` | Text | Postgres databse host | `localhost` |
| DATABASE |`database_name` | Text | Postgres database name | `scraper` |
| DATABASE |`user` | Text | Postgres database host | `root` |
| DATABASE |`password` | Text | Database password | `root` |
| DATABASE |`port` | Integer | Postgres Port | `5432` |


## Core Components

### 1. Proxy Manager (`proxy/`)

Manages proxy rotation for distributed crawling to avoid rate limiting and IP blocks.

### 2. Drivers (`drivers/`)

Provides customized Selenium WebDriver and requests objects optimized for different crawling tasks.

**Key Features:**
- Task-specific driver configurations
- Language detection and translation
- Popup handling
- Retry mechanisms
- Page load verification

**Driver Types:**
- Google Results Page Driver
- Google Business Profile Driver
- Yelp Driver
- BBB Driver
- Yellowpages Driver
- General SeleniumBase Driver
- Curl-cffi requests object

### 3. Custom Logging (`custom_logging/`)

Centralized logging system.

**CustomLog Class:**
- Creates domain doriented logger


### 4. Config (`config/`)

Configuration management system.

**ReadConfig Class:**
Methods for reading all configuration sections and converting data types appropriately.

### 5. Crawler (`crawler/`)

The heart of the system containing two primary classes:

#### CrawlerFuncs Class
Building block functions for web crawling:
- `robots.txt` parsing
- Sitemap extraction
- RSS feed parsing
- Meta tags extraction
- Header tag extraction (H1, H2)
- Schema data extraction
- Image alt text extraction
- Video data extraction
- Link extraction (internal/external)
- SERP analysis function
etc. 

#### Crawler Class
Orchestrates the complete crawling workflow:
- Website discovery and navigation
- Concurrent page crawling
- Change detection (hash-based)
- Data extraction coordination
- Citation profile discovery
- Backlink analysis
- Database integration

### 6. Citations (`citations/`)

Specialized extractors for major business listing platforms.

**Supported Platforms:**
- **Google Business Profile**: Profile data, reviews, ratings
- **Yelp**: Business listings, reviews, ratings
- **Better Business Bureau (BBB)**: Ratings, Reviews
- **Yellowpages**: Business listings, contact information, Reviews

**Key Features:**
- Automated business search
- Profile matching verification
- Review extraction with pagination
- Structured data extraction

### 7. Page Auditor (`page_auditor/`)

Technical SEO analysis engine.

**PageAudit Class Functions:**
- Raw vs rendered HTML comparison
- JavaScript-only text and links detection
- Indexability checks
- Accessibility (a11y) audits
- Performance proxy measurements
- Issue detection

**Audit Categories:**
- JavaScript dependency issues
- Accessibility violations
- Performance bottlenecks
- SEO technical issues

### 8. Database (`database/`)

PostgreSQL data layer for persistent storage.

**DataInserter Class:**
- Creates connection to database using credentials from config.ini file
- Inserts, Updates and reads from database
- Transaction management

---

## Database Schema

### Core Tables

#### 1. `competitors`
Stores competitor website information:
- `competitor_id` (PK)
- `competitor_domain` (unique)
- `competitor_name`
- `robots_txt`
- `sitemap_data` (JSONB)
- `feed_data` (JSONB)
- `category` (local/non-local)
- `priority` (low/medium/high)

#### 2. `competitor_pages`
Individual page data for competitors:
- `competitor_page_id` (PK)
- `competitor_id` (FK)
- `url` (unique)
- `page_type`
- `meta_title`, `meta_description`
- `last_hash` (for change detection)
- `last_scraped`
- `status_code`
- `competitor_page_data` (JSONB)
- `html_snapshot_path`

#### 3. `backlinks`
Backlink relationships:
- `backlink_id` (PK)
- `source_url`, `source_domain`
- `target_url`, `target_domain`
- `anchor_text`, `surround_text`
- `link_region` (boilerplate/body)
- `rel_attr`
- `first_seen`, `last_checked`
- `alive` (boolean)

#### 4. `citations`
Business listing profiles:
- `citation_id` (PK)
- `business_domain`
- `business_name`
- `citation_site`
- `citation_profile_url`
- `first_seen`, `last_seen`
- `citation_data` (JSONB)

#### 5. `referring_domains`
Domain authority metrics:
- `referring_domain_id` (PK)
- `domain_` (unique)
- `backlink_count`
- `inbody_link_count`
- `local_authority_raw`
- `authority_score` (normalized 0-100)
- `last_updated`

**Local Authority Score (LAS) Calculation:**
```sql
LAS_raw = LOG(backlink_count + 1) + (inbody_link_count × 0.6) + (citation_count × 0.3)
LAS_normalized = 100 × (LAS_raw - min_raw) / (max_raw - min_raw)
```

Use the function `upsert_referring_domains_and_update_las()` to recalculate scores.

#### 6. `page_audits`
Technical audit results:
- `page_audit_id` (PK)
- `page_url`, `page_domain`
- `audit_date`
- `status_code`
- `performance_proxy` (JSONB)
- `issues_found`, `issues_found_num`
- `detailed_data` (JSONB)
- `notes`

#### 7. `audit_issues`
Individual audit issue records:
- `audit_issue_id` (PK)
- `page_audit_id` (FK)
- `audit_issue_type`
- `description`
- `severity`
- `fixed`, `fixed_date`

### SERP Tables

#### 8. `serp_snapshots`
SERP query snapshots:
- `serp_snapshot_id` (PK)
- `query`
- `snapshot_date`
- `search_engine`
- `our_rank`

#### 9. `serp_results`
Individual SERP results:
- `serp_result_id` (PK)
- `serp_snapshot_id` (FK)
- `serp_result_rank`
- `url`, `title`, `snippet`
- `result_domain`
- `is_ours`

#### 10. `serp_people_also_ask`
People Also Ask (PAA) data:
- Question and answer text
- Source article and website information

#### 11. `serp_ai_overview`
AI-generated overview data:
- Overview text
- Source links (JSONB)

#### 12. `serp_answer_section`
Featured answer box data:
- Answer text
- Source links (JSONB)

---

## Usage Guide

### Command Line Interface

#### SERP Analysis
Analyzes search engine results pages for configured keywords:

```bash
python main.py serps
```

**What it does:**
- Initializes a SERP driver
- Searches Google for each keyword in config
- Extracts AI Overview data
- Extracts featured answer sections
- Captures organic results (top 10)
- Expands PAA questions as specified in config
- Stores all data in database

#### Website Crawling
Crawls one or more competitor websites:

```bash
# Single website
python main.py crawl https://www.example.com/

# Multiple websites (comma-separated, no spaces)
python main.py crawl https://www.example.com/,https://www.example2.com/,https://www.example3.com/
```

**What it does:**
- Extracts robots.txt, sitemap, RSS
- Crawls top N pages per site as specified in config
- Performs technical audits
- Discovers citation profiles
- Extracts backlinks
- Stores all data in database

---

## Data Extraction Workflow

### Complete Crawling Process

The `Crawler().crawl()` function executes the following workflow:

#### Phase 1: Initialization
```python
Input: URL(s) to crawl
- Normalize URL
- Extract domain
- Initialize website_data dictionary
- Create CrawlerFuncs instance
- Set up domain-specific logger
- Initialize all_webpages_data list
```

#### Phase 2: Site-Level Data Extraction

**Step 1: Foundational Data**
- Extract `robots.txt` (raw and parsed)
- Parse sitemap XML
- Extract RSS feed data

**Store in website_data:**
```python
{
    "site_url": str,
    "site_domain": str,
    "robots_txt_raw_data": str,
    "robots_txt_formatted_data": dict,
    "sitemap_data": dict,
    "rss_data": dict
}
```

**Step 2: Page Discovery**
- Fetch homepage HTML
- Extract navigation links
- Classify links by type (homepage, services, product, blog, faq, about, contact)
- If no nav links, use page links. If no links in page, use sitemap URLs
- Select top N pages based on `presedence_preference`  as set in config.ini
- Sort by priority as set in config.ini

#### Phase 3: Page-Level Data Extraction (Concurrent)

For each selected page (using `number_of_concurrent_webpages` threads):

**Step 3: Change Detection**
```python
webpage_data = {}
is_new_page = False
```

- Fetch HTML (requests first, fallback to browser)
- Normalize HTML
- Compute SHA-256 hash
- Fetch last hash from database
- Compare hashes
- If changed or new page, continue
- If unchanged, skip to next page
- Fetch last HTML snapshot from storage
- Compute diff between old and new HTML

**Store in webpage_data:**
```python
{
    "url": str,
    "page_type": str,
    "changes_occurred": bool,
    "is_new_page": bool,
    "changes": str,
    "new_homepage_html_snapshot": str,
    "new_hash": str
}
```

**Step 4: Content Extraction**

Extract structured data:
- **Meta tags**: title, description, robots, canonical, site_name
- **Headers**: H1 and H2 text with structure
- **Schema.org**: All JSON-LD and microdata
- **Images**: URLs and alt text
- **Videos**: Embedded video data
- **Links**: Internal/external, location (boilerplate/body)
- **Citation guide data**: Phone, address, business name for matching

**Store in webpage_data:**
```python
{
    "meta_data": dict,
    "headers_data": list,
    "schema_data": list,
    "images_data": dict,
    "videos_data": dict,
    "links_data": dict,
    "citations_guide_data": {
        "phone_number": str,
        "canonical": str,
        "domain": str,
        "address": str,
        "business_name": str
    }
}
```

**Step 5: Technical Audit**

Run PageAuditor:
- Compare raw vs rendered HTML
- Identify JavaScript-only content and links
- Check accessibility issues
- Measure performance proxies (load time, resource count)

**Store in webpage_data:**
```python
{
    "page_audit_data": dict
}
```

Append `webpage_data` to `all_webpages_data`.

**Add to website_data after loop:**
```python
website_data["all_webpages_data"] = all_webpages_data
```

#### Phase 4: Citations Discovery

**Step 6: Business Listing Extraction**

Check database for existing citation URLs. If not found, search for business:

**Extract unique values from all pages:**
- Phone numbers
- Addresses
- Business names

**For each citation platform:**

1. **Google Business Profile**
   - Search by phone number (primary)
   - Fallback to canonical URL
   - Verify match using phone, or URL
   - Extract profile data and reviews
2. **Yellowpages**
   - Search by phone number, fallback to business name + location
   - Extract listing data
   - Get reviews 

3. **Better Business Bureau (BBB)**
   - Search by phone number, fallback to business name + location
   - Extract data
   - Get business data and reviews 

4. **Yelp**
   - Search by business name + location
   - Verify using phone number or url
   - Extract listing data
   - Get reviews
**Store in website_data:**
```python
website_data["citations_data"] = {
    "google_business_data": dict,
    "yelp_data": dict,
    "bbb_data": dict,
    "yellowpages_data": dict
}
```

#### Phase 5: Backlink Analysis

**Step 7: Backlink Extraction**

Search Google for brand mentions:
```
"brand name" -site:yourdomain.com -site:facebook.com -site:instagram.com ...(excluded_domains)
```

Extract backlinks from search results:
- Source URL and domain
- Target URL and domain
- Anchor text
- Surrounding context text
- Link region (boilerplate vs body)
- Rel attributes (nofollow, sponsored, etc.)

Append all outbound links found during crawling.

Remove duplicates.

**Store in website_data:**
```python
website_data["backlink_data"] = [
    {
        "source_url": str,
        "target_url": str,
        "anchor_text": str,
        "rel_attr": str,
        "link_region": str,
        "context_text": str
    },
    ...
]
```

#### Phase 6: Database Storage

Insert all extracted data into PostgreSQL:
- Competitor and page records
- Backlinks with source/target relationships
- Citations with profile data
- Page audit results and issues
---


## Troubleshooting
### Common Issues
#### 1. Database Connection Errors
**Problem:** Cannot connect to PostgreSQL

**Solutions:**
- Verify PostgreSQL service is running
- Check `[DATABASE]` section in config.ini
- Ensure database and tables exist
- Verify user permissions

#### 2. WebDriver Issues
**Problem:** Selenium drivers fail to initialize

**Solutions:**
- Ensure Chrome/Chromium is installed
- Update ChromeDriver to match browser version although this happens automatically
- Check `headless_mode` setting
- Verify proxy configuration if using proxies
- Increase `retry_attempts` in config

#### 3. Rate Limiting / IP Blocking
**Problem:** Frequent HTTP 429 or 403 errors

**Solutions:**
- Enable and configure proxy rotation
- Reduce `number_of_concurrent_webpages`
- Increase driver wait times

#### 4. Citation Search Failures
**Problem:** Cannot find business listings

**Solutions:**
- Review driver wait times for citation platforms

#### 5. Memory Issues
**Problem:** High memory usage or crashes

**Solutions:**
- Reduce `number_of_concurrent_websites`
- Reduce `number_of_concurrent_webpages`
- Limit `number_of_page_per_site`

#### 6. HTML Snapshot Errors
**Problem:** Cannot read/write snapshot files

**Solutions:**
- Verify `hot_snapshots_dir` exists and is writable
- Check disk space
- Ensure proper file permissions

### Debugging Tips

1. **Enable Verbose Logging**
   - Check logs in the directory specified by `log_dir`

2. **Test Individual Components**
   - Test CrawlerFuncs methods on sample pages
   - Verify database connections independently
   - Test citation extractors with known listings

3. **Monitor Database**
   ```sql
   -- Check recent crawl activity
   SELECT * FROM competitor_pages 
   ORDER BY last_scraped DESC LIMIT 10;
   
   -- Check for failed audits
   SELECT * FROM page_audits 
   WHERE issues_found = TRUE;
   
   -- View authority scores
   SELECT * FROM referring_domains 
   ORDER BY authority_score DESC;
   ```

4. **Validate Configuration**
   - Ensure no syntax errors in config.ini
   - Verify list formats use proper Python syntax
   - Test with minimal configuration first
---

## Best Practices
### 1. Performance Optimization
- Use concurrent crawling judiciously
- Index database columns used in queries
- Rotate and test proxies regularly
- Monitor log files for errors
- Backup database regularly
- Review and update excluded domains list

---

**Last Updated:** 8th November 2025  
**Version:** 1.0