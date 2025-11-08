import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import time
import dateparser

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.alert import Alert

from bs4 import BeautifulSoup, Comment, Tag

import re
from typing import Union, List, Dict
import random

import threading

import urllib
import tldextract
from url_normalize import url_normalize
from urllib.parse import urlparse, urljoin, quote, unquote

import phonenumbers
from phonenumbers import PhoneNumberFormat

import pandas as pd

import json

from io import StringIO
import xml.etree.ElementTree as ET
import copy


from drivers.drivers import Drivers
from custom_logging.custom_logging import CustomLog
from config.read_properties import ReadConfig
from database.database import DatabaseInserter



class BBBScraaper:
    lock = threading.Lock()

    BASE_URL = "https://www.bbb.org/"

    SEARCH_RESULT_ELEMENTS = 'div[class="card result-card"]'
    BOTTOM_PAGINATION_ELEMENTS = 'nav[aria-label="pagination"]'
    FOOTER_ELEMENT = "footer"
    NO_RESULTS_HEADER = "h1"

    RESULT_PAGE_BUSINESS_NAME_ELEMENT = 'a[class="text-blue-medium"]'
    CONTACT_AND_ADDRESS_REGION = 'div[class="stack"]'  # last in each result element
    RESULT_PAGE_PHONE_NUMBER_ELEMENT = "a"
    RESULT_PAGE_ADDRESS_ELEMENT = "p"

    PROFILE_CONTACT_ELEMENT = 'div[class="bpr-header-contact"]'
    PROFILE_LINK_TAG_ELEMENT = "a"
    PROFILE_BUSINESS_NAME = 'span[id="businessName"]'
    PROFILE_HEADER_BUSINESS_CATEGORY = 'p[class="bds-body bpr-header-category"]'
    PROFILE_BUSINESS_ADDRESS_ELEMENT = 'div[class="bpr-overview-address"]'
    PROFILE_YEARS_IN_BUSINESS = 'div[class="bpr-overview-dates stack"]'
    PROFILE_PRODUCTS_AND_SERVICES_HEADER = 'h3[class="bds-h4 bpr-products-heading"]'
    PROFILE_DATA_ELEMENTS = 'div[class="bpr-details-dl-data"]'
    REVIEW_ELEMENTS = 'li[class="card bpr-review stack dtm-review"]'

    MENU_ELEMENTS = 'ul[class="list-reset"]'

    AVERAGE_REVIEWS_RATING_ELEMENT = 'div[class="bpr-reviews-star-rating cluster"]'
    NUMBER_OF_REVIEWS_ELEMENT = 'p[class="bpr-reviews-average-of"]'
    NEXT_REVIEWS_PAGE = 'a[rel="next"]'

    def get_result_page_data_from_soup(self, soup):
        """
        Accepts a soup object, and returns a list of soup object for each listing search result
        Args:
            soup: A bs4 soup object of bbb result page
        returns:
            status(bool): True if executed successfully else false
            data(list): a list with each result's data in a dictionary
            error(str): the error that occurred, else none
        """
        try:
            page_search_results = soup.select(self.SEARCH_RESULT_ELEMENTS)
            data = [
                self.extract_results_page_data_from_each_result_element(result_element)
                for result_element in page_search_results
            ]
            status = True
            error = "NONE"
        except Exception as E:
            status = False
            data = []
            error = f"get_result_page_data_from_soup: {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_results_page_data_from_each_result_element(self, each_result):
        """
        Extract's the data of the result's page's listing element
        Args:
            each_result: a soup object for a result element
        Returns:
            dict: {
                    "listing_name": listing_name,
                    "listing_link": listing_link,
                    "phone_number": phone_number,
                    "address": address,
                }
        """

        listing_name = ""
        listing_link = ""
        phone_number = ""
        address = ""
        try:
            bussiness_name_element = each_result.select_one(
                self.RESULT_PAGE_BUSINESS_NAME_ELEMENT
            )
            listing_name = bussiness_name_element.get_text()
            link = (
                bussiness_name_element.get("href").split("/addressId/")[0]
                if "/addressId/" in bussiness_name_element.get("href")
                else bussiness_name_element.get("href")
            )
            listing_link = urljoin(self.BASE_URL, link)

            # each_result = page_search_results[2]
            contact_and_address_region = each_result.select(
                self.CONTACT_AND_ADDRESS_REGION
            )[-1]
            phone_number_element = contact_and_address_region.select_one(
                self.RESULT_PAGE_PHONE_NUMBER_ELEMENT
            )
            phone_number = phone_number_element.text if phone_number_element else ""

            address_element = contact_and_address_region.select_one(
                self.RESULT_PAGE_ADDRESS_ELEMENT
            )
            address = address_element.text if address_element else ""
        except:
            pass

        return {
            "listing_name": listing_name,
            "listing_link": listing_link,
            "phone_number": phone_number,
            "address": address,
        }

    def get_results_from_bbb_search_page(
        cls, business_name: str = "", business_location: str = "", page: int = 1
    ):
        """
        Structures bbb search url to extract search results for specified business, location and page
        Args:
            business_name(str): The business to get listings for
            business_location(str): location to search listings from
            page(int): The bbb page to get the results from
        Returns:
            status(bool):True if extraction was successfull esle False
            data(list): a list of extracted listing's data
            error(str): The error details if any occurred else NONE
        """

        try:
            url = f"https://www.bbb.org/search?find_country=USA&find_loc={business_location}&find_text={business_name}&page={page}"

            driver = Drivers.seleniumbase_bbb_driver(Drivers)
            driver.get(url)
            soup = BeautifulSoup(driver.page_source, "html.parser")

            status, data, error = cls.get_result_page_data_from_soup(soup).values()
            if status and data:
                status = True
                error = "NONE"
            else:
                # Check if there's no results
                no_results_header = soup.select_one(cls.NO_RESULTS_HEADER)
                try:
                    if no_results_header.text.lower().startswith("we're sorry"):
                        status = False
                        data = []
                        error = "get_results_from_bbb_search_page: NO RESULTS FOUND FOR THIS SEARCH"
                except:
                    status = False
                    error = "get_results_from_bbb_search_page: UNABLE TO GET RESULTS FOUND FOR THIS SEARCH"

        except Exception as E:
            status = False
            data = []
            error = f"get_results_from_bbb_search_page:{E}"
        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_data_from_bbb_business_using_link(
        self, bbb_listing_link: str, num_reviews: int = 10
    ):
        """
        Launches bbb driver and extracts business listing data
        Args:
            bbb_listing_link(str): the listing link on bbb
            num_reviews(int): number of reviews to extract from the listing profile
        Returns:
            A dictionary with ths data:
                status(bool): True if execution was successfull else False
                data: a dictionary with all the extracted data
                error: Details of the error if any occurred
        """

        try:
            driver = Drivers.seleniumbase_bbb_driver(Drivers)
            wait = WebDriverWait(driver, 10)

            driver.get(bbb_listing_link)
            soup = BeautifulSoup(driver.page_source, "html.parser")

            try:
                business_name = soup.select_one(self.PROFILE_BUSINESS_NAME).text
            except:
                business_name = ""

            try:
                business_category = soup.select_one(
                    self.PROFILE_HEADER_BUSINESS_CATEGORY
                ).text
            except:
                business_category = ""

            business_website = ""
            business_phone_number = ""
            contact_element = soup.select_one(self.PROFILE_CONTACT_ELEMENT)
            if contact_element:
                contact_data_elemnts = contact_element.select(
                    self.PROFILE_LINK_TAG_ELEMENT
                )

                for each_element in contact_data_elemnts:
                    try:
                        element_href = each_element.get("href")
                        element_text = each_element.text.lower().strip()

                        if element_href.startswith("http") and element_text.startswith(
                            "visit website"
                        ):
                            business_website = element_href

                        elif element_href.startswith("tel:"):
                            business_phone_number = element_text
                    except:
                        pass

            try:
                business_address = soup.select_one(
                    self.PROFILE_BUSINESS_ADDRESS_ELEMENT
                ).get_text(", ")
            except:
                business_address = ""

            try:
                years_in_business = soup.select_one(self.PROFILE_YEARS_IN_BUSINESS).text
                filler_words = (
                    soup.select_one(self.PROFILE_YEARS_IN_BUSINESS)
                    .select_one("strong")
                    .text
                )
                years_in_business = int(years_in_business.replace(filler_words, ""))

            except:
                years_in_business = ""

            try:
                products_and_services_header = soup.select_one(
                    self.PROFILE_PRODUCTS_AND_SERVICES_HEADER
                )
                if products_and_services_header:
                    products_and_services = (
                        products_and_services_header.find_next_sibling("div").get_text()
                    )
                else:
                    products_and_services = ""
            except:
                products_and_services = ""

            data_elements = soup.select(self.PROFILE_DATA_ELEMENTS)

            social_links = []
            business_categories = []
            additional_websites = []
            fax_numbers = []
            additional_phone_numbers = []
            type_of_entity = ""
            business_started = ""
            business_started_locally = ""
            business_incorporated = ""
            business_management = []
            related_businesses = []
            number_of_employees = ""
            user_reviews_data = []

            for data_element in data_elements:
                dt = data_element.select_one("dt").text.lower().strip()

                if dt == "social media":
                    all_dd_elements = data_element.select("dd")
                    social_links = [
                        element.select_one("a").get("href")
                        for element in all_dd_elements
                    ]

                elif dt == "business categories":
                    all_dd_elements = data_element.select_one("dd").select("a")
                    business_categories = [element.text for element in all_dd_elements]

                elif dt == "additional phone numbers":
                    all_dd_elements = data_element.select("dd")
                    additional_phone_numbers = [
                        element.select_one("a").get("href").replace("tel:", "")
                        for element in all_dd_elements
                    ]

                elif dt == "additional websites":
                    all_dd_elements = data_element.select("dd")
                    additional_websites = [
                        element.select_one("a").get("href")
                        for element in all_dd_elements
                    ]

                elif dt == "fax numbers":
                    all_dd_elements = data_element.select_one("dd")
                    fax_numbers = all_dd_elements.text.split(":")[-1].strip()

                elif dt == "type of entity:":
                    type_of_entity = data_element.select_one("dd").text

                elif dt == "business started:":
                    business_started = data_element.select_one("dd").text

                elif dt == "business started locally:":
                    business_started_locally = data_element.select_one("dd").text

                elif dt == "business incorporated:":
                    business_incorporated = data_element.select_one("dd").text

                elif dt == "business management:":
                    all_dd_elements = data_element.select("dd")
                    business_management = [element.text for element in all_dd_elements]

                elif dt == "related businesses:":
                    all_dd_elements = data_element.select("dd")
                    related_businesses = [element.text for element in all_dd_elements]

                elif dt == "number of employees:":
                    number_of_employees = data_element.select_one("dd").text
            try:
                menu_elements = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, self.MENU_ELEMENTS))
                ).find_elements(By.TAG_NAME, "li")
                reviews_element = [
                    element
                    for element in menu_elements
                    if element.text.lower() == "reviews"
                ][0]
                Drivers.click_a_button_element(driver, reviews_element)
            except Exception as E:
                print(E)
                pass

            soup = BeautifulSoup(driver.page_source, "html.parser")
            review_elements = soup.select(self.REVIEW_ELEMENTS)

            try:
                average_rating = float(
                    soup.select_one(self.AVERAGE_REVIEWS_RATING_ELEMENT).text.split(
                        "/"
                    )[0]
                )
                number_of_reviews = int(
                    soup.select_one(self.NUMBER_OF_REVIEWS_ELEMENT)
                    .get_text("\n")
                    .split("\n")[-1]
                    .lower()
                    .split("cust")[0]
                )

                if number_of_reviews < num_reviews:
                    num_reviews = number_of_reviews

                extracted_reviews = False
            except Exception as E:
                # print(f'Exception: -> {E}')
                average_rating = ""
                number_of_reviews = 0
                num_reviews = 0
                extracted_reviews = True

            while not extracted_reviews:
                for each_review_element in review_elements:
                    reviewer_name = ""
                    review_rating = ""
                    review_date = ""
                    review_text = ""
                    business_replied = ""

                    children_elements = [
                        child for child in each_review_element.find_all(recursive=False)
                    ]

                    try:
                        reviewer_name = children_elements[0].text.replace(
                            "Review from", ""
                        )
                        review_date = children_elements[1].text.replace("Date: ", "")
                        review_rating = children_elements[2].text[0]
                        review_text = children_elements[3].text
                        business_replied = True if len(children_elements) > 4 else False

                    except:
                        pass

                    user_reviews_data.append(
                        {
                            "reviewer_name": reviewer_name,
                            "review_rating": review_rating,
                            "review_date": review_date,
                            "review_text": review_text,
                            "business_replied": business_replied,
                        }
                    )

                if len(user_reviews_data) > num_reviews:
                    user_reviews_data = user_reviews_data[:num_reviews]
                    extracted_reviews = True
                    break
                else:
                    try:
                        next_page_button = wait.until(
                            EC.element_to_be_clickable(
                                (By.CSS_SELECTOR, self.NEXT_REVIEWS_PAGE)
                            )
                        )
                        Drivers.click_a_button_element(driver, next_page_button)
                        soup = BeautifulSoup(driver.page_source, "html.parser")
                        review_elements = soup.select(self.REVIEW_ELEMENTS)
                    except:
                        extracted_reviews = True
                        break

            data = {
                "bbb_listing_link": bbb_listing_link,
                "business_name": business_name,
                "business_category": business_category,
                "business_website": business_website,
                "business_phone_number": business_phone_number,
                "business_address": business_address,
                "average_rating": average_rating,
                "number_of_reviews": number_of_reviews,
                "years_in_business": years_in_business,
                "products_and_services": products_and_services,
                "social_links": social_links,
                "business_categories": business_categories,
                "additional_websites": additional_websites,
                "additional_phone_numbers": additional_phone_numbers,
                "fax_numbers": fax_numbers,
                "type_of_entity": type_of_entity,
                "business_started": business_started,
                "business_started_locally": business_started_locally,
                "business_incorporated": business_incorporated,
                "business_management": business_management,
                "related_businesses": related_businesses,
                "number_of_employees": number_of_employees,
                "user_reviews": user_reviews_data,
            }
            error = "NONE"
            status = True
            # print("Success")
        except Exception as E:
            status = False
            data = []
            error = f"get_data_from_bbb_business_using_link: Exception -> {E}"

        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_listing_profile_data_from_business_data(
        cls,
        phone_number: str = "",
        business_name: str = "",
        business_location: str = "",
        business_website: str = "",
    ):
        """
        Searches for business given phone number, business_name and location, and website
        One can search using:
        phone number only(best match)
        business name and location(mid match)
        business name only (least accurate match)

        Args:
            phone_number(str): business phone number (best match finder)
            business_name(str): business name(least match finder)
            business_location(str): business location
            business_website(str): business website url(second best match)

        Returns:
            return dict with status, data(a dict with listing data if found) and error
        """
        try:
            found_business_listing = False

            # Format phone number and mark it as the matcher
            if phone_number:
                search_business_name = phonenumbers.format_number(
                    phonenumbers.parse(phone_number, "US"),
                    PhoneNumberFormat.E164,
                )

                match_on = "phone number"

            # Edit matcher if using business_name
            elif business_name:
                search_business_name = business_name
                if business_website:
                    match_on = "business_website"
                else:
                    match_on = "business_name"

            if not business_location:
                business_location = "United States of America"

            pages_to_search = ReadConfig.get_bbb_num_pages_to_search_listing()

            for page_num in range(pages_to_search):
                status, result_page_data, error = cls.get_results_from_bbb_search_page(
                    business_name=search_business_name,
                    business_location=business_location,
                    page=page_num + 1,
                ).values()
                if status and result_page_data:
                    # item = result_page_data[0]
                    for item in result_page_data:
                        try:
                            if match_on == "phone number":
                                result_item_phone_number = phonenumbers.format_number(
                                    phonenumbers.parse(item["phone_number"], "US"),
                                    PhoneNumberFormat.E164,
                                )
                                if result_item_phone_number == search_business_name:
                                    found_business_listing = True
                                    business_listing_data = item
                                    break

                            elif match_on == "business_website":
                                bbb_listing_link = item.get("listing_link")
                                if bbb_listing_link:
                                    status, bbb_listing_data, error = (
                                        cls.get_data_from_bbb_business_using_link(
                                            bbb_listing_link=bbb_listing_link,
                                            num_reviews=0,
                                        ).values()
                                    )
                                    if status:
                                        item_business_website = bbb_listing_data.get(
                                            "business_website"
                                        )
                                        if item_business_website:
                                            input_domain = tldextract.extract(
                                                business_website
                                            ).top_domain_under_public_suffix
                                            item_domain = tldextract.extract(
                                                item_business_website
                                            ).top_domain_under_public_suffix

                                            if input_domain == item_domain:
                                                found_business_listing = True
                                                business_listing_data = item
                                                break

                            elif match_on == "business_name":
                                item_business_name = item["listing_name"].lower()
                                if item_business_name:
                                    if (
                                        item_business_name
                                        == search_business_name.lower()
                                    ):
                                        found_business_listing = True
                                        business_listing_data = item
                                        break
                        except:
                            pass

                if found_business_listing:
                    break

            if found_business_listing:
                if match_on == "business_website":
                    status = True
                    data = bbb_listing_data
                    error = "NONE"
                else:
                    bbb_listing_link = item.get("listing_link")
                    status, bbb_listing_data, error = (
                        cls.get_data_from_bbb_business_using_link(
                            bbb_listing_link=bbb_listing_link, num_reviews=0
                        ).values()
                    )
                    if status:
                        status = True
                        data = bbb_listing_data
                        error = "NONE"
                    else:
                        status = False
                        data = {}
                        error = "No data for this search from listing link"

            else:
                status = False
                data = {}
                error = "NO RESULTS FOUND"
        except Exception as E:
            status = False
            data = {}
            error = f"get_listing_profile_data_from_business_data: Exception Error occurred: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def bbb_get_listing_profile_data_from_citation_guide_data(cls, citation_guide_data):
        """
        Parses citations data and searches for business on yellowpages
        """
        try:
            extracted_data_successfully = False
            data = {}
            status = False
            error = "Unidentified"
            success_status = False

            for key in citation_guide_data.keys():
                for search_keyword in citation_guide_data[key]:
                    if key == "phone_numbers":
                        # Check if there's address present in cittions data. If so,use them to enhance search usng phone number, else just use phone number
                        addresses = citation_guide_data.get("addresses")
                        if addresses:
                            for each_address in addresses:
                                success_status, data, error = (
                                    cls.get_listing_profile_data_from_business_data(
                                        phone_number=search_keyword,
                                        business_location=each_address,
                                    ).values()
                                )

                                if success_status:
                                    break
                        else:
                            success_status, data, error = (
                                cls.get_listing_profile_data_from_business_data(
                                    phone_number=search_keyword
                                ).values()
                            )

                    elif key == "business_names":
                        # Check if there's address and canonical present in cittions data.
                        # If so, use them to enhance search usng business name,
                        # else just use business name
                        addresses = citation_guide_data.get("addresses")
                        canonical = citation_guide_data.get("canonical")
                        canonical = canonical if canonical else ""

                        if addresses:
                            for each_address in addresses:
                                success_status, data, error = (
                                    cls.get_listing_profile_data_from_business_data(
                                        business_name=search_keyword,
                                        business_location=each_address,
                                        business_website=canonical,
                                    ).values()
                                )

                                if success_status:
                                    break
                        else:
                            success_status, data, error = (
                                cls.get_listing_profile_data_from_business_data(
                                    business_name=search_keyword,
                                    business_website=canonical,
                                ).values()
                            )

                    if success_status:
                        extracted_data_successfully = True
                        break

                if extracted_data_successfully:
                    status = True
                    error = "NONE"
                    break
        except Exception as E:
            status = False
            error = f"Exception error in yellowpages_get_listing_profile_data_from_citations_guide_data: {E}"
            data = {}

        return_data = {"status": status, "data": data, "error": error}

        return return_data


