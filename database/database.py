import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import time

import psycopg2
from psycopg2.extras import Json
from datetime import datetime
from typing import Dict, Any, Optional

from urllib.parse import urlparse
import tldextract

from config.read_properties import ReadConfig
from custom_logging.custom_logging import CustomLog



class DatabaseInserter:
    def __init__(self, website_data: Dict[str, Any] = {}, serp_data=[], logger=""):
        """
        Initialize the DatabaseInserter.

        Args:
            webpage_data: Dictionary containing all data to be inserted from a website
            serp_data: Serp data to be stored
            logger: Logger object for logging success/failure messages
        """

        self.website_data = website_data

        if not logger:
            logger = CustomLog('database').get_logger()
        self.logger = logger

        self.serp_data = serp_data

        host = ReadConfig.get_database_host()
        dbname = ReadConfig.get_database_name()
        user = ReadConfig.get_database_user()
        password = ReadConfig.get_database_password()
        port = ReadConfig.get_database_port()

        self.conn = psycopg2.connect(
            host=host, dbname=dbname, user=user, password=password, port=port
        )

        self.logger.info("DatabaseInserter instance created successfully")

    def insert_competitor(self):
        """
        Insert data into the competitors table.

        Returns:
            competitor_id if successful, None otherwise
        """
        try:
            competitor_domain = self.website_data.get("site_domain")

            try:
                # get site name attribute from first page meta data
                competitor_name = list(
                    {
                        each_page.get("meta_data").get("og:site_name")
                        for each_page in self.website_data.get("all_webpages_data")
                    }
                )[0]
            except:
                competitor_name = ""

            feed_data = Json(self.website_data.get("rss_data"))
            sitemap_data = Json(self.website_data.get("sitemap_data"))
            robots_txt = self.website_data.get("robots_txt_raw_data")

            query = """
                INSERT INTO competitors (competitor_domain, competitor_name, feed_data, sitemap_data, robots_txt)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (competitor_domain) DO UPDATE
                SET competitor_name = EXCLUDED.competitor_name,
                    feed_data = EXCLUDED.feed_data,
                    sitemap_data = EXCLUDED.sitemap_data,
                    robots_txt = EXCLUDED.robots_txt
                RETURNING competitor_id;
            """

            with self.conn.cursor() as cursor:
                cursor.execute(
                    query,
                    (
                        competitor_domain,
                        competitor_name,
                        feed_data,
                        sitemap_data,
                        robots_txt,
                    ),
                )
                self.competitor_id = cursor.fetchone()[0]
                self.conn.commit()

            self.logger.info(
                f"Successfully inserted competitor: {competitor_domain} with ID: {self.competitor_id}"
            )

        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert competitor: {str(e)}")

    def save_html_snapshot(self, site_id, page_id, new_html_snapshot):
        """
        Save the HTML snapshot to a file and return the file path.

        Args:
            site_id (str): Identifier for the site.
            page_id (str): Identifier for the page.
            new_html_snapshot (str): HTML content to save.
            snapshot_dir (str): Base directory for snapshots (default: 'snapshots').

        Returns:
            str: Path to the saved HTML snapshot file.
        """
        try:
            # Ensure site directory exists
            snapshot_dir = ReadConfig.get_hot_snaphots_dir()
            site_path = os.path.join(snapshot_dir, str(site_id))
            os.makedirs(site_path, exist_ok=True)

            # Build file name with current date
            date_str = datetime.now().strftime("%Y_%m_%d")
            file_name = f"{page_id}_{date_str}.html"
            file_path = os.path.join(site_path, file_name)

            try:
                new_html_snapshot = new_html_snapshot.prettify()
            except:
                pass

            # Save HTML content to file
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_html_snapshot)

            return (True, file_path)

        except Exception as e:
            return (False, e)

    def insert_competitor_pages(self):
        """
        Insert data into the competitor_pages table.

        """
        try:
            competitor_id = self.competitor_id
            for webpage_data in self.website_data["all_webpages_data"]:
                if not webpage_data.get("changes_occurred"):
                    # No changes occurred in this page. Go to the next page
                    continue

                url = webpage_data.get("url")
                page_type = webpage_data.get("page_type")

                meta_title = webpage_data.get("meta_title")
                meta_description = webpage_data.get("meta_description")
                last_hash = webpage_data.get("new_hash")
                last_scraped = datetime.now()

                try:
                    status_code = webpage_data.get("page_audit_data").get("status_code")
                except:
                    status_code = ""

                competitor_page_data = Json(
                    {
                        "changes": webpage_data.get("changes"),
                        "meta_tags_data": webpage_data.get("meta_data"),
                        "headers_data": webpage_data.get("headers_data"),
                        "schema_data": webpage_data.get("schema_data"),
                        "images_data": webpage_data.get("images_data"),
                        "videos_data": webpage_data.get("videos_data"),
                        "links_data": webpage_data.get("links_data"),
                    }
                )

                # html_snapshot
                new_html_snapshot = webpage_data.get("new_html_snapshot")

                query = """
                    INSERT INTO competitor_pages 
                    (competitor_id, url, page_type, meta_title, meta_description, 
                    last_hash, last_scraped, status_code, competitor_page_data)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (url) DO UPDATE
                    SET meta_title = EXCLUDED.meta_title,
                        meta_description = EXCLUDED.meta_description,
                        last_hash = EXCLUDED.last_hash,
                        last_scraped = EXCLUDED.last_scraped,
                        status_code = EXCLUDED.status_code,
                        competitor_page_data = EXCLUDED.competitor_page_data
                    RETURNING competitor_page_id;
                """

                with self.conn.cursor() as cursor:
                    cursor.execute(
                        query,
                        (
                            competitor_id,
                            url,
                            page_type,
                            meta_title,
                            meta_description,
                            last_hash,
                            last_scraped,
                            status_code,
                            competitor_page_data if competitor_page_data else None,
                        ),
                    )
                    competitor_page_id = cursor.fetchone()[0]
                    self.conn.commit()

                self.logger.info(
                    f"Successfully inserted competitor page: {url} with ID: {competitor_page_id}"
                )

                # Save html snapshot
                self.logger.info(f"Saving html snapshot for: {url}")
                status, html_snapshot_path = self.save_html_snapshot(
                    site_id=self.competitor_id,
                    page_id=competitor_page_id,
                    new_html_snapshot=new_html_snapshot,
                )
                if status:
                    self.logger.info(
                        f"Successfully saved html snapshot for {url} at {html_snapshot_path}. Updating database with snapshot path"
                    )
                    try:
                        with self.conn.cursor() as cursor:
                            cursor.execute(
                                """
                                UPDATE competitor_pages
                                SET html_snapshot_path = %s
                                WHERE competitor_page_id = %s
                                AND competitor_id = %s;
                                """,
                                (html_snapshot_path, competitor_page_id, competitor_id),
                            )
                            self.conn.commit()
                        self.logger.info(
                            "Successfully updated html_snapshot_path in db"
                        )
                    except Exception as e:
                        # cursor.rollback()
                        self.logger.error(
                            f"Unable to update html_snapshot_path for {url}. Error: {e}!"
                        )

                else:
                    self.logger.error(
                        f"Unable to save html snapshot for {url}. Error: {html_snapshot_path}!"
                    )

        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert competitor page: {str(e)}")

    def get_html_snapshot_path(self, url):
        """
        Fetch html_snapshot_path from competitor_pages table for a given URL.

        Args:
            url (str): URL to look up.

        Returns:
            str or None: HTML snapshot path if found, else None.
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT html_snapshot_path FROM competitor_pages WHERE url = %s",
                    (url,),
                )
                result = cur.fetchone()
                if result:
                    return result[0]
                return None

        except Exception as e:
            print(f"Error fetching html_snapshot_path: {e}")
            return None

        finally:
            try:
                self.conn.close()
            except Exception as E:
                pass

    def get_citations_listing_urls_from_db(self, domain):
        """
        Fetch citations listing links for all available citation sites for the given domain.

        Args:
            domain (str): domain to look up listing links.

        Returns:
            str or None: HTML snapshot path if found, else None.
        """
        try:
            citation_listing_urls = {
                "google_business_profile": "",
                "yellow_pages": "",
                "bbb": "",
                "yelp": "",
            }
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT citation_site, citation_profile_url FROM citations WHERE business_domain = %s",
                    (domain,),
                )
                result_list = cur.fetchall()

                if result_list:
                    for result in result_list:
                        if result[0] == 'google business profile':
                            citation_listing_urls['google_business_profile'] = result[1]
                        elif result[0] == 'yellowpages':
                            citation_listing_urls['yellow_pages'] = result[1]
                        elif result[0] == 'bbb':
                            citation_listing_urls['bbb'] = result[1]
                        elif result[0] == 'yelp':
                            citation_listing_urls['yelp'] = result[1]
                
                    return (True, citation_listing_urls)
                
                return (False, 'No citation urls for this domain in the database')

        except Exception as e:
            self.conn.rollback()
            return(False, f"Error citation urls for this domain in the database: {e}")
            return None

        finally:
            try:
                self.conn.close()
            except Exception as E:
                pass

    def get_competitor_page_hash(self, url):
        """
        Fetch html_snapshot_path from competitor_pages table for a given URL.

        Args:
            url (str): URL to look up.

        Returns:
            str or None: HTML snapshot path if found, else None.
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT last_hash FROM competitor_pages WHERE url = %s",
                    (url,),
                )
                result = cur.fetchone()
                if result:
                    return (True, result[0])
                return (False, "No hash for this webpage. Most likely first time crawling")

        except Exception as e:
            return (False, e)

        finally:
            try:
                self.conn.close()
            except Exception as E:
                pass

    def insert_page_audit(self):
        """
        Insert data into the page_audits table.

        Returns:
            page_audit_id if successful, None otherwise
        """
        for webpage_data in self.website_data["all_webpages_data"]:
            try:
                if not webpage_data.get("changes_occurred"):
                    # No changes occurred in this page. Go to the next page
                    # self.logger.info('No Change for ')
                    continue

                audit_data = webpage_data.get("page_audit_data")

                page_url = audit_data.get("url")
                page_domain = urlparse(page_url).netloc
                audit_date = datetime.now().date()
                status_code = audit_data.get("status_code")
                performance_proxy = Json(audit_data.get("performance"))
                issues_found = True if audit_data.get("issues_found") else False
                issues_found_num = len(audit_data.get("issues_found"))
                detailed_data = Json(audit_data)

                self.logger.info(f"Inserting audit data for {page_url}")

                query = """
                    INSERT INTO page_audits 
                    (page_url, page_domain, audit_date, status_code, performance_proxy,
                    issues_found, issues_found_num, detailed_data)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING page_audit_id;
                """

                with self.conn.cursor() as cursor:
                    cursor.execute(
                        query,
                        (
                            page_url,
                            page_domain,
                            audit_date,
                            status_code,
                            performance_proxy,
                            issues_found,
                            issues_found_num,
                            detailed_data,
                        ),
                    )
                    page_audit_id = cursor.fetchone()[0]
                    self.conn.commit()

                self.logger.info(
                    f"Successfully inserted page audit for {page_url} with ID: {page_audit_id}"
                )

                # inset issues found
                if issues_found:
                    for issue in audit_data.get("issues_found"):
                        try:
                            audit_issue_type = issue.get("type")
                            description = issue.get("description")
                            self.logger.info(
                                f"Inserting audit issue: {audit_issue_type} for: {page_url}"
                            )

                            query = """
                                INSERT INTO audit_issues 
                                (page_audit_id, audit_issue_type, description)
                                VALUES (%s, %s, %s)
                                RETURNING audit_issue_id;
                            """

                            with self.conn.cursor() as cursor:
                                cursor.execute(
                                    query,
                                    (
                                        page_audit_id,
                                        audit_issue_type,
                                        description,
                                    ),
                                )
                                audit_issue_id = cursor.fetchone()[0]
                                self.conn.commit()

                            self.logger.info(
                                f"Successfully inserted audit issue: {audit_issue_type} for {page_url} with ID: {audit_issue_id}"
                            )

                        except Exception as e:
                            self.conn.rollback()
                            self.logger.error(
                                f"Failed to insert audit issue: {audit_issue_type} for {page_url} || Error: {str(e)}"
                            )

            except Exception as e:
                self.conn.rollback()
                self.logger.error(f"Failed to insert page audit: {str(e)}")

    def insert_backlink(self):
        """
        Insert data into the backlinks table.

        """
        try:
            backlinks_data = self.website_data.get("backlinks_data")

            if not backlinks_data:
                self.logger.info("No backlinks data from extracted data")
                return None

            outbound_backlinks_from_website = backlinks_data.get("outbound_backlinks_from_website")
            
            for each_backlink in outbound_backlinks_from_website:
                try:
                    source_url = each_backlink.get("source_url")
                    source_domain = urlparse(source_url).netloc.lower()
                    target_url = each_backlink.get("target_url")
                    target_domain = urlparse(target_url).netloc.lower()
                    anchor_text = each_backlink.get("anchor_text")
                    surround_text = each_backlink.get("context_snippet")
                    link_region = each_backlink.get("source_region")
                    rel_attr = each_backlink.get("rel_attributes")
                    first_seen = datetime.now()
                    last_checked = datetime.now()
                    alive = True

                    query = """
                        INSERT INTO backlinks 
                        (source_url, source_domain, target_url,target_domain, anchor_text, surround_text,
                        link_region, rel_attr, first_seen, last_checked, alive)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (source_url, target_url)
                        DO UPDATE
                        SET 
                            last_checked = EXCLUDED.last_checked,     
                            alive = EXCLUDED.alive,                   
                            anchor_text = COALESCE(EXCLUDED.anchor_text, backlinks.anchor_text),
                            surround_text = COALESCE(EXCLUDED.surround_text, backlinks.surround_text),
                            link_region = COALESCE(EXCLUDED.link_region, backlinks.link_region),
                            rel_attr = COALESCE(EXCLUDED.rel_attr, backlinks.rel_attr)
                        RETURNING backlink_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                source_url,
                                source_domain,
                                target_url,
                                target_domain,
                                anchor_text,
                                surround_text,
                                link_region,
                                rel_attr,
                                first_seen,
                                last_checked,
                                alive,
                            ),
                        )
                        backlink_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted or updated outbound backlink from {source_domain} with ID: {backlink_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(f"Failed to insert backlink: {str(e)}")
            try:
                backlinks_from_google_results_page = backlinks_data.get(
                    "backlinks_from_google_results_page"
                ).get("extracted_backlinks")
                self.logger.info("Inserting backlinks from google search")
            except:
                self.logger.info("No backlinks from google search")
                backlinks_from_google_results_page = []

            for each_backlink in backlinks_from_google_results_page:
                try:
                    source_url = each_backlink.get("source_url")
                    source_domain = each_backlink.get("source_domain")
                    target_url = each_backlink.get("target_url")
                    target_domain = urlparse(target_url).netloc.lower()
                    anchor_text = each_backlink.get("anchor_text")
                    surround_text = each_backlink.get("context_snippet")
                    link_region = each_backlink.get("source_region")
                    rel_attr = each_backlink.get("rel_attributes")
                    first_seen = datetime.now()
                    last_checked = datetime.now()
                    alive = True

                    query = """
                        INSERT INTO backlinks 
                        (source_url, source_domain, target_url,target_domain, anchor_text, surround_text,
                        link_region, rel_attr, first_seen, last_checked, alive)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,%s)
                        ON CONFLICT (source_url, target_url)
                        DO UPDATE
                        SET 
                            last_checked = EXCLUDED.last_checked,     
                            alive = EXCLUDED.alive,                   
                            anchor_text = COALESCE(EXCLUDED.anchor_text, backlinks.anchor_text),
                            surround_text = COALESCE(EXCLUDED.surround_text, backlinks.surround_text),
                            link_region = COALESCE(EXCLUDED.link_region, backlinks.link_region),
                            rel_attr = COALESCE(EXCLUDED.rel_attr, backlinks.rel_attr)
                        RETURNING backlink_id;

                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                source_url,
                                source_domain,
                                target_url,
                                target_domain,
                                anchor_text,
                                surround_text,
                                link_region,
                                rel_attr,
                                first_seen,
                                last_checked,
                                alive,
                            ),
                        )
                        backlink_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted or updated google results page backlink from {source_domain} with ID: {backlink_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(f"Failed to insert a backlink data: {str(e)}")

        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert backlink data: {str(e)}")
            return None

    def insert_citation(self):
        """
        Insert data into the citations table.

        """
        try:
            citations_data = self.website_data.get("extracted_citations_data")
            if not citations_data:
                self.logger.error("No citation data to save!")
                return None
            # Insert google business data
            google_business_data = citations_data.get("google_business_profile")

            if google_business_data:
                try:
                    self.logger.info("Inserting citation data: google business data")
                    business_domain = self.website_data.get("site_domain")
                    business_name = google_business_data[0].get("place_name")
                    citation_site = "google business profile"
                    citation_profile_url = google_business_data[0].get("place_url")
                    first_seen = datetime.now()
                    last_seen = datetime.now()

                    citation_data = Json(google_business_data)

                    query = """
                        INSERT INTO citations 
                        (business_domain, business_name, citation_site, citation_profile_url,
                        first_seen, last_seen, citation_data)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (citation_site, business_domain)
                        DO UPDATE
                        SET 
                            last_seen = EXCLUDED.last_seen, 
                            business_name = EXCLUDED.business_name,
                            citation_profile_url = EXCLUDED.citation_profile_url,
                            citation_data = EXCLUDED.citation_data
                        RETURNING citation_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                business_domain,
                                business_name,
                                citation_site,
                                citation_profile_url,
                                first_seen,
                                last_seen,
                                citation_data,
                            ),
                        )
                        citation_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted google business citation data for {business_domain} with ID: {citation_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(
                        f"Failed to insert google business citation. Error: {str(e)}"
                    )

            yellowpages_data = citations_data.get("yellow_pages")
            if yellowpages_data:
                try:
                    self.logger.info("Inserting citation data: yellowpages")
                    business_domain = self.website_data.get("site_domain")
                    business_name = yellowpages_data.get("business_name")
                    citation_site = "yellowpages"
                    citation_profile_url = yellowpages_data.get("listing_link")
                    first_seen = datetime.now()
                    last_seen = datetime.now()
                    citation_data = Json(yellowpages_data)

                    query = """
                        INSERT INTO citations 
                        (business_domain, business_name, citation_site, citation_profile_url,
                        first_seen, last_seen, citation_data)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (citation_site, business_domain)
                        DO UPDATE
                        SET 
                            last_seen = EXCLUDED.last_seen, 
                            business_name = EXCLUDED.business_name,
                            citation_profile_url = EXCLUDED.citation_profile_url,
                            citation_data = EXCLUDED.citation_data
                        RETURNING citation_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                business_domain,
                                business_name,
                                citation_site,
                                citation_profile_url,
                                first_seen,
                                last_seen,
                                citation_data,
                            ),
                        )
                        citation_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted yellopages citation data for {business_domain} with ID: {citation_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(
                        f"Failed to insert yellopages citation. Error: {str(e)}"
                    )

            bbb_data = citations_data.get("bbb")
            if bbb_data:
                try:
                    self.logger.info("Inserting citation data: bbb")
                    business_domain = self.website_data.get("site_domain")
                    business_name = bbb_data.get("business_name")
                    citation_site = "bbb"
                    citation_profile_url = bbb_data.get("bbb_listing_link")
                    first_seen = datetime.now()
                    last_seen = datetime.now()
                    citation_data = Json(bbb_data)

                    query = """
                        INSERT INTO citations 
                        (business_domain, business_name, citation_site, citation_profile_url,
                        first_seen, last_seen, citation_data)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (citation_site, business_domain)
                        DO UPDATE
                        SET 
                            last_seen = EXCLUDED.last_seen, 
                            business_name = EXCLUDED.business_name,
                            citation_profile_url = EXCLUDED.citation_profile_url,
                            citation_data = EXCLUDED.citation_data
                        RETURNING citation_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                business_domain,
                                business_name,
                                citation_site,
                                citation_profile_url,
                                first_seen,
                                last_seen,
                                citation_data,
                            ),
                        )
                        citation_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted bbb citation data for {business_domain} with ID: {citation_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(f"Failed to insert bbb citation. Error: {str(e)}")

            yelp_data = citations_data.get("yelp")
            if yelp_data:
                try:
                    self.logger.info("Inserting citation data: yelp")
                    business_domain = self.website_data.get("site_domain")
                    business_name = yelp_data.get("business_name")
                    citation_site = "yelp"
                    citation_profile_url = yelp_data.get("yelp_url")
                    first_seen = datetime.now()
                    last_seen = datetime.now()
                    citation_data = Json(yelp_data)

                    query = """
                        INSERT INTO citations 
                        (business_domain, business_name, citation_site, citation_profile_url,
                        first_seen, last_seen, citation_data)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (citation_site, business_domain)
                        DO UPDATE
                        SET 
                            last_seen = EXCLUDED.last_seen, 
                            business_name = EXCLUDED.business_name,
                            citation_profile_url = EXCLUDED.citation_profile_url,
                            citation_data = EXCLUDED.citation_data
                        RETURNING citation_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                business_domain,
                                business_name,
                                citation_site,
                                citation_profile_url,
                                first_seen,
                                last_seen,
                                citation_data,
                            ),
                        )
                        citation_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted yelp data for {business_domain} with ID: {citation_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(f"Failed to insert yelp. Error: {str(e)}")
            self.logger.info("Successfully inserted All citation data")

        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert citation: {str(e)}")

    def insert_serp_results(self, result_page_data, serp_snapshot_id):
        """
        Insert data into the serp_results table.

        """
        try:
            try:
                our_url = ReadConfig.get_our_business_url()
                our_domain = urlparse(our_url).netloc
            except:
                our_domain = ""

            # each_result = result_page_data[0]
            for each_result in result_page_data:
                try:
                    # self.logger.info("Inserting SERP result")
                    serp_result_rank = each_result.get("rank")
                    url = each_result.get("result_link")
                    title = each_result.get("result_title")
                    snippet = each_result.get("result_text")
                    result_domain = each_result.get("result_domain")
                    is_ours = True if our_domain == result_domain else False

                    query = """
                        INSERT INTO serp_results 
                        (serp_snapshot_id, serp_result_rank, url, title, snippet, result_domain, is_ours)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING serp_result_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                serp_snapshot_id,
                                serp_result_rank,
                                url,
                                title,
                                snippet,
                                result_domain,
                                is_ours,
                            ),
                        )
                        serp_result_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted SERP result with ID: {serp_result_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(f"Failed to insert a SERP result: {str(e)}")
        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert SERP results: {str(e)}")

    def insert_serp_people_also_ask(self, people_also_ask_data, serp_snapshot_id):
        """
        Insert data into the serp_people_also_ask table.

        Returns:
            serp_people_also_ask_id if successful, None otherwise
        """
        try:
            for each_question in people_also_ask_data:
                try:
                    question = each_question.get("question")
                    answer = each_question.get("answer")
                    article_title = each_question.get("article_title")
                    website_name = each_question.get("website_name")
                    website_url = each_question.get("website_link")
                    website_domain = each_question.get("website_domain")

                    query = """
                        INSERT INTO serp_people_also_ask 
                        (serp_snapshot_id, question, answer, article_title, 
                        website_name, website_url, website_domain)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING serp_people_also_ask_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query,
                            (
                                serp_snapshot_id,
                                question,
                                answer,
                                article_title,
                                website_name,
                                website_url,
                                website_domain,
                            ),
                        )
                        serp_people_also_ask_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted a people-also-ask section question with ID: {serp_people_also_ask_id}"
                    )
                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(
                        f"Failed to insert a people-also-ask section question: {str(e)}"
                    )

        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert PAA DATA: {str(e)}")

    def insert_serp_ai_overview(self, ai_overview_data, serp_snapshot_id):
        """
        Insert data into the serp_ai_overview table.

        Returns:
            serp_ai_overview_id if successful, None otherwise
        """
        try:
            ai_overview_text = ai_overview_data.get("ai_overview_text")
            ai_overview_links = ai_overview_data.get("ai_overview_links")

            query = """
                INSERT INTO serp_ai_overview 
                (serp_snapshot_id, ai_overview_text, ai_overview_links)
                VALUES (%s, %s, %s)
                RETURNING serp_ai_overview_id;
            """

            with self.conn.cursor() as cursor:
                cursor.execute(
                    query,
                    (
                        serp_snapshot_id,
                        ai_overview_text,
                        Json(ai_overview_links) if ai_overview_links else None,
                    ),
                )
                serp_ai_overview_id = cursor.fetchone()[0]
                self.conn.commit()

            self.logger.info(
                f"Successfully inserted AI overview data with ID: {serp_ai_overview_id}"
            )

        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert AI overview: {str(e)}")

    def insert_serp_answer_section(self, answer_data, serp_snapshot_id):
        """
        Insert data into the serp_answer_section table.
        """
        try:
            answer_text = answer_data.get("answer_text")
            answer_links = answer_data.get("answer_links")

            query = """
                INSERT INTO serp_answer_section 
                (serp_snapshot_id, answer_text, answer_links)
                VALUES (%s, %s, %s)
                RETURNING serp_answer_section_id;
            """

            with self.conn.cursor() as cursor:
                cursor.execute(
                    query,
                    (
                        serp_snapshot_id,
                        answer_text,
                        Json(answer_links) if answer_links else None,
                    ),
                )
                serp_answer_section_id = cursor.fetchone()[0]
                self.conn.commit()

            self.logger.info(
                f"Successfully inserted answer section with ID: {serp_answer_section_id}"
            )

        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert answer section: {str(e)}")

    def insert_serp_data_into_database(self):
        """
        Insert keyword SERPs data into the serp_snapshots table, serp_results table, serp_ai_overview, serp_answer_section and serp people also ask tables

        """
        try:
            try:
                our_url = ReadConfig.get_our_business_url()
                our_domain = urlparse(our_url).netloc
                self.logger.info(
                    "Successfully fetched our business url from config file"
                )

            except:
                self.logger.error("Error reading our business url from config file")
                our_domain = ""

            for query in self.serp_data.keys():
                try:
                    self.logger.info(
                        f"Inserting SERP snapshot data for query '{query}'"
                    )
                    snapshot_date = datetime.now()
                    search_engine = "google"

                    serp_result_data = self.serp_data.get(query)
                    if not serp_result_data:
                        # no serp result data
                        self.logger.error(f'No results data for query "{query}"')
                        continue
                    try:
                        result_page_data = serp_result_data.get(
                            "results_page_data"
                        ).get("results_page_data")
                    except:
                        self.logging.error(f"No results page data for '{query}'")
                        result_page_data = []

                    our_rank_list = [
                        result.get("rank")
                        for result in result_page_data
                        if result.get("result_domain") == our_domain
                    ]
                    our_rank = our_rank_list[0] if our_rank_list else None

                    query_sql = """
                        INSERT INTO serp_snapshots 
                        (query, snapshot_date, search_engine, our_rank)
                        VALUES (%s, %s, %s, %s)
                        RETURNING serp_snapshot_id;
                    """

                    with self.conn.cursor() as cursor:
                        cursor.execute(
                            query_sql, (query, snapshot_date, search_engine, our_rank)
                        )
                        serp_snapshot_id = cursor.fetchone()[0]
                        self.conn.commit()

                    self.logger.info(
                        f"Successfully inserted SERP snapshot for query '{query}' with ID: {serp_snapshot_id}"
                    )

                    if result_page_data:
                        self.logger.info(f"Inserting SERP results for '{query}'")

                        self.insert_serp_results(
                            result_page_data=result_page_data,
                            serp_snapshot_id=serp_snapshot_id,
                        )

                    ai_overview_data = serp_result_data.get("ai_overview_data")
                    if ai_overview_data.get("ai_overview_text"):
                        self.logger.info(f"Inserting AI overview results for '{query}'")
                        self.insert_serp_ai_overview(
                            ai_overview_data=ai_overview_data,
                            serp_snapshot_id=serp_snapshot_id,
                        )

                    answer_data = serp_result_data.get("answer_data")
                    if answer_data.get("answer_text"):
                        self.logger.info(
                            f"Inserting answer section results for '{query}'"
                        )
                        self.insert_serp_answer_section(
                            answer_data=answer_data, serp_snapshot_id=serp_snapshot_id
                        )
                    else:
                        self.logger.error("Answer data not present for this query")

                    try:
                        people_also_ask_data = serp_result_data.get(
                            "people_also_ask_data"
                        ).get("people_also_ask_data")
                    except:
                        people_also_ask_data = []
                        self.logger.error(f"No people also ask data for {query}")
                    if people_also_ask_data:
                        self.logger.info(
                            f"Inserting People also ask section results for '{query}'"
                        )
                        self.insert_serp_people_also_ask(
                            people_also_ask_data=people_also_ask_data,
                            serp_snapshot_id=serp_snapshot_id,
                        )

                    self.logger.info(
                        f"Successfully inserted all the data for '{query}'"
                    )

                except Exception as e:
                    self.conn.rollback()
                    self.logger.error(f"Failed to insert SERP snapshot: {str(e)}")

            try:
                self.conn.close()
                self.logger.info("Successfully closed database connection")
            except Exception as E:
                self.logger.error(f"Unable to close database connection : {E}")
        except Exception as e:
            self.conn.rollback()
            self.logger.error(f"Failed to insert SERP snapshot: {str(e)}")

    def insert_website_crawl_data(self):
        """
        Execute all insert functions fo crawling a website systematically.

        """
        try:
            self.logger.info("Starting systematic data insertion for all tables...")

            # Insert in order, respecting foreign key dependencies
            self.insert_competitor()
            self.insert_competitor_pages()
            self.insert_page_audit()
            self.insert_backlink()
            self.insert_citation()

            try:
                self.conn.close()
                self.logger.info("Successfully closed database connection")
            except Exception as E:
                self.logger.error(f"Unable to close database connection : {E}")

            self.logger.info("Data insertion complete.")
        except:
            self.logger.error("ERROR IN THE DATABASE INSERTION SECTION")

