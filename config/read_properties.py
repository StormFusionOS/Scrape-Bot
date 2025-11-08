import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import configparser
import ast
import os
from pathlib import Path

config = configparser.RawConfigParser()
base_filepath = os.path.dirname(os.path.abspath(__file__))
ini_file_filepath = os.path.join(base_filepath, "config.ini")
config.read(ini_file_filepath)


class ReadConfig:
    #OUR BUSINESS
    @staticmethod
    def get_our_business_name() -> str:
        """
        Returns our business name from config

        """
        config.read(ini_file_filepath)

        return config.get("OUR_BUSINESS", "business_name")

    #OUR BUSINESS
    @staticmethod
    def get_our_business_url() -> str:
        """
        Returns our business url from config

        """
        config.read(ini_file_filepath)

        return config.get("OUR_BUSINESS", "business_url")

    ###DRIVERS PREFERENCES
    @staticmethod
    def get_driver_headless_mode() -> bool:
        """
        Returns the hot snapshots directory from config

        """
        config.read(ini_file_filepath)

        return True if config.get("DRIVERS", "headless_mode") == "True" else False

    @staticmethod
    def get_seleniumbase_driver_setup_retry_attempts():
        """
        Returns the seleniumbase driver setup retry attempts from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "seleniumbase_driver_setup_retry_attempts"))

    # BBB
    @staticmethod
    def get_bbb_driver_wait_time():
        """
        Returns the bbb driver loading time from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "bbb_driver_wait_time"))

    @staticmethod
    def get_bbb_driver_setup_retry_attempts():
        """
        Returns the bbb driver setup retry attempts from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "bbb_driver_setup_retry_attempts"))

    # google search results page
    @staticmethod
    def get_google_results_page_driver_wait_time():
        """
        Returns the google results page browser's wait time from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "google_results_page_driver_wait_time"))

    @staticmethod
    def get_google_results_page_driver_setup_retry_attempts():
        """
        Returns the bbb driver setup retry attempts from config

        """
        config.read(ini_file_filepath)

        return int(
            config.get("DRIVERS", "google_results_page_driver_setup_retry_attempts")
        )

    # YELP
    @staticmethod
    def get_yelp_driver_wait_time():
        """
        Returns the google results page browser's wait time from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "yelp_driver_wait_time"))

    @staticmethod
    def get_yelp_driver_setup_retry_attempts():
        """
        Returns the yelp driver setup retry attempts from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "yelp_driver_setup_retry_attempts"))
    
    @staticmethod
    def get_yelp_base_url():
        """
        Returns the yelp base url from config

        """
        config.read(ini_file_filepath)

        return config.get("YELP", "base_url")

    # YELLOPAGES
    @staticmethod
    def get_yellowpages_driver_setup_retry_attempts():
        """
        Returns the yellowpages_driver_setup_retry attempts from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "yellowpages_driver_setup_retry_attempts"))

    # GBP
    @staticmethod
    def get_google_business_profiles_driver_setup_retry_attempts():
        """
        Returns the google business driver setup retry attempts from config

        """
        config.read(ini_file_filepath)

        return int(
            config.get(
                "DRIVERS", "google_business_profiles_driver_setup_retry_attempts"
            )
        )

    # SERP
    @staticmethod
    def get_serp_driver_wait_time():
        """
        Returns the google results page browser's wait time from config

        """
        config.read(ini_file_filepath)

        return int(config.get("DRIVERS", "serp_driver_wait_time"))

    ### STORAGE
    @staticmethod
    def get_hot_snaphots_dir():
        """
        Returns the hot snapshots directory from config

        """
        config.read(ini_file_filepath)

        return os.path.abspath(config.get("STORAGE", "hot_snapshots_dir"))

    ### CRAWLER PREFERENCES
    @staticmethod
    def get_crawler_preferences_number_of_page_per_site():
        """
        Returns the crawler_preferences:number_of_page_per_site from config

        """
        config.read(ini_file_filepath)

        return int(config.get("CRAWLER_PREFERENCES", "number_of_page_per_site"))

    @staticmethod
    def get_crawler_preferences_webpages_presedence_preference():
        """
        Returns the crawler_preferences: webpages_presedence_preference from config

        """
        config.read(ini_file_filepath)

        return ast.literal_eval(
            config.get("CRAWLER_PREFERENCES", "webpages_presedence_preference")
        )

    @staticmethod
    def get_crawler_preferences_number_of_concurrent_webpages():
        """
        Returns the crawler_preferences:number_of_page_per_site from config

        """
        config.read(ini_file_filepath)

        return int(config.get("CRAWLER_PREFERENCES", "number_of_concurrent_webpages"))

    @staticmethod
    def get_crawler_preferences_number_of_concurrent_websites():
        """
        Returns the crawler_preferences: number_of_concurrent_websites from config

        """
        config.read(ini_file_filepath)

        return int(config.get("CRAWLER_PREFERENCES", "number_of_concurrent_websites"))

    @staticmethod
    def get_proxy_number():
        """
        Returns the proxy_number, that makes rotating proxies possible

        """
        config.read(ini_file_filepath)

        proxy_num = int(config.get("PROXY", "PROXY_NUMBER"))
        return proxy_num

    @staticmethod
    def update_ini_file(section, key, value):
        """
        Updates the config file with necessary data
        """
        config.read(ini_file_filepath)

        config[section][key] = value

        with open(ini_file_filepath, "w") as f:
            config.write(f)

    @staticmethod
    def get_log_dir():
        """
        Returns the logging file directory

        """
        config.read(ini_file_filepath)

        logging_path = os.path.abspath(
            os.path.dirname(base_filepath) + (config.get("LOGGING", "log_dir"))
        )

        return logging_path

    @staticmethod
    def get_proxy_list():
        """
        Returns the proxy_list

        """
        config.read(ini_file_filepath)

        proxy_list = ast.literal_eval(config.get("PROXY", "PROXY_LIST"))
        return proxy_list

    ## Citations
    ### Google business profile
    @staticmethod
    def get_gbp_base_url():
        return config.get("GOOGLE_BUSINESS_PROFILE", "BASE_URL")

    @staticmethod
    def get_gbp_timeout_value():
        return int(config.get("GOOGLE_BUSINESS_PROFILE", "TIMEOUT"))


    @staticmethod
    def get_gbp_number_of_user_reviews_to_get():
        """
        Returns the number of reviews left by users to be scraped for each business
        """
        return int(config.get("GOOGLE_BUSINESS_PROFILE", "NUM_REVIEWS_TO_GET"))

    # Yellowpages
    @staticmethod
    def get_yellowpages_num_pages_to_search_listing():
        """
        Returns the num_pages_to_search_listing from yellowpages from config

        """
        config.read(ini_file_filepath)

        return int(config.get("YELLOWPAGES", "num_pages_to_search_listing"))

    # BBB
    @staticmethod
    def get_bbb_num_pages_to_search_listing():
        """
        Returns the num_pages_to_search_listing from yellowpages from config

        """
        config.read(ini_file_filepath)

        return int(config.get("BBB", "num_pages_to_search_listing"))

    # YELP
    @staticmethod
    def get_yelp_num_pages_to_search_listing():
        """
        Returns the num_pages_to_search_listing from yellowpages from config

        """
        config.read(ini_file_filepath)

        return int(config.get("YELP", "num_pages_to_search_listing"))

    # BACKLINKS
    @staticmethod
    def get_backlinks_max_number_of_google_pages_to_extract():
        """
        Returns the num_pages_to_search_listing from yellowpages from config

        """
        config.read(ini_file_filepath)

        return int(
            config.get(
                "BACKLINKS", "max_number_of_google_results_pages_to_extract_backlinks"
            )
        )

    # BACKLINKS
    @staticmethod
    def get_backlinks_search_by_website_or_brand_name():
        """
        Returns the preference(website or brand name) of what to search by for backlinks from config

        """
        config.read(ini_file_filepath)

        return config.get("BACKLINKS", "search_by_website_or_brand_name")

    @staticmethod
    def get_backlinks_excluded_domains():
        """
        Returns the domains that are xcluded from backlinks search

        """
        config.read(ini_file_filepath)

        excluded_list = ast.literal_eval(config.get("BACKLINKS", "excluded_domains"))
        return excluded_list

    ## SERP
    @staticmethod
    def get_serp_keywords():
        """
        Returns the SERP keywords for serp analysis

        """
        config.read(ini_file_filepath)

        excluded_list = ast.literal_eval(config.get("SERP", "serp_keywords"))
        return excluded_list

    @staticmethod
    def get_serp_paa_questions_to_expand():
        """
        Returns the  number of PAA questions to expand suring SERPs data collection
        """
        config.read(ini_file_filepath)

        return int(config.get("SERP", "number_of_PAA_questions_to_expand"))

    # DATABASE
    @staticmethod
    def get_database_host():
        """
        Returns the  number of PAA questions to expand suring SERPs data collection
        """
        config.read(ini_file_filepath)

        return config.get("DATABASE", "host")

    @staticmethod
    def get_database_name():
        """
        Returns the  number of PAA questions to expand suring SERPs data collection
        """
        config.read(ini_file_filepath)

        return config.get("DATABASE", "database_name")

    @staticmethod
    def get_database_user():
        """
        Returns the  number of PAA questions to expand suring SERPs data collection
        """
        config.read(ini_file_filepath)

        return config.get("DATABASE", "user")

    @staticmethod
    def get_database_password():
        """
        Returns the  number of PAA questions to expand suring SERPs data collection
        """
        config.read(ini_file_filepath)

        return config.get("DATABASE", "password")

    @staticmethod
    def get_database_port():
        """
        Returns the  number of PAA questions to expand suring SERPs data collection
        """
        config.read(ini_file_filepath)

        return config.get("DATABASE", "port")