class GoogleBusinessProfile:
    SEARCH_INPUT = (By.ID, "searchboxinput")
    SEARCH_BUTTON = (By.ID, "searchbox-searchbutton")
    FEED_ELEMENT = (By.CSS_SELECTOR, "div[role='feed']")
    END_OF_LIST_ELEMENT = (By.CSS_SELECTOR, "span[class='HlvSq']")
    RESULT_LINK_A_TAG = (By.CSS_SELECTOR, "a[class='hfpxzc']")

    PLACE_TITLE = (By.CSS_SELECTOR, 'h1[class="DUwDvf lfPIob"]')
    PLACE_RATING = (By.CSS_SELECTOR, 'div[class="fontDisplayLarge"]')
    PLACE_NUM_REVIEWS = (
        By.CSS_SELECTOR,
        'div[class="F7nice "]>span:nth-child(2) > span > span',
    )
    PLACE_CATEGORY = (By.CSS_SELECTOR, 'button[class="DkEaL "]')
    PLACE_ADDRESS = (
        By.CSS_SELECTOR,
        'button[data-item-id="address"] > div > div.rogA2c',
    )
    PLACE_PHONE_NUMBER = (
        By.CSS_SELECTOR,
        'button[class="CsEnBe"][data-tooltip="Copy phone number"] > div > div.rogA2c',
    )
    PLACE_WEBSITE_LINK = (
        By.CSS_SELECTOR,
        'a[data-item-id="authority"] > div > div.rogA2c',
    )
    PLACE_WEBSITE_LINK = (By.CSS_SELECTOR, 'a[data-item-id="authority"]')

    OVERVIEW_REVIEWS_ABOUT = (By.CSS_SELECTOR, 'div[role="tablist"][class="RWPxGd"]')

    # About section
    ABOUT_DATA = (By.CSS_SELECTOR, 'div[class="iP2t7d fontBodyMedium"]')

    # Reviews section
    REVIEWS_BREAKDOWN = (By.CSS_SELECTOR, 'tr[class="BHOKXe"]')
    TOTAL_NUMBER_OF_REVIEWS = (
        By.CSS_SELECTOR,
        'div[class="jANrlb "] > div[class="fontBodySmall"]',
    )

    REVIEWS_BY_MENTION = (By.CSS_SELECTOR, 'button[role="radio"][class="e2moi"]')

    REVIEWER_SECTION = (By.CSS_SELECTOR, 'div[class="jftiEf fontBodyMedium "]')
    REVIEWER_NAME = (By.CSS_SELECTOR, 'div[class="d4r55 fontTitleMedium"]')
    REVIEWER_METADATA = (By.CSS_SELECTOR, 'div[class="RfnDt "]')
    REVIEWER_RATING = (By.CSS_SELECTOR, 'span[class="kvMYJc"]')  # Aria label
    ALTERNATE_REVIEWER_RATING = (By.CSS_SELECTOR, 'span[class="fontBodyLarge fzvQIb"]')
    REVIEWER_DATE = (By.CSS_SELECTOR, 'span[class="rsqaWe"]')
    REVIEWER_TEXT = (By.CSS_SELECTOR, 'span[class="wiI7pd"]')

    REVIEW_SECTION_ELEMENT = (
        By.CSS_SELECTOR,
        'div[class="m6QErb DxyBCb kA9KIf dS8AEf XiKgde "]',
    )

    SEARCH_PAGE_WEBSITE_LINK_ELEMENT = (By.CSS_SELECTOR, 'a[data-value="Website"]')
    SEARCH_PAGE_PHONE_NUMBER_ELEMENT = (By.CSS_SELECTOR, 'span[class="UsdlK"]')
    SEARCH_PAGE_EACH_SEARCH_RESULT_ELEMENT = (
        By.CSS_SELECTOR,
        'div[class="Nv2PK tH5CWc THOPZb "]',
    )

    SEARCH_BY_WEBSITE_OR_PHONE_IDENTIFIER_ELEMENT = (
        By.CSS_SELECTOR,
        'div[class="tAiQdd"]',
    )
    SEARCH_PAGE_ = (By.CSS_SELECTOR, "abba")

    # Config
    TIMEOUT = ReadConfig.get_gbp_timeout_value()
    NUM_REVIEWS_TO_GET = ReadConfig.get_gbp_number_of_user_reviews_to_get()

    def get_listing_profiles_from_gbp_search(
        cls, search_text: str = "", number_of_search_results: int = 10
    ) -> dict:
        """
        Scrolls through the search results and returns the number of specified results
        It returns the found results if the search reaches the end
        Args:
            number_of_search_results (int): number of search results

        Returns:
            list : A list of the search result's url

        """
        try:
            driver = Drivers.seleniumbase_google_business_profile_driver()

            search_input_element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.SEARCH_INPUT)
            )

            search_input_element.clear()
            search_input_element.send_keys(search_text)
            time.sleep(1)

            search_button_element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.SEARCH_BUTTON)
            )
            search_button_element.click()

            time.sleep(1)
            # Confirm the results are visible
            try:
                search_results_element = WebDriverWait(driver, cls.TIMEOUT).until(
                    EC.visibility_of_element_located(cls.FEED_ELEMENT)
                )
            except:
                search_results_element = []

            if not search_results_element:
                status = False
                data = []
                error = "NO DATA FOR THIS SEARCH"

            else:
                finished = False
                number_of_links_gotten = 0
                search_result_list = []

                while not finished:
                    # Enter the place/business to be searched and press search.
                    feed_element = WebDriverWait(driver, cls.TIMEOUT).until(
                        EC.visibility_of_element_located(cls.FEED_ELEMENT)
                    )

                    feed_element.send_keys(Keys.PAGE_DOWN * 5)
                    # time.sleep(3)

                    # Get all the links
                    search_result_elements = driver.find_elements(
                        *cls.SEARCH_PAGE_EACH_SEARCH_RESULT_ELEMENT
                    )

                    for each_search_result_element in search_result_elements:
                        try:
                            business_profile_link = (
                                each_search_result_element.find_element(
                                    *cls.RESULT_LINK_A_TAG
                                ).get_attribute("href")
                            )
                        except:
                            business_profile_link = ""

                        try:
                            business_website = each_search_result_element.find_element(
                                *cls.SEARCH_PAGE_WEBSITE_LINK_ELEMENT
                            ).get_attribute("href")
                        except:
                            business_website = ""

                        try:
                            business_phone_number = (
                                each_search_result_element.find_element(
                                    *cls.SEARCH_PAGE_PHONE_NUMBER_ELEMENT
                                ).text
                            )
                        except:
                            business_phone_number = ""

                        search_result_list.append(
                            {
                                "business_profile_link": business_profile_link,
                                "business_website": business_website,
                                "business_phone_number": business_phone_number,
                            }
                        )
                    if len(search_result_list) >= number_of_search_results:
                        finished = True
                        break

                    else:
                        # Check if youve reached end of list
                        try:
                            end_of_list_element = WebDriverWait(driver, 3).until(
                                EC.visibility_of_element_located(
                                    cls.END_OF_LIST_ELEMENT
                                )
                            )
                            if end_of_list_element.is_displayed():
                                finished = True
                                break
                        except:
                            pass

                if search_result_list:
                    status = True
                    data = search_result_list
                    error = "NONE"
                else:
                    status = False
                    data = []
                    error = "NO RESULTS FOR THIS SEARCH"

        except Exception as E:
            status = False
            data = []
            error = f"Exception: E -> {E}"
        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_listing_data_using_website_or_phone_number(
        cls,
        website: str = "",
        phone_number: str = "",
        business_name: str = "",
        business_name_and_address: str = "",
        other_search_text: str = "",
    ):
        """
        Uses phone number and website url to search for profile
        """
        try:
            valid_match = False
            status = False
            error = "Unidentified"

            driver = Drivers.seleniumbase_google_business_profile_driver()
            cls.driver = driver
            search_input_element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.SEARCH_INPUT)
            )

            if website:
                match_on = "website"
                search_input = tldextract.extract(
                    website
                ).top_domain_under_public_suffix

            elif phone_number:
                match_on = "phone_number"

                search_input = phonenumbers.format_number(
                    phonenumbers.parse(phone_number, "US"),
                    PhoneNumberFormat.E164,
                )

            elif business_name:
                search_input = business_name
                match_on = "business_name"

            elif business_name_and_address:
                search_input = business_name_and_address
                match_on = "business_name_and_address"

            elif other_search_text:
                search_input = other_search_text
                match_on = "other_search_text"

            search_input_element.clear()
            search_input_element.send_keys(search_input)
            time.sleep(1)

            search_button_element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.SEARCH_BUTTON)
            )
            search_button_element.click()

            time.sleep(1)

            # Confirm only one result is visible
            try:
                identifier_element = WebDriverWait(driver, cls.TIMEOUT).until(
                    EC.visibility_of_element_located(
                        cls.SEARCH_BY_WEBSITE_OR_PHONE_IDENTIFIER_ELEMENT
                    )
                )

            except:
                identifier_element = ""

            if identifier_element:
                try:
                    ## Get overview details
                    overview_data = {}

                    place_name = cls.get_place_title_name(driver)
                    place_category = cls.get_place_category(driver)
                    place_address = cls.get_place_address(driver)
                    place_website = cls.get_place_website_link(driver)
                    place_phone_number = cls.get_place_phone_number(driver)

                    if match_on == "website":
                        place_domain = tldextract.extract(
                            place_website
                        ).top_domain_under_public_suffix
                        if search_input == place_domain:
                            valid_match = True

                        else:
                            status = False
                            error = f"Result website domain({place_domain}) does not match input website({search_input})"
                            data = overview_data

                    elif match_on == "phone_number":
                        try:
                            extracted_phone = phonenumbers.format_number(
                                phonenumbers.parse(place_phone_number, "US"),
                                PhoneNumberFormat.E164,
                            )

                            if search_input == extracted_phone:
                                valid_match = True

                            else:
                                status = False
                                error = f"Result phone number({extracted_phone}) does not match input phone number({search_input})"
                                data = overview_data

                        except Exception as E:
                            status = False
                            error = f"Unexpected error when matching phone number: Exception -> {E}"
                            data = overview_data

                    elif match_on in [
                        "other_search_text",
                        "business_name",
                        "business_name_and_address",
                    ]:
                        valid_match = True

                    if valid_match:
                        overview_data["place_url"] = driver.current_url
                        overview_data["place_name"] = place_name
                        overview_data["place_category"] = place_category
                        overview_data["place_address"] = place_address
                        overview_data["place_website"] = place_website
                        overview_data["place_phone_number"] = place_phone_number

                        status = True
                        error = "NONE"
                    data = overview_data

                except Exception as E:
                    status = False
                    error = f"Exception -> {E}"
                    data = overview_data
            else:
                status = False
                error = "No valid business found"
                data = []

        except Exception as E:
            status = False
            data = []
            error = f"Exception: E -> {E}"
        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def click_overview_button(cls, driver) -> bool:
        """
        Clicks the overview button
        Args:
            self: instance of the class
        returns:
            bool: True if button is clicked else False
        """
        try:
            overview_reviews_about = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.OVERVIEW_REVIEWS_ABOUT)
            )

            overview_reviews_about_buttons = overview_reviews_about.find_elements(
                By.TAG_NAME, "button"
            )
            overview_button_index = [
                i.text for i in overview_reviews_about_buttons
            ].index("Overview")

            overview_button = overview_reviews_about_buttons[overview_button_index]
            overview_button.click()
            time.sleep(0.5)
            return True
        except:
            return False

    def click_reviews_button(cls, driver) -> bool:
        """
        Clicks the reviews button
        Args:
            self: instance of the class
        returns:
            bool: True if button is clicked else False
        """
        try:
            overview_reviews_about = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.OVERVIEW_REVIEWS_ABOUT)
            )

            overview_reviews_about_buttons = overview_reviews_about.find_elements(
                By.TAG_NAME, "button"
            )

            reviews_button_index = [
                i.text for i in overview_reviews_about_buttons
            ].index("Reviews")

            reviews_button = overview_reviews_about_buttons[reviews_button_index]
            driver.execute_script(
                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                reviews_button,
            )
            time.sleep(1)
            ActionChains(driver).move_to_element(reviews_button).click().perform()
            # reviews_button.click()
            time.sleep(0.5)
            return True

        except Exception as E:
            print(f"Clicking reviews btn: {E}")
            return False

    def click_about_button(cls, driver) -> bool:
        """
        Clicks the about button
        Args:
            self: instance of the class
        returns:
            bool: True if button is clicked else False
        """
        try:
            overview_reviews_about = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.OVERVIEW_REVIEWS_ABOUT)
            )

            overview_reviews_about_buttons = overview_reviews_about.find_elements(
                By.TAG_NAME, "button"
            )

            about_button_index = [i.text for i in overview_reviews_about_buttons].index(
                "About"
            )

            about_button = overview_reviews_about_buttons[about_button_index]
            about_button.click()
            time.sleep(0.5)
            return True

        except:
            return False

    def get_place_title_name(cls, driver) -> float:
        """
        Gets the name/title of the place.

        Args:
            self: The instance with the place page already loaded

        Returns:
            place_name (str): The name of the place

        """
        try:
            # cls.click_overview_button(driver)

            element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.PLACE_TITLE)
            )

            return element.text
        except:
            return ""

    def get_place_average_review_rating(cls, driver) -> float:
        """
        Gets the rating of the place.

        Args:
            self: The instance with the place page already loaded

        Returns:
            rating (float): rating of the place

        """
        try:
            # cls.click_overview_button(driver)

            element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.PLACE_RATING)
            )

            average_rating = element.text
            average_rating = average_rating.replace("stars", "")
            average_rating = float(average_rating)

            return average_rating
        except:
            return 0

    def get_place_number_of_ratings_reviews(cls, driver) -> int:
        """
        Gets the rating of the place.

        Args:
            self: The instance with the place page already loaded

        Returns:
            number_of_reviews (float): number of ratings/reviews of the place

        """
        try:
            # cls.click_overview_button(driver)

            element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.PLACE_NUM_REVIEWS)
            )

            number_of_reviews = element.get_attribute("aria-label")
            number_of_reviews = (
                number_of_reviews.replace("(", "")
                .replace(")", "")
                .replace(",", "")
                .replace("reviews", "")
                .replace("review", "")
            )
            number_of_reviews = int(number_of_reviews)

            return number_of_reviews

        except:
            return 0

    def get_place_category(cls, driver) -> str:
        """
        Gets the category of the place.

        Args:
            self: The instance with the place page already loaded

        Returns:
            category (str): category of the place

        """
        try:
            # self.click_overview_button()

            element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.PLACE_CATEGORY)
            )

            return element.text
        except:
            return ""

    def get_place_address(cls, driver) -> str:
        """
        Gets the address of the place.

        Args:
            self: The instance with the place page already loaded

        Returns:
            address (str): address of the place

        """
        try:
            # self.click_overview_button()

            element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.PLACE_ADDRESS)
            )

            address = element.text

            return address
        except:
            try:
                ActionChains(driver).send_keys(Keys.PAGE_DOWN).perform()
                element = WebDriverWait(driver, cls.TIMEOUT).until(
                    EC.visibility_of_element_located(cls.PLACE_ADDRESS)
                )

                address = element.text

                return address
            except:
                return ""

    def get_place_website_link(cls, driver) -> str:
        """
        Gets the website of the place.

        Args:
            self: The instance with the place page already loaded

        Returns:
            website_link (str): website_link of the place

        """
        try:
            # self.click_overview_button()

            element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.PLACE_WEBSITE_LINK)
            )

            website_link = element.get_attribute("href")

            return website_link

        except:
            return ""

    def get_place_phone_number(cls, driver) -> str:
        """
        Gets the phone number of the place.

        Args:
            self: The instance with the place page already loaded

        Returns:
            phone_number (str): phone number of the place

        """
        try:
            # self.click_overview_button()

            element = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.PLACE_PHONE_NUMBER)
            )

            phone_number = element.text
            return phone_number

        except:
            return ""

    def get_about_data(cls, driver) -> dict:
        """
        Gets data from the about section and returns it as a dictionary
        Args:
            self: instance of the class
        returns:
            dict: data from the about section
        """
        try:
            cls.click_about_button(driver)

            about_page_raw_data = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_all_elements_located(cls.ABOUT_DATA)
            )
            about_page_data = {}

            for data in about_page_raw_data:
                category = data.find_element(By.TAG_NAME, "h2").text
                points = data.find_elements(
                    By.CSS_SELECTOR, "li > div > span:nth-child(2)"
                )
                points = [i.text for i in points]
                about_page_data[category] = points

            return about_page_data

        except:
            return {}

    def get_reviews_breakdown(cls, driver) -> dict:
        """
        returns the number of reviews for each star
        Returns:
            dict: A dictionary for count of reviews for each review star
        """
        cls.click_reviews_button(driver)

        reviews_breakdown = WebDriverWait(driver, cls.TIMEOUT).until(
            EC.visibility_of_all_elements_located(cls.REVIEWS_BREAKDOWN)
        )

        reviews_breakdown = [i.get_attribute("aria-label") for i in reviews_breakdown]

        reviews_breakdown_data = [
            int(
                i[9:]
                .replace(",", "")
                .replace("reviews", "")
                .replace("review", "")
                .strip()
            )
            for i in reviews_breakdown
        ]

        dict_keys = ["5 stars", "4 stars", "3 stars", "2 stars", "1 stars"]
        reviews_dict = dict(zip(dict_keys, reviews_breakdown_data))

        return reviews_dict

    def get_reviews_by_mentions(cls, driver) -> dict:
        """
        Gets the number of reviews for each mention in the reviews section
        Returns:
            A dictionary with the number of reviews for each mention {Mention: number_of_reviews}
        """
        try:
            cls.click_reviews_button(driver)

            ratings_by_mentions = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_all_elements_located(cls.REVIEWS_BY_MENTION)
            )[1:]
            data = [
                [i.text for i in each_mention.find_elements(By.TAG_NAME, "span")]
                for each_mention in ratings_by_mentions
            ]
            data = dict(zip([i[0] for i in data], [i[1] for i in data]))

            return data

        except:
            return {}

    def get_total_number_of_reviews(cls, driver) -> int:
        """
        Get the ttal number of reviews the place received
        Returns:
            int: the total number of reviews
        """
        try:
            cls.click_reviews_button(driver)

            reviews = WebDriverWait(driver, cls.TIMEOUT).until(
                EC.visibility_of_element_located(cls.TOTAL_NUMBER_OF_REVIEWS)
            )

            reviews = (
                reviews.text.replace("reviews", "")
                .replace("review", "")
                .replace(",", "")
                .strip()
            )

            return int(reviews)

        except:
            return 0

    def get_review_section_elements(cls, driver, number_of_reviews: int) -> list:
        """
        A function that returns selenium element objects for each review in the review section
        Args:
            number_of_reviews(int): numver of review elements to get

        Returns:
            list: The elements in a list
        """
        total_number_of_reviews = cls.get_total_number_of_reviews(driver)
        about_section_element = driver.find_element(*cls.REVIEW_SECTION_ELEMENT)
        about_section_element.send_keys(Keys.PAGE_DOWN * 4)

        reviews_elements = WebDriverWait(driver, cls.TIMEOUT).until(
            EC.visibility_of_all_elements_located(cls.REVIEWER_SECTION)
        )

        found_targeted_elements = False
        while found_targeted_elements is False:
            if (len(reviews_elements) >= total_number_of_reviews) or (
                len(reviews_elements) >= number_of_reviews
            ):
                found_targeted_elements = True
            else:
                about_section_element.send_keys(Keys.PAGE_DOWN * 4)
                # time.sleep(1)
                about_section_element.send_keys(Keys.PAGE_DOWN * 4)
                # time.sleep(1)
                about_section_element.send_keys(Keys.PAGE_DOWN * 4)
                # time.sleep(1)
                reviews_elements = WebDriverWait(driver, cls.TIMEOUT).until(
                    EC.visibility_of_all_elements_located(cls.REVIEWER_SECTION)
                )

        return reviews_elements[:number_of_reviews]

    def get_review_data_from_reviewer_section(cls, section_element) -> dict:
        """
        Receives a selenium element that contains a review and extracts all the details, eg
        reviewer's name, metadata, rating given, date given, review text
        Args:
            section_element(selenium.webdriver.remote.webelement.WebElement): element that contains reviewer data and review
        returns:
            dictionary of the extracted review data from the webelement
        """
        try:
            reviewers_name = section_element.find_element(*cls.REVIEWER_NAME).text
        except:
            reviewers_name = ""

        try:
            reviewers_metadata = section_element.find_element(
                *cls.REVIEWER_METADATA
            ).text
        except:
            reviewers_metadata = ""

        try:
            reviewers_rating = section_element.find_element(
                *cls.REVIEWER_RATING
            ).get_attribute("aria-label")
            reviewers_rating = (
                reviewers_rating.replace("stars", "").replace("star", "").strip()
            )
            reviewers_rating = float(reviewers_rating)
        except:
            try:
                reviewers_rating = section_element.find_element(
                    *cls.ALTERNATE_REVIEWER_RATING
                ).text
                reviewers_rating = reviewers_rating.split("/")[0].strip()
                reviewers_rating = float(reviewers_rating)
            except:
                reviewers_rating = ""

        try:
            reviewers_date = section_element.find_element(*cls.REVIEWER_DATE).text
            reviewers_date = dateparser.parse(reviewers_date).strftime("%d-%m-%Y")

        except:
            reviewers_date = ""

        try:
            reviewers_text = section_element.find_element(*cls.REVIEWER_TEXT).text
        except:
            reviewers_text = ""

        review_data = {
            "reviewers_name": reviewers_name,
            "reviewers_metadata": reviewers_metadata,
            "reviewers_rating": reviewers_rating,
            "reviewers_date": reviewers_date,
            "reviewers_text": reviewers_text,
        }

        return review_data

    def get_user_reviews_data(cls, driver, number_of_reviews: int) -> list[dict]:
        """
        Gets the data for the reviews posted. Returns a list of dictionaries
        Args:
            number_of_reviews(int): THhe number of reviews to get
        Returns:
            list: A list of dictionaries with the data from the reviews posted
        """
        section_elements = cls.get_review_section_elements(driver, number_of_reviews)

        data_list = []
        for i in section_elements:
            data = cls.get_review_data_from_reviewer_section(i)
            data_list.append(data)

        return data_list

    def get_page_source_from_url(cls, driver, url: str) -> str:
        """
        This function opens a new tab, goes to the url and returns the page source.
        If the page could not be loaded(invalid url), 'NO PAGE SOURCE' is returned
        Args:
            url(str) : the url of the site to get page source
        Returns:
            page_source(str) : the extracted page source
        """
        try:
            driver.execute_script("window.open('');")
            driver.switch_to.window(driver.window_handles[1])

            # Navigate to the target URL in the new tab
            driver.get(url)
            time.sleep(2)

            # Get the page source
            page_source = driver.page_source

            driver.close()

            driver.switch_to.window(driver.window_handles[0])

            return page_source

        except:
            return "NO PAGE SOURCE"

    def extract_socials_and_email_from_page_source(cls, page_source: str) -> dict:
        """
        Extracts social media links and email addresses from a page source and returns as a dictionary
        Args:
            page_source(str): The page source to extract socials and email addresses
        Returns:
            dict: A well formatted dictionary with the social media links and email addresses
        """
        soup = BeautifulSoup(page_source, "html.parser")

        # Find all links in the page
        all_links = soup.find_all("a", href=True)
        all_text = soup.get_text()

        # Define social media patterns
        social_patterns = {
            "Facebook": r"facebook.com",
            "Twitter": r"twitter.com",
            "LinkedIn": r"linkedin.com",
            "Instagram": r"instagram.com",
            "YouTube": r"youtube.com",
            "GitHub": r"github.com",
            "Pinterest": r"pinterest.com",
            "X": r"x.com",
            "Tiktok": r"tiktok.com",
            "Reddit": r"reddit.com",
        }

        email_pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

        # Dictionary to store extracted links
        social_links = {}

        # Extract social media links
        for link in all_links:
            href = link["href"]
            for platform, pattern in social_patterns.items():
                if re.search(pattern, href, re.IGNORECASE):
                    social_links[platform] = href

        emails = re.findall(email_pattern, all_text)
        social_links["Emails"] = list(set(emails))

        # Return the extracted social links
        return social_links

    def merge_dicts(cls, dicts) -> dict:
        """
        Merges dictionaried passed to it as a list and returns one large dictionary
        """
        merged = {}

        for d in dicts:
            for key, value in d.items():
                if value:
                    if key in merged:
                        if isinstance(merged[key], list):
                            if value not in merged[key]:
                                merged[key].append(value)
                        elif merged[key] != value:
                            merged[key] = [merged[key], value]
                    else:
                        merged[key] = value

        return merged

    def get_place_email_and_socials(cls, url) -> dict:
        """
        This function goes into a website, checks for emails and social contacts, and returns them in a dict
        """
        contact_pages = [
            "",
            "/contact",
            "/contact-us",
            "/support",
            "/help",
            "/about",
            "/about-us",
            "/customer-service",
            "/get-in-touch",
            "/faq",
            "/help-center",
        ]

        dict_list = []
        for page in contact_pages:
            contact_url = url + page
            page_source = cls.get_page_source_from_url(contact_url)

            socials = cls.extract_socials_and_email_from_page_source(page_source)
            dict_list.append(socials)

        socials_and_email = cls.merge_dicts(dict_list)

        return socials_and_email

    def extract_data_using_listing_url(cls, place_url) -> list:
        """
        Extracts data froom the place.This data is returned as a list of dictionaries:
        Args:
            The listing url of the business to extract data
        Returns:
            data: True if execution was successfull else False
            List: [overview, reviews, about]
                    overview: Contains place_name, place_category, place_addressl place_website, place_phone_number, email_and_socials
                    reviews: average_rating, number_of_reviews, review_breakdown, reviews_by_mention, user_reviews_data
                    about: Contents of the about section
            error: Details of the error that occurred else False
        """
        try:
            ## work
            driver = Drivers.seleniumbase_google_business_profile_driver()

            driver.get(place_url)

            ## Get overview details
            overview_data = {}

            place_name = cls.get_place_title_name(driver)
            place_category = cls.get_place_category(driver)
            place_address = cls.get_place_address(driver)
            place_website = cls.get_place_website_link(driver)
            place_phone_number = cls.get_place_phone_number(driver)

            overview_data["place_url"] = place_url
            overview_data["place_name"] = place_name
            overview_data["place_category"] = place_category
            overview_data["place_address"] = place_address
            overview_data["place_website"] = place_website
            overview_data["place_phone_number"] = place_phone_number

            ### Reviews
            reviews_data = {}
            if cls.click_reviews_button(driver):
                average_rating = cls.get_place_average_review_rating(driver)
                number_of_reviews = cls.get_total_number_of_reviews(driver)
                review_breakdown = cls.get_reviews_breakdown(driver)
                reviews_by_mention = cls.get_reviews_by_mentions(driver)
                user_reviews_data = cls.get_user_reviews_data(
                    driver, cls.NUM_REVIEWS_TO_GET
                )

                reviews_data["average_rating"] = average_rating
                reviews_data["number_of_reviews"] = number_of_reviews
                reviews_data["review_breakdown"] = review_breakdown
                reviews_data["reviews_by_mention"] = reviews_by_mention
                reviews_data["user_reviews_data"] = user_reviews_data

            else:
                reviews_data["average_rating"] = ""
                reviews_data["number_of_reviews"] = ""
                reviews_data["review_breakdown"] = ""
                reviews_data["reviews_by_mention"] = ""
                reviews_data["user_reviews_data"] = ""

            # About_data
            about_data = cls.get_about_data(driver)
            data = [overview_data, reviews_data, about_data]
            status = True
            error = "NONE"
        except Exception as E:
            status = False
            data = []
            error = f"extract_data_using_listing_url: {E}"

        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def get_listing_profile_from_citations_guide_data(cls, citation_guide_data, logger):
        """
        For each citation datapoint, check if there is a business profile for this and extract. break when you find one
        """

        try:
            extracted_data_successfully = False
            data = {}
            status = False
            error = "Unidentified"

            for key in citation_guide_data.keys():
                for search_keyword in citation_guide_data[key]:
                    if logger:
                        logger.info(
                            f"Using {key}:{search_keyword} to search for matching business on google business profiles"
                        )
                    if key == "phone_numbers":
                        success_status, data, error = (
                            cls.get_listing_data_using_website_or_phone_number(
                                phone_number=search_keyword
                            ).values()
                        )
                    elif key == "canonical":
                        success_status, data, error = (
                            cls.get_listing_data_using_website_or_phone_number(
                                website=search_keyword
                            ).values()
                        )

                    elif key == "business_names":
                        success_status, data, error = (
                            cls.get_listing_data_using_website_or_phone_number(
                                business_name=search_keyword
                            ).values()
                        )

                    elif key == "addresses":
                        success_status, data, error = (
                            cls.get_listing_data_using_website_or_phone_number(
                                business_name_and_address=search_keyword
                            ).values()
                        )
                    else:
                        success_status, data, error = (
                            cls.get_listing_data_using_website_or_phone_number(
                                other_search_text=search_keyword
                            ).values()
                        )

                    if success_status:
                        extracted_data_successfully = True
                        if logger:
                            logger.info(
                                f"Business found matching {key}: {search_keyword}!"
                            )
                        break
                    else:
                        if logger:
                            logger.info(
                                f"NO business found matching {key}: {search_keyword}!"
                            )

                if extracted_data_successfully:
                    print("success. Extracted data succesfully is true, breaking")
                    status = True
                    error = "NONE"
                    break
        except Exception as E:
            status = False
            error = (
                f"Exception error in get_listing_profile_from_citations_guide_data: {E}"
            )
            if logger:
                logger.error(
                    f"Error getting profile from google using citation data: || Error: {E}"
                )
            data = {}

        return_data = {"status": status, "data": data, "error": error}

        return return_data


class YellowPagesScrapper:
    lock = threading.Lock()

    BASE_URL = "https://www.yellowpages.com/"

    SEARCH_RESULT_ELEMENT = 'div[class="result"]'
    SEARCH_RESULT_PAGE_BUSINESS_NAME_ELEMENT = 'a[class="business-name"]'
    SEARCH_RESULT_PAGE_PHONE_NUMBER_ELEMENT = 'div[class="phones phone primary"]'
    SEARCH_RESULT_PAGE_LOCATION_ELEMENT = 'div[class="adr"]'
    SEARCH_RESULT_PAGE_WEBSITE = 'a[class="track-visit-website"]'
    LISTING_PHONE_NUMBER = 'a[class="phone dockable"]'
    LISTING_BUSINESS_NAME = 'h1[class="dockable business-name"]'
    LISTING_BUSINESS_WEBSITE = 'a[class="website-link dockable"]'
    LISTING_LOCATION = 'span[class="address"]'
    LISTING_RATING_HEADER_ELEMENT = 'a[class="yp-ratings"]'
    LISTING_REVIEW_COUNT_ELEMENT = 'span[class="count"]'
    LISTING_BUSINESS_INFO_SECTION = 'section[id="business-info"]'
    LISTING_REVIEW_ELEMENTS = 'article[class="clearfix"]'
    LISTING_REVIEWER_NAME = 'a[class="author"]'
    LISTING_REVIEWER_RATING = 'div[class="result-ratings overall"]'
    LISTING_REVIEW_DATE_POSTED = 'p[class="date-posted"]'
    LISTING_REVIEW_TEXT = 'div[class="review-response"]'
    LISTING_NEXT_REVIEW_PAGE_ELEMENT = 'span[class="next"]'

    def get_listings_from_yellowpages_search_page(
        self, business_name: str = "", business_location: str = "", page: int = 1
    ):
        """
        Returns al listings from search result page
        Args:
            business_name(str): the business name to search
            business_location(str): the business location to find the specified business
            page(int): the page to get businesses. Enables pagination
        Returns:
            Adictionary with these 3 items
                status(bool): True if execution was successfull else false
                data(list): a list of dictionaries containing the results of each search result
                error(str): the details of an error if any occurred
        """
        try:
            driver = Drivers.seleniumbase_yellowpages_driver(Drivers)

            search_url = f"https://www.yellowpages.com/search?search_terms={business_name}&geo_location_terms={business_location}&page={page}"

            driver.get(search_url)

            soup = BeautifulSoup(driver.page_source, "html.parser")

            search_result_page_elements = soup.select(self.SEARCH_RESULT_ELEMENT)

            search_results_data = []
            for each_search_result in search_result_page_elements:
                business_name = ""
                business_website = ""
                phone_number = ""
                location = ""
                yellowpages_listing_link = ""

                try:
                    each_search_result.select_one(self.SEARCH_RESULT_PAGE_WEBSITE).get(
                        "href"
                    )

                    business_name = each_search_result.select_one(
                        self.SEARCH_RESULT_PAGE_BUSINESS_NAME_ELEMENT
                    ).text

                    yellowpages_listing_link = urljoin(
                        self.BASE_URL,
                        each_search_result.select_one(
                            self.SEARCH_RESULT_PAGE_BUSINESS_NAME_ELEMENT
                        ).get("href"),
                    )

                    phone_number = each_search_result.select_one(
                        self.SEARCH_RESULT_PAGE_PHONE_NUMBER_ELEMENT
                    ).text

                    location = each_search_result.select_one(
                        self.SEARCH_RESULT_PAGE_LOCATION_ELEMENT
                    ).get_text(", ")

                    try:
                        business_website = each_search_result.select_one(
                            self.SEARCH_RESULT_PAGE_WEBSITE
                        ).get("href")
                    except:
                        pass

                    search_results_data.append(
                        {
                            "business_name": business_name,
                            "business_website": business_website,
                            "phone_number": phone_number,
                            "location": location,
                            "yellowpages_listing_link": yellowpages_listing_link,
                        }
                    )
                except:
                    pass
            if search_results_data:
                status = True
                data = search_results_data
                error = "NONE"
            else:
                status = False
                data = []
                error = "NO RESULTS FOUND FOR THIS SEARCH"

        except Exception as E:
            status = False
            data = []
            error = f"get_listings_from_yellowpages_search_page: Exception -> {E}"

        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_data_from_yellopages_business_using_link(
        self, listing_link: str = "", num_reviews: int = 10
    ):
        """
        Returns all listings from search result page
        Args:
            listing_link(str): the yellowpages business link to get data from
            num_reviews(int): the number of reviews to extract from the link
        Returns:
            A dictionary with these 3 items
                status(bool): True if execution was successfull else false
                data(dict): a dictionary containing the business' data
                error(str): the details of an error if any occurred
        """
        try:
            driver = Drivers.seleniumbase_yellowpages_driver(Drivers)
            driver.get(listing_link)

            wait = WebDriverWait(driver, 10)

            soup = BeautifulSoup(driver.page_source, "html.parser")

            try:
                business_name = soup.select_one(self.LISTING_BUSINESS_NAME).text
            except:
                business_name = ""

            try:
                phone_number = (
                    soup.select_one(self.LISTING_PHONE_NUMBER)
                    .get("href")
                    .replace("tel:", "")
                )
            except:
                phone_number = ""

            try:
                business_link = soup.select_one(self.LISTING_BUSINESS_WEBSITE).get(
                    "href"
                )
            except:
                business_link = ""

            try:
                business_location = soup.select_one(self.LISTING_LOCATION).get_text(
                    ", "
                )
            except:
                business_location = ""

            try:
                ratings_element = soup.select_one(self.LISTING_RATING_HEADER_ELEMENT)
                number_of_reviews = int(
                    ratings_element.select_one(self.LISTING_REVIEW_COUNT_ELEMENT)
                    .text.replace("(", "")
                    .replace(")", "")
                )
                rating_element = ratings_element.select_one("div").get("class")[1:]
                rating_mapper = {
                    "one": 1,
                    "two": 2,
                    "three": 3,
                    "four": 4,
                    "five": 5,
                    "half": 0.5,
                }
                average_rating = sum(
                    [rating_mapper[element] for element in rating_element]
                )

            except:
                number_of_reviews = 0
                average_rating = ""

            business_info_section = soup.select_one(self.LISTING_BUSINESS_INFO_SECTION)

            dt_elements = business_info_section.select("dt")
            dd_elements = business_info_section.select("dd")

            i = 0
            products_and_services = ""
            other_links = []
            categories = ""
            general_info = ""
            payment_method = ""
            amenities = ""
            social_links = []
            associations = ""

            for i in range(len(dt_elements)):
                dt_text = dt_elements[i].text.lower().strip()

                if dt_text == "services/products":
                    products_and_services = dd_elements[i].text.lower().strip()
                elif dt_text == "other links":
                    other_links = [a.get("href") for a in dd_elements[i].select("a")]
                elif dt_text == "categories":
                    categories = dd_elements[i].get_text("").strip()
                elif dt_text == "general info":
                    general_info = dd_elements[i].text.strip()
                elif dt_text == "payment method":
                    payment_method = dd_elements[i].get_text().strip()
                elif dt_text == "amenities":
                    amenities = dd_elements[i].text.strip()
                elif dt_text == "social links":
                    social_links = [a.get("href") for a in dd_elements[i].select("a")]
                elif dt_text == "associations":
                    associations = dd_elements[i].text.strip()
                elif dt_text == "amenities":
                    amenities = dd_elements[i].text.strip()

            user_reviews_data = []

            if number_of_reviews:
                successfully_extracted = False
                if number_of_reviews < num_reviews:
                    num_reviews = number_of_reviews

            else:
                successfully_extracted = True

            while not successfully_extracted:
                user_reviews_elements = soup.select(self.LISTING_REVIEW_ELEMENTS)

                for user_review_element in user_reviews_elements:
                    reviewer_name = ""
                    review_rating = ""
                    review_date = ""
                    review_text = ""

                    try:
                        reviewer_name = user_review_element.select_one(
                            self.LISTING_REVIEWER_NAME
                        ).text
                        review_date = user_review_element.select_one(
                            self.LISTING_REVIEW_DATE_POSTED
                        ).text
                        review_text = user_review_element.select_one(
                            self.LISTING_REVIEW_TEXT
                        ).text

                        rating_element = (
                            user_review_element.select_one(self.LISTING_REVIEWER_RATING)
                            .select_one("div")
                            .get("class")[1:]
                        )
                        rating_mapper = {
                            "one": 1,
                            "two": 2,
                            "three": 3,
                            "four": 4,
                            "five": 5,
                            "half": 0.5,
                        }
                        review_rating = sum(
                            [rating_mapper[element] for element in rating_element]
                        )

                        user_reviews_data.append(
                            {
                                "reviewer_name": reviewer_name,
                                "review_rating": review_rating,
                                "review_date": review_date,
                                "review_text": review_text,
                            }
                        )

                    except:
                        pass

                if len(user_reviews_data) > num_reviews:
                    user_reviews_data = user_reviews_data[:num_reviews]
                    successfully_extracted = True
                    break

                try:
                    next_review_page = wait.until(
                        EC.element_to_be_clickable(
                            (By.CSS_SELECTOR, self.LISTING_NEXT_REVIEW_PAGE_ELEMENT)
                        )
                    )
                    Drivers.click_a_button_element(driver, next_review_page)

                    soup = BeautifulSoup(driver.page_source, "html.parser")
                except:
                    successfully_extracted = True
                    break

            data = {
                "listing_link": listing_link,
                "business_name": business_name,
                "phone_number": phone_number,
                "business_link": business_link,
                "business_location": business_location,
                "number_of_reviews": number_of_reviews,
                "average_rating": average_rating,
                "products_and_services": products_and_services,
                "other_links": other_links,
                "categories": categories,
                "general_info": general_info,
                "payment_method": payment_method,
                "amenities": amenities,
                "social_links": social_links,
                "associations": associations,
                "user_reviews_data": user_reviews_data,
            }
            status = True
            error = "NONE"

        except Exception as E:
            status = False
            data = []
            error = f"get_listings_from_yellowpages_search_page: Exception -> {E}"

        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_listing_profile_data_from_business_data(
        cls,
        phone_number: str = "",
        business_name: str = "",
        business_location: str = "",
        business_website: str = "",
    ):
        """
        Searches for business given phone number, business_name, location and website
        Args:
            phone_number(str): business phone number (best match finder)
            business_name(str): business name(least match finder)
            business_location(str): business location
            business_website(str): business website url(second best match)

        Returns:
            return dict with status, data(a dict with listing data if found) and error
        """
        try:
            found_business_listing = False

            # Format phone number and mark it as the matcher
            if phone_number:
                search_business_name = phonenumbers.format_number(
                    phonenumbers.parse(phone_number, "US"),
                    PhoneNumberFormat.E164,
                )

                match_on = "phone number"

            # Edit matcher if using business_name
            elif business_name:
                search_business_name = business_name
                if business_website:
                    match_on = "business_website"
                else:
                    match_on = "business_name"

            if not business_location:
                business_location = "United States of America"

            pages_to_search = ReadConfig.get_yellowpages_num_pages_to_search_listing()

            for page_num in range(pages_to_search):
                status, result_page_data, error = (
                    cls.get_listings_from_yellowpages_search_page(
                        business_name=search_business_name,
                        business_location=business_location,
                        page=page_num + 1,
                    ).values()
                )
                if status and result_page_data:
                    # item = result_page_data[0]
                    for item in result_page_data:
                        try:
                            if match_on == "phone number":
                                result_item_phone_number = phonenumbers.format_number(
                                    phonenumbers.parse(item["phone_number"], "US"),
                                    PhoneNumberFormat.E164,
                                )
                                if result_item_phone_number == search_business_name:
                                    found_business_listing = True
                                    business_listing_data = item
                                    break
                            elif match_on == "business_website":
                                item_business_website = item["business_website"]
                                if item_business_website:
                                    input_domain = tldextract.extract(
                                        search_business_name
                                    ).top_domain_under_public_suffix
                                    item_domain = tldextract.extract(
                                        item_business_website
                                    ).top_domain_under_public_suffix

                                    if input_domain == item_domain:
                                        found_business_listing = True
                                        business_listing_data = item
                                        break

                            elif match_on == "business_name":
                                item_business_name = item["business_name"].lower()
                                if item_business_name:
                                    if (
                                        item_business_name
                                        == search_business_name.lower()
                                    ):
                                        found_business_listing = True
                                        business_listing_data = item
                                        break
                        except:
                            pass

                if found_business_listing:
                    break

            if found_business_listing:
                status = True
                data = business_listing_data
                error = "NONE"
            else:
                status = False
                data = {}
                error = "NO RESULTS FOUND"
        except Exception as E:
            status = False
            data = {}
            error = f"get_listing_profile_data_from_business_data: Exception Error occurred: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def yellowpages_get_listing_profile_data_from_citation_guide_data(
        cls, citation_guide_data
    ):
        """
        Parses citations data and searches for business on yellowpages
        """
        try:
            extracted_data_successfully = False
            data = {}
            status = False
            error = "Unidentified"
            success_status = False

            for key in citation_guide_data.keys():
                for search_keyword in citation_guide_data[key]:
                    if key == "phone_numbers":
                        # Check if there's address present in cittions data. If so,use them to enhance search usng phone number, else just use phone number
                        addresses = citation_guide_data.get("addresses")
                        if addresses:
                            for each_address in addresses:
                                success_status, data, error = (
                                    cls.get_listing_profile_data_from_business_data(
                                        phone_number=search_keyword,
                                        business_location=each_address,
                                    ).values()
                                )

                                if success_status:
                                    break
                        else:
                            success_status, data, error = (
                                cls.get_listing_profile_data_from_business_data(
                                    phone_number=search_keyword
                                ).values()
                            )

                    elif key == "business_names":
                        # Check if there's address and canonical present in cittions data.
                        # If so, use them to enhance search usng business name,
                        # else just use business name
                        addresses = citation_guide_data.get("addresses")
                        canonical = citation_guide_data.get("canonical")
                        canonical = canonical if canonical else ""

                        if addresses:
                            for each_address in addresses:
                                success_status, data, error = (
                                    cls.get_listing_profile_data_from_business_data(
                                        business_name=search_keyword,
                                        business_location=each_address,
                                        business_website=canonical,
                                    ).values()
                                )

                                if success_status:
                                    break
                        else:
                            success_status, data, error = (
                                cls.get_listing_profile_data_from_business_data(
                                    business_name=search_keyword,
                                    business_website=canonical,
                                ).values()
                            )

                    if success_status:
                        extracted_data_successfully = True
                        break

                if extracted_data_successfully:
                    status = True
                    error = "NONE"
                    break
        except Exception as E:
            status = False
            error = f"Exception error in yellowpages_get_listing_profile_data_from_citations_guide_data: {E}"
            data = {}

        return_data = {"status": status, "data": data, "error": error}

        return return_data


class YelpScrapper:
    lock = threading.Lock()

    HOMEPAGE_INPUT_LOCATION_ELEMENT = 'input[id="search_location"]'
    HOMEPAGE_INPUT_FIELD = 'input[id="search_description"]'

    HOMEPAGE_HEADER_ELEMENT = "h1"
    RESULTS_CONTAINER = 'div[data-testid="page-container"]'

    RESULT_LIST_ITEM_ELEMENT = 'div[data-traffic-crawl-id="OrganicBusinessResult"]'
    RESULT_TITLE_LINK_ELEMENT = 'a[class="y-css-1x1e1r2"]'
    BUSINESS_NAME = 'h1[class="y-css-olzveb"]'
    SEARCH_RESULT_PAGE_BISUNESS_NAME_ELEMENT = (
        'data-traffic-crawl-id="SearchResultBizName"'
    )

    HEADER_REVIEW_SECTION = 'div[data-testid="BizHeaderReviewCount"]'
    HEADER_AVERAGE_REVIEW_ELEMENT = 'span[class="y-css-qn4gww"]'

    FOOTER_ELEMENT = "footer"
    WEBSITE_AND_PHONE_ELEMENT = (
        'div[class="y-css-y8tdj8"][data-testid="cookbook-island"]'
    )

    BUSINESS_WEBSITE_IDENTIFIER_ELEMENT = 'span[aria-label="Business website"]'
    BUSINESS_CONTACT_IDENTIFIER_ELEMENT = 'span[aria-label="Business phone number"]'
    BUSINESS_ADDRESS_IDENTIFIER_ELEMENT = (
        'span[aria-label="Directions to the business"]'
    )
    ADDRESS_FROM_MAP_ELEMENT = "address"

    REVIEWS_SECTION = 'div[id="reviews"]'
    REVIEW_NAME_ELEMENT = 'span[data-font-weight="bold"]'
    REVIEW_RATING_ELEMENT = 'div[role="img"]'
    REVIEW_TEXT = 'span[lang="en"]'
    BUSINESS_REPLY_IDENTIFIER = 'div[data-testid="business-owner-passport"]'
    PAGINATION_REGION = 'div[aria-label="Pagination navigation"]'
    NEXT_REVIEW_PAGE_BUTTON = 'a[aria-label="Next"]'

    BASE_URL = ReadConfig.get_yelp_base_url()

    def get_n_businesses_from_search_page_outdated(
        self,
        business_name: str,
        business_location: str,
        number_of_businesses_to_extract: int = 10,
    ) -> dict:
        """
        Creates a url that gets the required businesses from specified location,
        Starts a yelp-curated seleniumbase driver that is able to scrape yelp
        Perform pagination
        """
        try:
            if not (business_name and business_location):
                return {
                    "status": False,
                    "data": False,
                    "error": "provide both business location and business name",
                }

            all_extracted_business_profiles = []
            start = 0
            successfull_extraction = False
            end_of_results = False
            no_profiles_extracted_rounds = 0

            search_url = f"{self.BASE_URL}/search?find_desc={business_name}&find_loc={business_location}&start={start}"

            driver = Drivers.seleniumbase_yelp_driver(Drivers)
            driver.get(search_url)

            wait_time = ReadConfig.get_yelp_driver_wait_time()

            wait = WebDriverWait(driver, wait_time)

            while not successfull_extraction:
                try:
                    all_results = wait.until(
                        EC.visibility_of_all_elements_located(
                            (By.CSS_SELECTOR, self.RESULT_LIST_ITEM_ELEMENT)
                        )
                    )
                except:
                    try:
                        # Check if there were any results
                        results_header = wait.until(
                            EC.visibility_of_all_elements_located(
                                (By.CSS_SELECTOR, self.HOMEPAGE_HEADER_ELEMENT)
                            )
                        )

                        if results_header[0].text.lower().startswith("no results") and (
                            start == 0
                        ):
                            status = False
                            data = []
                            error = "get_n_businesses_from_search_page: NO RESULTS FOR THIS BUSINESS"
                            break
                        else:
                            all_results = []

                    except:
                        try:
                            page_container = wait.until(
                                EC.visibility_of_all_elements_located(
                                    (By.CSS_SELECTOR, self.RESULTS_CONTAINER)
                                )
                            )

                            if page_container[0].text.lower().startswith("sorry"):
                                end_of_results = True
                                all_results = []
                        except:
                            all_results = []

                links = [
                    each_result.find_element(
                        By.CSS_SELECTOR, self.RESULT_TITLE_LINK_ELEMENT
                    ).get_attribute("href")
                    for each_result in all_results
                ]

                valid_results = [
                    result
                    for result in links
                    if result.startswith(f"{self.BASE_URL}/biz/")
                ]

                if valid_results:
                    all_extracted_business_profiles += valid_results
                    # Remove duplicated
                    all_extracted_business_profiles = list(
                        set(all_extracted_business_profiles)
                    )

                    if (
                        len(all_extracted_business_profiles)
                        >= number_of_businesses_to_extract
                    ):
                        status = True
                        data = all_extracted_business_profiles[
                            :number_of_businesses_to_extract
                        ]
                        error = "NONE"
                        successfull_extraction = True
                        break
                    else:
                        start += 10
                        search_url = f"{self.BASE_URL}/search?find_desc={business_name}&find_loc={business_location}&start={start}"
                        driver.get(search_url)

                else:
                    if end_of_results:
                        status = True
                        data = all_extracted_business_profiles[
                            :number_of_businesses_to_extract
                        ]
                        error = "get_n_businesses_from_search_page: All available business profiles scraped although less than specified"

                    else:
                        if no_profiles_extracted_rounds >= 3:
                            status = True
                            error = "get_n_businesses_from_search_page: No page results extracted after retrying 3 times. returned available extracted data"
                            if all_extracted_business_profiles:
                                data = all_extracted_business_profiles
                            else:
                                data = []
                            successfull_extraction = True
                            break

                        no_profiles_extracted_rounds += 1
                        driver.quit()

                        driver = Drivers.seleniumbase_yelp_driver(Drivers)
                        driver.get(search_url)
                        wait = WebDriverWait(driver, 10)

        except Exception as E:
            status = False
            data = False
            error = f"get_n_businesses_from_search_page: Exception -> {E}"

        finally:
            driver.quit()
        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_n_businesses_from_search_page_with_business_name(
        self,
        business_name: str,
        business_location: str,
        number_of_businesses_to_extract: int = 10,
    ) -> dict:
        """
        Creates a url that gets the required businesses from specified location,
        Starts a yelp-curated seleniumbase driver that is able to scrape yelp
        Perform pagination
        """
        try:
            if not (business_name and business_location):
                return {
                    "status": False,
                    "data": False,
                    "error": "provide both business location and business name",
                }

            all_extracted_business_profiles = []
            start = 0
            successfull_extraction = False
            end_of_results = False
            no_profiles_extracted_rounds = 0

            search_url = f"{self.BASE_URL}/search?find_desc={business_name}&find_loc={business_location}&start={start}"

            driver = Drivers.seleniumbase_yelp_driver(Drivers)
            driver.get(search_url)
            wait_time = ReadConfig.get_yelp_driver_wait_time()
            wait = WebDriverWait(driver, wait_time)

            while not successfull_extraction:
                try:
                    all_results = wait.until(
                        EC.visibility_of_all_elements_located(
                            (By.CSS_SELECTOR, self.RESULT_LIST_ITEM_ELEMENT)
                        )
                    )

                    # print(f'1. Successfully found num results: {len(all_results)}')
                except Exception as E:
                    # print(f'2. Exception: {E}')
                    try:
                        # Check if there were any results
                        results_header = wait.until(
                            EC.visibility_of_all_elements_located(
                                (By.CSS_SELECTOR, self.HOMEPAGE_HEADER_ELEMENT)
                            )
                        )

                        if results_header[0].text.lower().startswith("no results") and (
                            start == 0
                        ):
                            status = False
                            data = []
                            error = "get_n_businesses_from_search_page: NO RESULTS FOR THIS BUSINESS"
                            break
                        else:
                            all_results = []

                        # print(f'2.1. NO RESULTS')

                    except:
                        try:
                            page_container = wait.until(
                                EC.visibility_of_all_elements_located(
                                    (By.CSS_SELECTOR, self.RESULTS_CONTAINER)
                                )
                            )

                            if page_container[0].text.lower().startswith("sorry"):
                                end_of_results = True
                                all_results = []

                            # print(f'2.2 SORRY')
                        except:
                            all_results = []

                extracted_data = [
                    {
                        "business_name": each_result.find_element(
                            By.CSS_SELECTOR, self.RESULT_TITLE_LINK_ELEMENT
                        ).get_attribute("text"),
                        "listing_link": each_result.find_element(
                            By.CSS_SELECTOR, self.RESULT_TITLE_LINK_ELEMENT
                        ).get_attribute("href"),
                    }
                    for each_result in all_results
                ]

                # print(f'3. len extracted data: {len(extracted_data)}')

                valid_results = [
                    result
                    for result in extracted_data
                    if result.get("listing_link").startswith(f"{self.BASE_URL}/biz/")
                ]

                # print(f'4. Valid results: {len(valid_results)}')

                if valid_results:
                    all_extracted_business_profiles += valid_results
                    # Remove duplicated

                    if (
                        len(all_extracted_business_profiles)
                        >= number_of_businesses_to_extract
                    ):
                        status = True
                        data = all_extracted_business_profiles[
                            :number_of_businesses_to_extract
                        ]
                        error = "NONE"
                        successfull_extraction = True
                        # print(f'5. Valid results and extracted > specified')
                        break
                    else:
                        # if all_results < 10,there's no other page
                        if len(all_results) < 10:
                            status = True
                            data = all_extracted_business_profiles[
                                :number_of_businesses_to_extract
                            ]
                            error = "get_n_businesses_from_search_page: All available business profiles scraped although less than specified"
                            # print(f'6.1 Valid results and extracted < specified and all search results = {len(all_results)}. If less than 10, consider this page as last page')
                            break
                        else:
                            # print(f'6. Valid results and extracted < specified. Continue to next page')
                            start += 10
                            search_url = f"{self.BASE_URL}/search?find_desc={business_name}&find_loc={business_location}&start={start}"
                            driver.get(search_url)

                else:
                    if end_of_results:
                        # print(f'7. End of result')
                        status = True
                        data = all_extracted_business_profiles[
                            :number_of_businesses_to_extract
                        ]
                        error = "get_n_businesses_from_search_page: All available business profiles scraped although less than specified"

                    else:
                        # print(f'8. Not end of results. no_profiles_extracted_rounds: {no_profiles_extracted_rounds}')
                        if no_profiles_extracted_rounds >= 3:
                            status = True
                            error = "get_n_businesses_from_search_page: No page results extracted after retrying 3 times. returned available extracted data"
                            if all_extracted_business_profiles:
                                data = all_extracted_business_profiles
                            else:
                                data = []
                            successfull_extraction = True
                            break

                        no_profiles_extracted_rounds += 1
                        driver.quit()

                        driver = Drivers.seleniumbase_yelp_driver(Drivers)
                        driver.get(search_url)
                        wait = WebDriverWait(driver, 10)

        except Exception as E:
            status = False
            data = False
            error = f"get_n_businesses_from_search_page: Exception -> {E}"

        finally:
            driver.quit()
        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def extract_data_from_yelp_business_profile_url(
        self, yelp_business_profile_url, max_num_reviews: int = 10
    ):
        business_name = ""
        average_review = ""
        num_reviews = ""
        business_phone_number = ""
        business_website = ""
        business_address = ""
        business_user_reviews_data = []
        error = ""

        retries = 0
        extracted_data = False
        status = False

        while (not extracted_data) and (retries < 3):
            try:
                driver = Drivers.seleniumbase_yelp_driver(Drivers)
                driver.get(yelp_business_profile_url)
                wait_time = ReadConfig.get_yelp_driver_wait_time()
                wait = WebDriverWait(driver, wait_time)
                # wait = WebDriverWait(driver, 10)

                try:
                    Drivers.accept_yelp_cookies(Drivers, driver)

                except Exception as E:
                    pass

                try:
                    footer_element = wait.until(
                        EC.visibility_of_element_located(
                            (By.TAG_NAME, self.FOOTER_ELEMENT)
                        )
                    )
                    driver.execute_script(
                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                        footer_element,
                    )

                except:
                    pass

                time.sleep(2)

                try:
                    soup = BeautifulSoup(driver.page_source, "html.parser")

                    business_name = soup.select_one(self.BUSINESS_NAME).get_text()

                    header_review_section = soup.select_one(self.HEADER_REVIEW_SECTION)

                    if header_review_section:
                        reviews = header_review_section.get_text().split("(")

                        average_review, num_reviews = (
                            [
                                i.replace(")", "")
                                .replace("reviews", "")
                                .replace("review", "")
                                .strip()
                                for i in reviews
                            ]
                            if len(reviews) == 2
                            else ["", ""]
                        )
                    else:
                        average_review, num_reviews = ["", ""]
                    ### Website and_contact

                    website_and_contact_elements = [
                        element
                        for element in soup.select(self.WEBSITE_AND_PHONE_ELEMENT)
                        if (
                            element.select(self.BUSINESS_WEBSITE_IDENTIFIER_ELEMENT)
                            or element.select(self.BUSINESS_ADDRESS_IDENTIFIER_ELEMENT)
                            or element.select(self.BUSINESS_CONTACT_IDENTIFIER_ELEMENT)
                        )
                    ][-1].find_all("div", recursive=False)

                    if website_and_contact_elements:
                        website_element = [
                            element
                            for element in website_and_contact_elements
                            if element.select(self.BUSINESS_WEBSITE_IDENTIFIER_ELEMENT)
                        ]

                        try:
                            business_website = (
                                website_element[0].find("a").get("href")
                                if len(website_element) >= 1
                                else ""
                            )

                            business_website = unquote(
                                business_website.split("&")[0].split("?url=")[-1]
                            )

                        except:
                            try:
                                business_website = (
                                    website_element[0].find_all("p")[-1].text
                                    if len(website_element) >= 1
                                    else ""
                                )

                                business_website = (
                                    urlparse("https://" + business_website)
                                    if not business_website.startswith(
                                        ("http://", "https://")
                                    )
                                    else urlparse(business_website)
                                )
                            except:
                                business_website = ""

                        phone_number_element = [
                            element
                            for element in website_and_contact_elements
                            if element.select(self.BUSINESS_CONTACT_IDENTIFIER_ELEMENT)
                        ]
                        business_phone_number = (
                            phone_number_element[0].find_all("p")[-1].text
                            if len(phone_number_element) >= 1
                            else ""
                        )

                        address_element = [
                            element
                            for element in website_and_contact_elements
                            if element.select(self.BUSINESS_ADDRESS_IDENTIFIER_ELEMENT)
                        ]
                        business_address = (
                            address_element[0].find_all("p")[-1].text
                            if len(address_element) >= 1
                            else ""
                        )
                        business_address = (
                            business_address
                            if business_address.lower() != "view service area"
                            else ""
                        )
                    else:
                        business_website, business_phone_number, business_address = (
                            "",
                            "",
                            "",
                        )

                    if not business_address:
                        try:
                            business_address = soup.select_one(
                                self.ADDRESS_FROM_MAP_ELEMENT
                            ).text
                        except:
                            pass

                    # REVIEWS
                    extracted_reviews = False
                    start = 0
                    review_retries = 0
                    business_user_reviews_data = []

                    try:
                        num_reviews_ = int(num_reviews)
                        if max_num_reviews > num_reviews_:
                            max_num_reviews = num_reviews_

                    except:
                        extracted_reviews = True
                        max_num_reviews = 0

                    while (not extracted_reviews) and (review_retries < 3):
                        # print('review_loop')
                        try:
                            if start != 0:
                                try:
                                    next_review_page_button_element = wait.until(
                                        EC.visibility_of_element_located(
                                            (
                                                By.CSS_SELECTOR,
                                                self.NEXT_REVIEW_PAGE_BUTTON,
                                            )
                                        )
                                    )

                                    ActionChains(driver).move_to_element(
                                        next_review_page_button_element
                                    ).click().perform()
                                    time.sleep(1)
                                except:
                                    business_user_reviews_data = (
                                        business_user_reviews_data[:max_num_reviews]
                                    )
                                    extracted_reviews = True

                                    break
                                    # no next page
                                try:
                                    footer_element = wait.until(
                                        EC.visibility_of_element_located(
                                            (By.TAG_NAME, self.FOOTER_ELEMENT)
                                        )
                                    )
                                    driver.execute_script(
                                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                        footer_element,
                                    )
                                except:
                                    pass

                                time.sleep(1)

                                soup = BeautifulSoup(driver.page_source, "html.parser")

                            reviews_section = soup.select_one(self.REVIEWS_SECTION)
                            # driver.execute_script(
                            #     "window.scrollTo(0, document.body.scrollHeight);"
                            # )

                            user_reviews = reviews_section.find_all("li")[5:]

                            user_reviews_data = []
                            for each_review in user_reviews:
                                try:
                                    reviewer_name_element = each_review.select_one(
                                        self.REVIEW_NAME_ELEMENT
                                    )
                                    if reviewer_name_element:
                                        reviewer_name = reviewer_name_element.get_text()

                                    review_rating_element = each_review.select_one(
                                        self.REVIEW_RATING_ELEMENT
                                    )
                                    if review_rating_element:
                                        review_rating = review_rating_element.get(
                                            "aria-label"
                                        )[0]

                                    # REVIEW_DATE
                                    parent = review_rating_element
                                    for _ in range(4):
                                        parent = parent.find_parent("div")
                                    div_children = parent.find_all(
                                        "div", recursive=False
                                    )
                                    review_date_element = (
                                        div_children[1]
                                        if len(div_children) > 1
                                        else None
                                    )

                                    try:
                                        review_date = (
                                            review_date_element.text.lower().replace(
                                                "updated review", ""
                                            )
                                        )
                                        review_date = pd.to_datetime(
                                            review_date
                                        ).strftime("%d-%m-%Y")
                                    except:
                                        review_date = ""
                                    # REVIEW_TEXT
                                    review_text_element = each_review.select_one(
                                        self.REVIEW_TEXT
                                    )
                                    if review_text_element:
                                        review_text = review_text_element.get_text()

                                    ## BUSSINESS REPLY
                                    business_replied = (
                                        True
                                        if each_review.select(
                                            self.BUSINESS_REPLY_IDENTIFIER
                                        )
                                        else False
                                    )

                                    user_reviews_data.append(
                                        {
                                            "reviewer_name": reviewer_name,
                                            "review_rating": review_rating,
                                            "review_date": review_date,
                                            "review_text": review_text,
                                            "business_replied": business_replied,
                                        }
                                    )

                                except Exception as E:
                                    # print(E)
                                    pass

                            if user_reviews_data:
                                business_user_reviews_data += user_reviews_data
                                if len(business_user_reviews_data) >= max_num_reviews:
                                    business_user_reviews_data = (
                                        business_user_reviews_data[:max_num_reviews]
                                    )
                                    extracted_reviews = True
                                    break
                                else:
                                    start += 10
                            else:
                                # print('Entered review else')
                                user_reviews_data += 1

                        except Exception as E:
                            error = f"extract_data_from_yelp_business_profile_url: Exception -> {E}"
                            review_retries += 1
                    # print('bottom')

                    extracted_data = True
                    status = True
                    error = "NONE"

                    try:
                        driver.quit()
                    except:
                        pass

                    break
                except:
                    try:
                        driver.quit()
                    except:
                        pass
                    retries += 1

            except Exception as E:
                status = False
                error = f"extract_data_from_yelp_business_profile_url: Exception -> {E}"
                retries += 1

            finally:
                try:
                    driver.quit()
                except:
                    pass

        business_data = {
            "yelp_url": yelp_business_profile_url,
            "business_name": business_name,
            "average_review": average_review,
            "num_reviews": num_reviews,
            "business_phone_number": business_phone_number,
            "business_website": business_website,
            "business_address": business_address,
            "user_reviews": business_user_reviews_data,
        }

        return_data = {"status": status, "data": business_data, "error": error}

        return return_data

    def get_yelp_listing_profile_data_from_business_data(
        cls,
        phone_number: str = "",
        business_name: str = "",
        business_location: str = "",
        business_website: str = "",
    ):
        """
        Searches for business given phone number, business_name and location, and website
        One can search using:
        phone number only(best match)
        business name and location(mid match)
        business name only (least accurate match)

        Args:
            phone_number(str): business phone number (best match finder)
            business_name(str): business name(least match finder)
            business_location(str): business location
            business_website(str): business website url(second best match)

        Returns:
            return dict with status, data(a dict with listing data if found) and error
        """
        try:
            found_business_listing = False

            if not business_location:
                business_location = "United States of America"

            # Get the number max of businesses to extract from result page
            number_of_businesses_to_extract = (
                ReadConfig.get_yelp_num_pages_to_search_listing() * 10
            )

            status, result_page_data, error = (
                cls.get_n_businesses_from_search_page_with_business_name(
                    business_name=business_name,
                    business_location=business_location,
                    number_of_businesses_to_extract=number_of_businesses_to_extract,
                ).values()
            )
            # print('Extracted businesses from result page. ')

            # For each business, check if name matches.
            # If so, go to the listing on yelp, and assert it is the business by matching website link or phone number
            if status and result_page_data:
                # each_business = result_page_data[0]
                for each_business in result_page_data:
                    if (
                        each_business.get("business_name").lower()
                        == business_name.lower()
                    ):
                        # print('Found a match. Going to the listing and confirming the website')
                        extract_status, business_data, error = (
                            cls.extract_data_from_yelp_business_profile_url(
                                yelp_business_profile_url=each_business.get(
                                    "listing_link"
                                ),
                                max_num_reviews=0,
                            ).values()
                        )
                        if extract_status:
                            # Further confirmation by matching phone number, or url
                            # print("Data extracted. Confirming match")
                            try:
                                extracted_business_website_domain = tldextract.extract(
                                    business_data.get("business_website")
                                ).top_domain_under_public_suffix
                            except:
                                extracted_business_website_domain = ""

                            try:
                                nap_website_domain = tldextract.extract(
                                    business_website
                                ).top_domain_under_public_suffix
                            except:
                                nap_website_domain = ""

                            try:
                                nap_phone = phonenumbers.format_number(
                                    phonenumbers.parse(phone_number, "US"),
                                    PhoneNumberFormat.E164,
                                )
                            except:
                                nap_phone = ""

                            try:
                                extracted_phone_number = phonenumbers.format_number(
                                    phonenumbers.parse(
                                        business_data.get("business_phone_number"), "US"
                                    ),
                                    PhoneNumberFormat.E164,
                                )
                            except:
                                extracted_phone_number = ""

                            # print("Comparing....")
                            if (
                                extracted_business_website_domain == nap_website_domain
                            ) or (nap_phone == extracted_phone_number):
                                # print("Founf match")
                                found_business_listing = True
                                listing_data = each_business
                                break

            if found_business_listing:
                # print('Business profile on yelp found! Exiting...')
                data = listing_data
                status = True
                error = "NONE"

            else:
                # print('Business profile not found on Yelp')
                status = False
                error = "NO LISTING FOUND"
                data = {}

        except Exception as E:
            status = False
            data = {}
            error = f"get_yelp_listing_profile_data_from_business_data: Exception Error occurred: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data


class Citations:
    """ 
    Utilize all classes above to extract citations data

    """

    def get_business_nap_data_from_citation_sites_using_citation_guide_data(
        cls, citation_guide_data, logger
    ):
        """
        Uses available citations data to get official business name, address, website and phone number.

        First, uses citation guide data to get listing NAP data from google business
        If not available in google business, uses Yellowpages, and finally bbb
        """
        try:
            # Create objects for the citations crawler to get NAP DATA
            yellowpages = YellowPagesScrapper()
            google_business = GoogleBusinessProfile()
            bbb = BBBScraaper()

            if logger:
                logger.info(
                    "Using google business profiles to check for a business that matches provided citation guide data"
                )
            status, data, error = (
                google_business.get_listing_profile_from_citations_guide_data(
                    citation_guide_data=citation_guide_data, logger=logger
                ).values()
            )
            if not status:
                if logger:
                    logger.info("No business found using google business profile.")

                if logger:
                    logger.info("Using yellowpages to find NAP data")
                status, data, error = (
                    yellowpages.yellowpages_get_listing_profile_data_from_citation_guide_data(
                        citation_guide_data=citation_guide_data
                    ).values()
                )
                if not status:
                    if logger:
                        logger.info(
                            "No business found using yellowpages or google. Use bbb"
                        )
                    status, data, error = (
                        bbb.bbb_get_listing_profile_data_from_citation_guide_data(
                            citation_guide_data=citation_guide_data
                        ).values()
                    )
                    if not status:
                        if logger:
                            logger.error(
                                "No listing profile found for this business on bbb, google business or yellowpages. No match found"
                            )
                        nap_data = {}
                        status = False
                        error = "No business found using all available citations. No NAP data for this business"

                    else:
                        if logger:
                            logger.info(
                                "Matching business found in bbb. Extracting NAP data"
                            )
                        nap_data = {
                            "business_name": data.get("business_name"),
                            "business_website": data.get("business_website"),
                            "business_phone_number": data.get("business_phone_number"),
                            "business_address": data.get("business_address"),
                        }
                        status = True
                        error = "NONE"
                else:
                    if logger:
                        logger.info(
                            "Matching business found on Yellowpages. Extracting NAP data"
                        )
                    nap_data = {
                        "business_name": data.get("business_name"),
                        "business_website": data.get("business_website"),
                        "business_phone_number": data.get("phone_number"),
                        "business_address": data.get("location"),
                    }
                    status = True
                    error = "NONE"

            else:
                if logger:
                    logger.info(
                        "Matching business found on google business profiles. Extracting NAP data"
                    )
                nap_data = {
                    "business_name": data.get("place_name"),
                    "business_website": data.get("place_website"),
                    "business_phone_number": data.get("place_phone_number"),
                    "business_address": data.get("place_address"),
                }
                status = True
                error = "NONE"

        except Exception as E:
            if logger:
                logger.error(
                    f"Error while getting NAP data for this business from citation sites: {E}"
                )
            status = False
            nap_data = {}
            error = f"get_business_nap_data_from_citation_sites_using_citation_guide_data: Exception: -> {E}"

        return_data = {"status": status, "data": nap_data, "error": error}
        return return_data

    def extract_citation_listing_urls_using_nap_data(cls, nap_data, logger):
        """
        Uses Name Address Phone number data to get listing url for all available citation sites
        """
        try:
            ## Output_data
            listing_urls = {
                "google_business_profile": "",
                "yellow_pages": "",
                "bbb": "",
                "yelp": "",
            }

            # Create objects for the citations crawler to get NAP DATA
            yellowpages = YellowPagesScrapper()
            google_business = GoogleBusinessProfile()
            bbb = BBBScraaper()
            yelp = YelpScrapper()

            # Extract NAP DATA

            business_name = nap_data.get("business_name")
            business_website = nap_data.get("business_website")
            business_phone_number = nap_data.get("business_phone_number")
            business_address = nap_data.get("business_address")

            if logger:
                logger.info(
                    "Searching for matching google business profile listing link using NAP data"
                )
            try:
                if business_phone_number:
                    if logger:
                        logger.info(
                            "Using phone number to search for matching google business profile with this number"
                        )
                    google_business_status, google_business_data, error = (
                        google_business.get_listing_data_using_website_or_phone_number(
                            phone_number=business_phone_number
                        ).values()
                    )
                    if google_business_status:
                        if logger:
                            logger.info(
                                "Successfully found a Google business profile with this number. Getting the url for this profile"
                            )
                        listing_url = google_business_data.get("place_url")
                        listing_urls["google_business_profile"] = listing_url
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error occurred when using phone number to check for matching google business profile with this number || Error : {E}"
                    )
                google_business_status, google_business_data, error = (
                    False,
                    {},
                    "Exception",
                )

            try:
                if business_website and (not google_business_status):
                    if logger:
                        logger.info(
                            "NO google business profile with this number exists. Using business website and name combination"
                        )
                        # unsuccessfull using phone number. Use website
                    google_business_status, google_business_data, error = (
                        google_business.get_listing_data_using_website_or_phone_number(
                            website=business_website,
                            business_name=business_name,
                            business_name_and_address=business_name
                            + " in "
                            + business_address,
                        ).values()
                    )
                    if google_business_status:
                        if logger:
                            logger.info(
                                "Sucessfully found a google business profile with the website url. Getting the url for this profile"
                            )
                        # Successfully got url using website
                        listing_url = google_business_data.get("place_url")
                        listing_urls["google_business_profile"] = listing_url
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using business website link to check for matching google business profile || Error : {E}"
                    )

                google_business_status, google_business_data, error = (
                    False,
                    {},
                    "Exception",
                )

            try:
                if (not google_business_status) and (
                    business_name and business_address
                ):
                    if logger:
                        logger.info(
                            "No google business profile listing found using website url. Using name and address combo instead"
                        )

                    # Still unable to find match. use business name and address
                    google_business_status, google_business_data, error = (
                        google_business.get_listing_data_using_website_or_phone_number(
                            business_name_and_address=business_name
                            + " in "
                            + business_address
                        ).values()
                    )
                    if google_business_status:
                        # Successfully got url using name and address
                        if logger:
                            logger.info(
                                "Successfully extracted google business profile listing url using the business name and address."
                            )
                        listing_url = google_business_data.get("place_url")
                        listing_urls["google_business_profile"] = listing_url
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using business name and address combo to check for matching google business profile || Error : {E}"
                    )

                google_business_status, google_business_data, error = (
                    False,
                    {},
                    "Exception",
                )

            try:
                if (not google_business_status) and business_name:
                    if logger:
                        logger.info(
                            "No business profile found using business phone number, website url, and business name and location combi. Using business name only"
                        )
                    google_business_status, google_business_data, error = (
                        google_business.get_listing_data_using_website_or_phone_number(
                            website=business_website,
                            phone_number=business_phone_number,
                            business_name=business_name,
                            business_name_and_address=business_name
                            + " in "
                            + business_address,
                        ).values()
                    )
                    if google_business_status:
                        if logger:
                            logger.info(
                                "Successfully found a matching profile using business name only"
                            )
                        listing_url = google_business_data.get("place_url")
                        listing_urls["google_business_profile"] = listing_url
                    else:
                        if logger:
                            logger.error(
                                "NO matching profile using business name only. NO GOOGLE BUSINESS PROFILE FOR THIS BUSINESS"
                            )

            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using business name only to check for matching google business profile || Error : {E}"
                    )

                google_business_status, google_business_data, error = (
                    False,
                    {},
                    "Exception",
                )

            # EXTRACT YELLOWPAGES LISTING URL

            if logger:
                logger.info("Searching for Yellowpages business profile")
            try:
                if business_phone_number:
                    if logger:
                        logger.info(
                            "Using phone number to search for Yellowpages business profile"
                        )
                    yellowpages_status, yellowpages_data, yellowpages_error = (
                        yellowpages.get_listing_profile_data_from_business_data(
                            phone_number=business_phone_number,
                            business_location=business_address,
                        ).values()
                    )

                    # business_phone_number = '(323) 934-3341'
                    # business_address = '5901 W Olympic Blvd, Los Angeles, CA 90036'

                    if yellowpages_status:
                        if logger:
                            logger.info(
                                "Yellowpages business profile found using phone number"
                            )
                        yp_listing_url = yellowpages_data.get(
                            "yellowpages_listing_link"
                        )
                        listing_urls["yellow_pages"] = yp_listing_url
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using phone number to check for matching Yellowpages profile || Error : {E}"
                    )

                yellowpages_status, yellowpages_data, yellowpages_error = (
                    False,
                    {},
                    "Exception",
                )

            try:
                if business_website and (not yellowpages_status):
                    if logger:
                        logger.info(
                            "No Yellowpages profile found using phone number. Using business name and website url"
                        )
                    yellowpages_status, yellowpages_data, yellowpages_error = (
                        yellowpages.get_listing_profile_data_from_business_data(
                            business_name=business_name,
                            business_location=business_address,
                            business_website=business_website,
                        ).values()
                    )
                    if yellowpages_status:
                        if logger:
                            logger.info(
                                "Yellowpages business profile SUCCESSFULLY found using business name and website url"
                            )
                        yp_listing_url = yellowpages_data.get(
                            "yellowpages_listing_link"
                        )
                        listing_urls["yellow_pages"] = yp_listing_url
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using business name and website url to check for matching Yellowpages profile || Error : {E}"
                    )

                yellowpages_status, yellowpages_data, yellowpages_error = (
                    False,
                    {},
                    "Exception",
                )

            try:
                if business_address and (not yellowpages_status):
                    if logger:
                        logger.info(
                            "No Yellowpages profile found using name and website url. Using business name and address"
                        )
                    yellowpages_status, yellowpages_data, yellowpages_error = (
                        yellowpages.get_listing_profile_data_from_business_data(
                            business_name=business_name,
                            business_location=business_address,
                        ).values()
                    )
                    if yellowpages_status:
                        if logger:
                            logger.info(
                                "Yellowpages profile SUCCESSFULLY found using name and address."
                            )
                        yp_listing_url = yellowpages_data.get(
                            "yellowpages_listing_link"
                        )
                        listing_urls["yellow_pages"] = yp_listing_url

                    else:
                        if logger:
                            logger.error(
                                "NO Yellowpages profile found using name and address. NO YELLOWPAGES PROFLE FOR THIS BUSINESS"
                            )
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using business address to check for matching Yellowpages profile || Error : {E}"
                    )

                yellowpages_status, yellowpages_data, yellowpages_error = (
                    False,
                    {},
                    "Exception",
                )

            # BBB
            try:
                if business_phone_number:
                    if logger:
                        logger.info(
                            "Using phone number to search for BBB bsuiness profile."
                        )
                    bbb_status, bbb_data, bbb_error = (
                        bbb.get_listing_profile_data_from_business_data(
                            phone_number=business_phone_number,
                        ).values()
                    )
                    if bbb_status:
                        if logger:
                            logger.info(
                                "Successfully found BBB bsuiness profile using phone number."
                            )
                        bbb_listing_url = bbb_data.get("bbb_listing_link")
                        listing_urls["bbb"] = bbb_listing_url
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using phone number to check for matching bbb profile || Error : {E}"
                    )

                bbb_status, bbb_data, bbb_error = False, {}, "Exception"

            try:
                if (business_name and business_address) and (not bbb_status):
                    if logger:
                        logger.info(
                            "Using business name and address to search for BBB bsuiness profile."
                        )
                    bbb_status, bbb_data, bbb_error = (
                        bbb.get_listing_profile_data_from_business_data(
                            business_name=business_name,
                            business_website=business_website,
                        ).values()
                    )
                    if bbb_status:
                        if logger:
                            logger.info(
                                "Successfully found BBB bsuiness profile using name and address."
                            )
                        bbb_listing_url = bbb_data.get("bbb_listing_link")
                        listing_urls["bbb"] = bbb_listing_url
                    else:
                        if logger:
                            logger.error(
                                "NO BBB BUSINESS PROFILE FOUND FOR THIS BUSINESS."
                            )
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using business name and address to check for matching bbb profile || Error : {E}"
                    )

                bbb_status, bbb_data, bbb_error = False, {}, "Exception"

            ###
            # YELP
            try:
                if logger:
                    logger.info("Using NAP data to search for Yelp bsuiness profile.")
                yelp_status, yelp_data, yelp_error = (
                    yelp.get_yelp_listing_profile_data_from_business_data(
                        phone_number=business_phone_number,
                        business_name=business_name,
                        business_location=business_address,
                        business_website=business_website,
                    )
                ).values()
                if yelp_status:
                    yelp_listing_url = yelp_data.get("listing_link")
                    listing_urls["yelp"] = yelp_listing_url
                else:
                    if logger:
                        logger.error(
                            "NO YELP BUSINESS PROFILE FOUND FOR THIS BUSINESS."
                        )
            except Exception as E:
                if logger:
                    logger.error(
                        f"Exception error when using NAP data to check for matching yelp profile || Error : {E}"
                    )

                yelp_status, yelp_data, yelp_error = False, {}, "Exception"

            #####
            status = True
            error = "NONE"

        except Exception as E:
            if logger:
                logger.error(
                    f"Unexpected error occurred when extracting citation links url using NAP data || {E}."
                )
            status = False
            error = f"extract_citation_listing_urls_using_nap_data: Exception: -> {E}"

        return_data = {"status": status, "data": listing_urls, "error": error}
        return return_data

    def get_citations_listing_links_from_citations_guide_data(
        cls, citations_guide_data, logger,business_domain
    ) -> dict:
        """
        First, check if this business scanned for citation links before(not first crawl). 
        Tf listing links are present in db, return the listing links from the database data. Dont re-invent the wheel. Dont waste time
        Use citations guide data to get NAP data, then use this data to get business listing from google business, YellowPages, Yelp, and bbb
        """
        try:
            data = {
                "google_business_profile": "",
                "yellow_pages": "",
                "bbb": "",
                "yelp": "",
            }
            # Get listing links

            status, db_data = DatabaseInserter().get_citations_listing_urls_from_db(domain=business_domain)
            if status:
                if logger:
                    logger.info(
                        "Successfully found citations data for this website in the database. Using this to get citations data"
                    )
                return_data = {"status": True, "data": db_data, "error": 'NONE'}
                return return_data

            else:
                if logger:
                    logger.error(
                        "No citations listing urls for this website in the database. Resuming search using citations guide data"
                    )


            # No citation data from db. use citations guide data to get Name, Address, Phone number, website link from google business, yellowpages, or bbb. This data will be used as the standard data to search on all other citation websites
            if logger:
                logger.info(
                    "Using extracted citations guide data to get Name, Address and phone number for this business"
                )
            nap_status, nap_data, nap_error = (
                cls.get_business_nap_data_from_citation_sites_using_citation_guide_data(
                    citation_guide_data=citations_guide_data, logger=logger
                ).values()
            )
            if nap_status:
                if logger:
                    logger.info(
                        "NAP data extracted successfully. Searching for citation links for this business for all citation sites using the extracted standard NAP data"
                    )
                (
                    listing_profiles_status,
                    listing_profiles_data,
                    listing_profiles_error,
                ) = cls.extract_citation_listing_urls_using_nap_data(
                    nap_data=nap_data, logger=logger
                ).values()
                if listing_profiles_status:
                    status = True
                    data = listing_profiles_data
                    error = "NONE"
                else:
                    status = False
                    error = listing_profiles_error
            else:
                status = False
                error = nap_error

        except Exception as E:
            if logger:
                logger.error(
                    f"Error occurred when extracting citatin links using NAP data || {E}."
                )

            status = False
            data = {
                "google_business_profile": "",
                "yellow_pages": "",
                "bbb": "",
                "yelp": "",
            }
            error = f"get_citations_listing_links_from_citations_guide_data: Exception: -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def get_citations_data_using_listing_links_data(cls, listing_links: dict, logger):
        """
        Parses listing link dictionary and gets citations data from all available listings in the input dictionary
        Args:
            listing_links(dict): A dictionary with listing url for each citation site
        returns:
            status(bool): True if successfull extraction else False
            data(dict): the extracted data for each listing
            error(str): details of the error that occurred else False

        """
        try:
            data = {
                "google_business_profile": "",
                "yellow_pages": "",
                "bbb": "",
                "yelp": "",
            }

            google_business_profile = GoogleBusinessProfile()
            yelp = YelpScrapper()
            bbb = BBBScraaper()
            yellow_pages = YellowPagesScrapper()

            # Remove blank items
            if logger:
                logger.info("Getting citation data using citation links.")

            extractor_functions = {
                "google_business_profile": google_business_profile.extract_data_using_listing_url,
                "yelp": yelp.extract_data_from_yelp_business_profile_url,
                "bbb": bbb.get_data_from_bbb_business_using_link,
                "yellow_pages": yellow_pages.get_data_from_yellopages_business_using_link,
            }

            valid_listing_links = {
                listing_key: listing_links[listing_key]
                for listing_key in listing_links.keys()
                if listing_links[listing_key]
            }
            # output_data = {}
            for listing in valid_listing_links.keys():
                if logger:
                    logger.info(f"Extracting citation data for {listing}.")

                listing_link = valid_listing_links[listing]
                status, extracted_data, error = extractor_functions.get(listing)(
                    listing_link
                ).values()
                if status:
                    if logger:
                        logger.info(
                            f"Successfully extracted citation data for {listing}."
                        )
                    data[listing] = extracted_data
                else:
                    if logger:
                        logger.error(
                            f"Unable to extract citation data for {listing}. || {error}"
                        )

            status = True
            error = "NONE"

        except Exception as E:
            status = False
            error = f"get_citations_data_using_listing_links_data: Exception: -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def get_citations_data_using_citations_guide_data(
        cls, citations_data_guide, logger, business_domain
    ):
        """

        Receives citations_data_guide, logger and the business domain parses it to get NAP, uses nap to get listing links, and uses the listing links to get the data.
        """
        try:
            if logger:
                logger.info("Getting citations listing links for this business")
            status, listing_links, error = (
                cls.get_citations_listing_links_from_citations_guide_data(
                    citations_data_guide, logger=logger, business_domain=business_domain
                ).values()
            )

            if logger:
                logger.info(
                    "Getting citations data using extracted listing links for this business"
                )
            status, data, error = cls.get_citations_data_using_listing_links_data(
                listing_links=listing_links, logger=logger
            ).values()

            if logger:
                logger.info("COMPLETED CITATION DATA EXTRACTION")

        except Exception as E:
            if logger:
                logger.error(f"Error getting citations data for this business: {E}")
            status = False
            error = f"get_citations_data_using_citations_guide_data: Exception: -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

