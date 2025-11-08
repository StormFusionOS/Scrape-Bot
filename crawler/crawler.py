import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import time
from datetime import datetime, timedelta
import hashlib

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


import difflib
import re
from typing import Union, List, Dict

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed


from url_normalize import url_normalize
from urllib.parse import urlparse, urljoin, quote, unquote

import urllib
import tldextract

import pandas as pd

import json

from io import StringIO
import xml.etree.ElementTree as ET
import copy


from drivers.drivers import Drivers
from custom_logging.custom_logging import CustomLog
from config.read_properties import ReadConfig
from page_auditor.page_auditor import PageAuditor
from citations.citations import Citations
from database.database import DatabaseInserter


class CrawlerFuncs:

    def __init__(self, url=None):
        self.url = url

    def extract_sitemap_data_using_curl_requests_and_xml_url(
        self, xml_url: str
    ) -> dict:
        """
        Receives an xml file url and extracts the xml data into a dataframe
        Args:
            xml_url(string): the url with the sitemap data
        Returns:
            dict:
                status (bool): True if successfully extracted else False if an error occured
                data (pd.DataFrame): a dataframe with the extracted sitemap xml data
                error (str): The type of error that occured
        """
        try:
            response = Drivers.curl_requests(xml_url)
            if response.status_code == 200:
                data = StringIO(response.text)
                sitemap_df = pd.read_xml(data).fillna("")

                return_data = {"status": True, "data": sitemap_df, "error": "NONE"}
            else:
                return_data = {
                    "status": False,
                    "data": False,
                    "error": f"extract_sitemap_data_using_curl_requests_and_xml_url: status_code({response.status_code}) NOT 200",
                }

        except Exception as E:
            return_data = {
                "status": False,
                "data": False,
                "error": "extract_sitemap_data_using_curl_requests_and_xml_url: {E}",
            }

        return return_data

    def extract_sitemap_data_if_nested_or_not_using_curl_requests_and_xml_url_list(
        self, xml_urls_list: list
    ) -> dict:
        """
        Receives an xml file url and extracts the xml data, whether nested or not, into a dataframe
        Args:
            xml_urls_list(list): a list with the urls for the sitemap data
        Returns:
            dict:
                status (bool): True if successfully extracted else False if an error occured
                data (pd.DataFrame): a dataframe with the extracted sitemap xml data
                error (str): The type of error that occured
        """
        try:
            sitemap_df = pd.DataFrame()
            for xml_url in xml_urls_list:
                try:
                    status, df, error = (
                        self.extract_sitemap_data_using_curl_requests_and_xml_url(
                            xml_url=xml_url
                        ).values()
                    )
                    if status:
                        if df.iloc[0, 0].endswith(".xml"):
                            # Nested sitemap structure. Exract from all
                            for i in range(len(df)):
                                try:
                                    sitemap_url = df.iloc[i, 0]
                                    response, df_, error_ = (
                                        self.extract_sitemap_data_using_curl_requests_and_xml_url(
                                            xml_url=sitemap_url
                                        ).values()
                                    )
                                    if response:
                                        sitemap_df = pd.concat(
                                            [sitemap_df, df_]
                                        ).fillna("")
                                except:
                                    pass
                        else:
                            # sitemap endpoint has no nested xml files.
                            sitemap_df = pd.concat([sitemap_df, df]).fillna("")
                            # sitemap_df = df.fillna("")

                        sitemap_df.reset_index(drop=True, inplace=True)
                        status = True

                    else:
                        # Unable to extract
                        # sitemap_df = False
                        status = False
                except:
                    pass

            if len(sitemap_df) > 0:
                sitemap_df.fillna("").reset_index(drop=True, inplace=True)
                status = True
                error = "NONE"
            else:
                # Unable to extract
                sitemap_df = False
                status = False
                error = "extract_sitemap_data_if_nested_or_not_using_curl_requests_and_xml_url_list: NO DATA AVAILABLE FROM PROVIDED SITEMAP URL"
        except Exception as E:
            sitemap_df = False
            status = False
            error = f"extract_sitemap_data_if_nested_or_not_using_curl_requests_and_xml_url_list: {E}"

        # return 'GAGAGG'
        return_data = {"status": status, "data": sitemap_df, "error": error}

        return return_data

    def get_sitemap_from_normal_sitemap_endpoint(self):
        """
        Extracts xml data from the normal /sitemap.xml endpoint
        Args:
            None
        Returns:
            dict:
                status (bool): True if successfully extracted else False if an error occured
                data (pd.DataFrame): a dataframe with the extracted sitemap xml data
                error (str): The error found, else NONE
        """
        sitemap_endpoint = "/sitemap.xml"
        sitemap_url = urljoin(self.url, sitemap_endpoint)
        try:
            # response = Drivers.curl_requests(sitemap_url)
            status, df, error = (
                self.extract_sitemap_data_using_curl_requests_and_xml_url(
                    xml_url=sitemap_url
                ).values()
            )
            if status:
                if df.iloc[0, 0].endswith(".xml"):
                    # Nested sitemap structure. Exract from all
                    sitemap_df = pd.DataFrame()
                    for i in range(len(df)):
                        try:
                            sitemap_url = df.iloc[i, 0]
                            response, df_, error_ = (
                                self.extract_sitemap_data_using_curl_requests_and_xml_url(
                                    xml_url=sitemap_url
                                ).values()
                            )
                            if response:
                                sitemap_df = pd.concat([sitemap_df, df_]).fillna("")
                        except:
                            pass
                else:
                    # sitemap endpoint has no nested xml files.
                    sitemap_df = df.fillna("")

                sitemap_df.reset_index(drop=True, inplace=True)
                status = True

            else:
                # Unable to extract
                sitemap_df = False
                status = False

        except Exception as E:
            sitemap_df = False
            status = False
            error = f"get_sitemap_from_normal_sitemap_endpoint {E}"

        return {"status": status, "data": sitemap_df, "error": error}

    def get_and_parse_robots_txt_file(self):
        """
        Parse a robots.txt file and check crawl permissions.
        """
        robots_endpoint = "/robots.txt"
        robots_url = urljoin(self.url, robots_endpoint)
        response = Drivers.curl_requests(robots_url)
        try:
            if response.status_code != 200:
                status = False
                data = False
                error = f"get_and_parse_robots_txt_file: status_code NOT 200: {response.status_code}"
            else:
                raw_robots_txt = response.text
                lines = response.text.splitlines()
                result = {}
                current_agent = None

                for line in lines:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue  # skip comments and blanks

                    key, _, value = line.partition(":")
                    key, value = key.strip().lower(), value.strip()

                    if key == "user-agent":
                        current_agent = value
                        result.setdefault(
                            current_agent,
                            {"allow": [], "disallow": [], "crawl-delay": None},
                        )
                    elif key in ("allow", "disallow") and current_agent:
                        result[current_agent][key].append(value)
                    elif key == "crawl-delay" and current_agent:
                        result[current_agent]["crawl-delay"] = value
                    elif key == "sitemap":
                        result.setdefault("sitemaps", []).append(value)

                status = True
                data = {"raw_robots_txt": raw_robots_txt, "formatted_result": result}
                error = "NONE"
        except Exception as E:
            status = False
            data = False
            error = f"parse_robots_txt_file: {E}"

        return {"status": status, "data": data, "error": error}

    def get_sitemap_from_robots_file(self):
        """
        Parses the robots.txt file and checks if there's a sitemap url, then extracts the data from there
        """

        status, data, error = self.get_and_parse_robots_txt_file().values()
        if not status:
            sitemap_df = False
            status = False

        else:
            try:
                if "sitemaps" in data.keys():
                    sitemap_url = data["sitemaps"][0]
                    status, sitemap_df, error = (
                        self.extract_sitemap_data_if_nested_or_not_using_curl_requests_and_xml_url(
                            sitemap_url
                        ).values()
                    )
                else:
                    status = False
                    sitemap_df = False
                    error = "get_sitemap_from_robots_file: NO SITEMAP URL IN ROBOTS.TXT"

            except Exception as E:
                sitemap_df = False
                status = False
                error = f"get_sitemap_from_robots_file: {E}"

        return_data = {"status": status, "data": sitemap_df, "error": error}

        return return_data

    def parse_feed_xml(self, response_content: bytes):
        """
        Parses response content for rss/feed data
        Args:
            response_content(bytes): the response.content bytes data with the xml data
        Returns:
            dict(status, data, error)
                status(bool): True if the parsing was successfull else False
                data(pd.DataFrame): The data extracted and stored in a dataframe
                error(str) The details of the error if an error occured
        """

        try:
            root = ET.fromstring(response_content)

            ns = {
                "content": "http://purl.org/rss/1.0/modules/content/",
                "atom": "http://www.w3.org/2005/Atom",
                "dc": "http://purl.org/dc/elements/1.1/",
            }

            namespace = ""
            if "}" in root.tag:
                namespace = root.tag.split("}")[0] + "}"

            # Extract items (works for both RSS and Atom)
            items = []
            for item in root.findall(f".//{namespace}item") or root.findall(
                f".//{namespace}entry"
            ):
                data = {
                    "title": item.findtext(f"{namespace}title", default="").strip(),
                    "link": item.findtext(f"{namespace}link", default="").strip(),
                    "description": item.findtext(
                        f"{namespace}description", default=""
                    ).strip(),
                    "pubDate": item.findtext(f"{namespace}pubDate", default="").strip(),
                    "updated": item.findtext(f"{namespace}updated", default="").strip(),
                    "content": item.findtext(
                        f"content:encoded", default="", namespaces=ns
                    ).strip(),
                }
                items.append(data)

            # Convert to DataFrame
            status = True
            # data = pd.DataFrame(items)
            data = items
            error = "NONE"

        except Exception as E:
            status = False
            data = False
            error = f"parse_feed_xml: {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_feed_data_using_curl_requests_and_feed_url(self, feed_url: str) -> dict:
        """
        Extracts feed data from the provided feed url
        Args:
            feed_url (str): the url with the feed data
        Returns:
            dict(status, data, error)
                status(bool): True if the extraction was successfull else False
                data(pd.DataFrame): The data extracted and stored in a dataframe
                error(str) The details of the error if an error occured
        """
        try:
            response = Drivers.curl_requests(feed_url)
            if response.status_code == 200:
                response_content = response.content
                status, data, error = self.parse_feed_xml(
                    response_content=response_content
                ).values()

            else:
                status = False
                data = False
                error = f"get_feed_data_using_curl_requests_and_feed_url: status_code({response.status_code}) NOT 200"

        except Exception as E:
            status = False
            data = False
            error = f"get_feed_data_using_curl_requests_and_feed_url: {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_href_from_selenium_webElement(self, element) -> str:
        """
        Extracts href attribute from provided element and returns the link, or empty str if no href
        Args:
            element -> a webelement from selenium or seleniumbase
        Returns:
            href(str) - > extracted href link, else blank string('')
        """
        try:
            href = element.get_attribute("href")

        except:
            href = ""

        return href

    def extract_href_from_soup(self, element_tag):
        """
        Extracts href attribute from provided element tag and returns the link, or empty str if no href
        Args:
            element -> a webelement from bs4
        Returns:
            href(str) - > extracted href link, else blank string('')
        """
        try:
            href = element_tag.get("href")
        except:
            href = ""

        return href

    def get_feed_url_from_page_source(self):
        """
        Gets the feed url from page source by checking any link tag with type = 'application/rss+xml'
        Args:
            None
        Returns:
            dict(status, data, error)
                status(bool): True if the feed_url was extracted successfull else False
                data(list): a list with all the feed links
                error(str): The details of the error if an error occured
        """
        # Try with requests
        try:
            RSS_LINK_ELEMENT = "link[type='application/rss+xml']"
            response = Drivers.curl_requests(self.url)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                rss_links = [
                    self.extract_href_from_soup(element)
                    for element in soup.select(RSS_LINK_ELEMENT)
                ]
                rss_links = [x for x in rss_links if x]

                if rss_links:
                    status = True
                    data = rss_links
                    error = "NONE"
                else:
                    status = False
                    data = False
                    error = "get_feed_url_from_page_source: NO RSS LINKS IN PAGE SOURCE"
            else:
                status = False
                data = False
                error = f"get_feed_url_from_page_source: status_code({response.status_code}) not 200"

        except Exception as E:
            status = False
            data = False
            error = f"get_feed_url_from_page_source: Exception -> {E}"

        if not status:
            try:
                RSS_LINK_ELEMENT = (
                    By.CSS_SELECTOR,
                    'link[type = "application/rss+xml"]',
                )
                driver = Drivers.seleniumbase_uc_driver()
                driver.get(self.url)

                try:
                    elements = WebDriverWait(driver, self.driver_wait_time).until(
                        EC.presence_of_all_elements_located(RSS_LINK_ELEMENT)
                    )
                except:
                    elements = []

                rss_links = [
                    self.extract_href_from_selenium_webElement(element)
                    for element in elements
                ]
                rss_links = [x for x in rss_links if x]

                # driver.close()
                if rss_links:
                    data = rss_links
                    status = True
                    error = "NONE"

                else:
                    data = False
                    status = False
                    error = "get_feed_url_from_page_source: NO RSS LINKS IN PAGE SOURCE"

            except Exception as E:
                status = False
                data = False
                error = f"get_feed_url_from_page_source: Exception -> {E}"
                print("Message:", str(E))

            finally:
                try:
                    driver.close()
                except:
                    pass

        return {"status": status, "data": data, "error": error}

    def get_feed_data_using_feed_endpoint(self):
        """
        Get feed data from /feed endpoint.
        Args:
            None
        returns:
            dict(status, data, error)
                status(bool): True if the feed data was extracted successfull else False
                data(pd.DataFrame): The data extracted and stored in a dataframe
                error(str): The details of the error if an error occured
        """
        try:
            feed_endpoint = "/feed"
            feed_url = urljoin(self.url, feed_endpoint)

            status, data, error = self.get_feed_data_using_curl_requests_and_feed_url(
                feed_url=feed_url
            ).values()
            if not status:
                data = False

        except Exception as E:
            status = False
            data = False
            error = f"get_feed_data_using_feed_endpoint: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_feed_data_from_page_source(self):
        """
        Gets the page source using requests, and selenium if requests fails, gets the feed url, and extracts the feed
        Args:
            None
        Returns:
            dict(status, data, error)
                status(bool): True if the feed data was extracted successfull else False
                data(pd.DataFrame): The data extracted and stored in a dataframe
                error(str): The details of the error if an error occured
        """
        try:
            status, feed_url_list, error = self.get_feed_url_from_page_source().values()
            if status:
                if len(feed_url_list) == 1:
                    feed_url = feed_url_list[0]
                    status, feed_df, error = (
                        self.get_feed_data_using_curl_requests_and_feed_url(
                            feed_url=feed_url
                        ).values()
                    )

                else:
                    feed_df = []
                    for feed_url in feed_url_list:
                        status, data, error = (
                            self.get_feed_data_using_curl_requests_and_feed_url(
                                feed_url=feed_url
                            ).values()
                        )
                        if status:
                            feed_df = feed_df.append(data)

                if not list(feed_df.values):
                    status = False
                    feed_df = False
                    error = "get_feed_data_from_page_source: NO DATA FROM FEED URL"
                else:
                    status = True
                    feed_df = feed_df
                    error = "NONE"

            else:
                status = False
                feed_df = False
                error = error

        except Exception as E:
            status = False
            feed_df = False
            error = f"get_feed_data_from_page_source: {E}"

        return_data = {"status": status, "data": feed_df, "error": error}

        return return_data

    def get_page_soup_using_curl_requests(self, page_url: str) -> dict:
        """
        Uses curl_requests to get page source and returns a bs4 soup object
        Args:
            page_url : The page to get soup
        returns:
            dict(status, data, error)
                status(bool): True if the page soup was extracted successfull else False
                data(bs4.BeautifulSoup): The data extracted, bs4 soup object
                error(str): The details of the error if an error occured
        """
        try:
            response = Drivers.curl_requests(page_url)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")

                status = True
                data = soup
                error = "NONE"

            else:
                status = False
                data = False
                error = f"get_page_soup_suing_curl_requests: status_code({response.status_code}) not 200"

        except Exception as E:
            status = False
            data = False
            error = f"get_page_soup_suing_curl_requests: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_page_soup_using_seleniumbase(self, page_url: str) -> dict:
        """
        Uses seleniumbase to get page source and returns a bs4 soup object
        Args:
            page_url : The page to get soup
        returns:
            dict(status, data, error)
                status(bool): True if the page soup was extracted successfull else False
                data(bs4.BeautifulSoup): The data extracted, bs4 soup object
                error(str): The details of the error if an error occured
        """
        try:
            driver = Drivers.seleniumbase_uc_driver()
            driver.get(page_url)

            page_source = driver.page_source
            soup = BeautifulSoup(page_source, "html.parser")

            status = True
            data = soup
            error = "NONE"

        except Exception as E:
            status = False
            data = False
            error = f"get_page_soup_using_seleniumbase: Exception -> {E}"

        finally:
            try:
                driver.close()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_page_soup_using_requests_or_driver(self, url: str) -> dict:
        """
        Get page source from input url, first using curl requests, then seleniumbase webdriver if curl fails
        Args:
            usr(str): the url to get page source html data
        returns:
            dict(status, data, error)
                status(bool): True if the page source was extracted successfully else False
                data(pd.DataFrame): The data extracted and stored in a dataframe
                error(str): The details of the error if an error occured
        """
        try:
            response = Drivers.curl_requests(url)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                status = True
                error = "NONE"
            else:
                status = False
                soup = False
                error = f"get_page_source_using_requests_or_driver: response code({response.status_code}) NOT 200"

        except Exception as E:
            status = False
            soup = False
            error = f"get_page_source_using_requests_or_driver: Exception -> {E}"

        if not status:
            try:
                driver = Drivers.seleniumbase_uc_driver()
                driver.get(url)

                html = driver.page_source
                soup = BeautifulSoup(html, "html.parser")

                if soup:
                    status = True
                    error = "NONE"

                else:
                    soup = False
                    status = False
                    error = "get_page_source_using_requests_or_driver: NO SOUP DATA"

            except Exception as E:
                status = False
                soup = False
                error = f"get_page_source_using_requests_or_driver: Exception -> {E}"

            finally:
                try:
                    driver.close()
                except:
                    pass

        return {"status": status, "data": soup, "error": error}

    def extract_links_in_nav_tag(self, base_url, soup) -> dict:
        """
        Get all the links in nav tag, that's not in footer.
        Args:
            base_url: concat in case of relative path
            soup :
        returns:
            dict(status, data, error)
                status(bool): True if the feed data was extracted successfull else False
                data(pd.DataFrame): The data extracted and stored in a dataframe
                error(str): The details of the error if an error occured
        """
        try:
            # 1. Remove all <footer> tag
            for tag in soup.find_all(["footer"]):
                tag.decompose()

            nav_links = []
            nav_elements = soup.find_all("nav")
            if len(nav_elements) >= 1:
                for nav in nav_elements:
                    for a in nav.find_all("a", href=True):
                        nav_links.append(urljoin(base_url, a["href"]))

                nav_links = [
                    link for link in list(dict.fromkeys(nav_links)) if link.strip()
                ]
                nav_links = list(dict.fromkeys(nav_links))

                if nav_links:
                    status = True
                    data = nav_links
                    error = "NONE"
                else:
                    status = False
                    data = False
                    error = "get_links_in_nav_tag: NO LINKS FOUND IN NAV TAG"

            else:
                status = False
                data = False
                error = "get_links_in_nav_tag: NO NAV TAG FOUND"

        except Exception as e:
            status = False
            data = False
            error = f"get_links_in_nav_tag: {e}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_links_in_homepage_nav_tag(self) -> dict:
        """
        Get links from nav tag on the homepage. This is the menu items link
        Args:
            None
        returns:
            dict(status, data, error)
                status(bool): True if the links were extracted successfull else False
                data(list): The data extracted and stored in a dataflistrame
                error(str): The details of the error if an error occured
        """
        try:
            status, page_soup, error = self.get_page_soup_using_requests_or_driver(
                url=self.url
            ).values()

            if status:
                status, data, error = self.extract_links_in_nav_tag(page_soup).values()
                if status:
                    data = [
                        urljoin(self.url, link) if link.startswith("/") else link
                        for link in data
                    ]
                    data = [link for link in data if link.startswith("http")]
                else:
                    data = False
            else:
                data = False

        except Exception as e:
            status = False
            data = False
            error = f"get_links_in_homepage_nav_tag: Exception -> {e}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def extract_meta_tags_from_soup(self, soup) -> dict:
        """
        Parses soup objects and gets all the objects with meta tags
        Args:
            soup : The bs4 soup object to extract meta tags from
        returns:
            dict(status, data, error)
                status(bool): True if the feed data was extracted successfull else False
                data(list): The data extracted and stored in a list
                error(str): The details of the error if an error occured
        """
        try:
            meta_elements = soup.find_all("meta")

            status = True
            data = meta_elements
            error = "NONE"

        except Exception as e:
            status = False
            data = False
            error = f"extract_meta_tags_from_soup: {e}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def extract_data_from_meta_tags_from_soup(self, soup) -> dict:
        """
        Parses soup object and gets all the objects with meta tags
        Args:
            soup : The bs4 soup object to extract meta tags from
        returns:
            dict(status, data, error)
                status(bool): True if the feed data was extracted successfull else False
                data(dict): The data extracted and stored in a dict
                error(str): The details of the error if an error occured
        """
        try:
            meta_tags = soup.find_all("meta")
            meta_data = {}

            for tag in meta_tags:
                # Get the identifying attribute
                key = (
                    tag.get("name")
                    or tag.get("property")
                    or tag.get("http-equiv")
                    or "charset"
                )
                # Get the main value
                value = tag.get("content") or tag.get("charset")
                if not key or not value:
                    continue  # skip incomplete tags

                key = key.strip().lower()

                # Handle duplicates (e.g., multiple generator tags)
                if key in meta_data:
                    if isinstance(meta_data[key], list):
                        meta_data[key].append(value)
                    else:
                        meta_data[key] = [meta_data[key], value]
                else:
                    meta_data[key] = value

            status = True
            data = meta_data
            error = "NONE"

        except Exception as e:
            status = False
            data = {}
            error = f"extract_data_from_meta_tags_from_soup: {e}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def extract_all_h1_and_h2_tags_from_soup(self, soup) -> dict:
        """
        Get all h1 and h2 tags from soup object.
        Args:
            soup: the soup object to extract h1 and h2 tags from
        returns:
            dict(status, data, error)
                status(bool): True if the tags were extracted successfull else False
                data(pd.DataFrame): The data extracted and stored in a list
                error(str): The details of the error if an error occured
        """
        try:
            tags = soup.find_all(["h1", "h2"])
            if tags:
                status = True
                data = tags
                error = "NONE"
            else:
                status = False
                data = False
                error = "extract_all_h1_and_h2_tags_from_soup: NO H1 OR H2 TAGS IN SOUP"

        except Exception as E:
            status = False
            data = False
            error = f"extract_all_h1_and_h2_tags_from_soup: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_schema_from_soup(self, soup) -> dict:
        """
        Get all scripts of type application/ld+json from soup object.
        Args:
            soup: the soup object to extract data from
        returns:
            dict(status, data, error)
                status(bool): True if the scripts were extracted successfull else False
                data(pd.DataFrame): The data extracted and stored in as list with dictionaries
                error(str): The details of the error if an error occured
        """
        try:
            scripts = soup.find_all("script", type="application/ld+json")

            if scripts:
                schema_data = []
                for script in scripts:
                    try:
                        data = json.loads(script.string)
                        schema_data.append(data)
                    except (json.JSONDecodeError, TypeError):
                        pass

                status = True
                data = schema_data
                error = "NONE"

            else:
                status = False
                data = False
                error = "extract_schema_from_soup: NO SCRIPTS IN SOUP"

        except Exception as E:
            status = False
            data = False
            error = f"extract_schema_from_soup: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_canonical_tag_from_soup(self, soup) -> dict:
        """
        Get canonical tag from soup object.
        Args:
            soup: the soup object to extract canonical tag from
        returns:
            dict(status, data, error)
                status(bool): True if the canonical tag was extracted successfull else False
                data(pd.DataFrame): The extracted tag
                error(str): The details of the error if an error occured
        """
        try:
            canonical_tag = soup.find("link", rel="canonical")
            # canonical_url = canonical_tag["href"] if canonical_tag else None
            if canonical_tag:
                status = True
                data = canonical_tag
                error = "NONE"
            else:
                status = False
                data = False
                error = "extract_canonical_from_soup: NO CANONICAL LINK TAG IN SOUP"

        except Exception as E:
            status = False
            data = False
            error = f"extract_canonical_from_soup: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_robots_meta_tag_from_soup(self, soup) -> dict:
        """
        Get robots meta tag from soup object.
        Args:
            soup: the soup object to extract robots meta tag from
        returns:
            dict(status, data, error)
                status(bool): True if the robots meta tag was extracted successfull else False
                data(pd.DataFrame): The extracted tag
                error(str): The details of the error if an error occured
        """
        try:
            robots_tag = soup.find("meta", attrs={"name": "robots"})
            # robots_content = robots_tag["content"] if robots_tag else None
            if robots_tag:
                status = True
                data = robots_tag
                error = "NONE"
            else:
                status = False
                data = False
                error = "extract_robots_meta_tag_from_soup: NO CANONICAL ROBOTS META TAG IN SOUP"

        except Exception as E:
            status = False
            data = False
            error = f"extract_robots_meta_tag_from_soup: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def normalize_html(self, soup_to_normalize) -> dict:
        """
        Normalize HTML to remove dynamic content, ads, and tracking without losing real content.
        Produces a stable representation suitable for real content change detection.
        Args:
            soup_to_normalize: the soup object to normalize
        returns:
            dict(status, data, error)
                status(bool): True if the normalization was successfull else False
                data(str): The normalized html str
                error(str): The details of the error if an error occured
        """
        try:
            soup = copy.deepcopy(soup_to_normalize)

            try:
                # 2. Remove comments
                for comment in soup.find_all(
                    string=lambda text: isinstance(text, Comment)
                ):
                    comment.extract()
            except:
                pass

            # 3. Remove ad/marketing sections (safe detection)
            ad_keywords = re.compile(
                r"\b(ad|ads|advert|advertisement|sponsor|banner|promo|affiliate)\b",
                re.I,
            )
            for tag in soup.find_all(True):
                try:
                    class_list = " ".join(tag.get("class", []))
                    element_id = tag.get("id", "")
                    combined = f"{class_list} {element_id}".strip()

                    # Remove only if class/id is clearly ad-related (whole word match)
                    if combined and ad_keywords.search(combined):
                        tag.decompose()
                except:
                    pass

            # 5. Remove timestamps, session tokens, and tracking text
            text_patterns = [
                re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\b"),  # times
                re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),  # 2025-10-11
                re.compile(r"\b\d{2}/\d{2}/\d{4}\b"),  # 11/10/2025
                re.compile(r"(session|token|csrf|tracking|utm_[a-z]+)", re.I),
            ]

            for tag in soup.find_all(string=True):
                try:
                    text = tag.strip()
                    if not text:
                        continue
                    new_text = text
                    for pattern in text_patterns:
                        new_text = pattern.sub("", new_text)
                    if new_text != text:
                        tag.replace_with(new_text.strip())
                except:
                    pass
            # 6. Normalize whitespace and lowercasing
            normalized = soup.prettify()
            normalized = re.sub(r"\s+", " ", normalized).strip().lower()

            status = True
            data = BeautifulSoup(normalized, "html.parser")
            error = "NONE"

        except Exception as E:
            status = False
            data = False
            error = f"normalize_html: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def compute_hash(self, input_to_compute) -> dict:
        """
        Compute a stable SHA-256 hash of normalized HTML.
        Args:
            input_to_compute = object to compute hash
        returns:
            dict(status, data, error)
                status(bool): True if the hash was computed successfull else False
                data(str): The hash
                error(str): The details of the error if an error occured

        """
        try:
            data = hashlib.sha256(input_to_compute.encode("utf-8")).hexdigest()
            status = True
            error = "NONE"
        except Exception as E:
            status = False
            data = False
            error = f"compute_hash: Exception -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def get_links_from_page_soup(self, soup: BeautifulSoup) -> dict:
        """
        Extracts all links from a BeautifulSoup page and classifies them as internal or external.

        Args:
            soup: A BS object to extract the links from
        returns:
            dict(status, data, error)
                status(bool): True if the feed data was extracted successfull else False
                data(dict):  A dictionary: {'internal': set(), 'external': set()}
                error(str): The details of the error if an error occured

        """
        try:
            internal_links = set()
            external_links = set()

            parsed_base = urlparse(self.url)
            base_netloc = parsed_base.netloc

            # Loop through all anchor tags
            for tag in soup.find_all("a", href=True):
                href = tag.get("href").strip()

                if (
                    not href
                    or href.startswith("#")
                    or href.lower().startswith("javascript:")
                ):
                    continue  # skip empty, fragment, and JS links

                # Convert relative URLs to absolute URLs
                absolute_url = urljoin(self.url, href)
                parsed_url = urlparse(absolute_url)

                if parsed_url.scheme not in ("http", "https"):
                    continue

                if parsed_url.netloc == base_netloc or href.startswith("/"):
                    internal_links.add(absolute_url)
                else:
                    external_links.add(absolute_url)

            data = {"internal": internal_links, "external": external_links}
            status = True
            error = "NONE"
        except Exception as E:
            status = False
            data = False
            error = f"get_links_from_page_soup: Exception -> {E} "

        return_dict = {"status": status, "data": data, "error": error}

        return return_dict

    def extract_image_alts_from_soup(
        self, soup: BeautifulSoup, base_url: str = ""
    ) -> dict:
        """
        Extract ALT text for all <img> tags.
        Args:
            soup: A BS object to extract the image alts from
            base_url: the page's url to append to the source url if relative link is used

        returns:
            dict(status, data, error)
                status(bool): True if the image_alts was extracted successfull else False
                data(list):  A list of dictionaries with data for each image.
                            Each record has:
                                src(str) -> link,
                                has_alt(bool),
                                alt_text(str) if present
                error(str): The details of the error if an error occured

        """
        try:
            if not base_url:
                base_url = self.url
            images_info = []

            for img in soup.find_all("img"):
                alt_text = img.get("alt")  # None if missing
                src = img.get("src", "")
                absolute_src = urljoin(base_url, src)

                images_info.append(
                    {
                        "src": absolute_src,
                        "has_alt": bool(alt_text),
                        "alt_text": alt_text or "",
                    }
                )

            return_data = {"status": True, "data": images_info, "error": "NONE"}

        except Exception as e:
            return_data = {
                "status": False,
                "data": False,
                "error": f"extract_img_alts: EXCEPTION -> {e}",
            }

        return return_data

    def extract_videos_from_soup(self, soup: BeautifulSoup, base_url: str = "") -> dict:
        """
        Extracts <video> and iframe (YouTube/Vimeo) elements from a page.
        Args:
            soup: A BS object to extract the data from
            base_url: the page's url to append to the source url if relative link is used
        returns:
            dict(status, data, error)
                status(bool): True if the video data was extracted successfull else False
                data(list):  list with dictionaries containind the video data
                error(str): The details of the error if an error occured

        """
        try:
            if not base_url:
                base_url = self.url
            videos_info = []

            for video in soup.find_all("video"):
                video_sources = []

                # Check for <source> tags inside <video>
                for source in video.find_all("source", src=True):
                    src = urljoin(base_url, source["src"])
                    video_sources.append({"src": src, "type": source.get("type", "")})

                # Also consider src on <video> itself
                if video.get("src"):
                    video_sources.append(
                        {"src": urljoin(base_url, video["src"]), "type": ""}
                    )

                videos_info.append(
                    {
                        "type": "video",
                        "sources": video_sources,
                        "has_controls": bool(video.get("controls")),
                        "poster": urljoin(base_url, video.get("poster", "")),
                    }
                )

            for iframe in soup.find_all("iframe", src=True):
                src = urljoin(base_url, iframe["src"])
                if "youtube.com" in src or "vimeo.com" in src:
                    videos_info.append(
                        {"type": "iframe", "src": src, "title": iframe.get("title", "")}
                    )

            status = True
            data = videos_info
            error = "NONE"

        except Exception as e:
            status = (False,)
            data = (False,)
            error = f"extract_videos_from_soup: EXCEPTION -> {e}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_boilerplate_and_body_links_from_soup__(
        self, soup: BeautifulSoup, base_url: str = ""
    ) -> dict:
        """
        Classify links into boilerplate (header/nav/footer) and main content.
        Falls back to link-density heuristic if no structural tags found.

        Args:
            soup(BeautifulSoup): the soup obj to extract links from
            base_url(str): The page url to format relative links

        returns:
            dict(status, data, error)
                status(bool): True if the link data was extracted successfull else False
                data(dict): The data extracted and stored in a dictionary
                error(str): The details of the error if an error occured

        """
        try:
            # Work on a copy
            soup_copy = copy.copy(soup)

            # Determine base_url
            if not base_url:
                base_url = self.url

            # Normalize links
            def normalize(href: str):
                if not href or href.startswith(("mailto:", "tel:")):
                    return None
                return urljoin(base_url, href.strip())

            # Sets for fast lookup
            boilerplate_links = set()
            main_links = set()

            # --- STEP 1: Extract from structural sections ---
            header = soup_copy.find("header")
            nav = soup_copy.find("nav")
            footer = soup_copy.find("footer")
            main = soup_copy.find("main")

            def extract_links(tag):
                links = set()
                if not tag:
                    return links
                for a in tag.find_all("a", href=True):
                    href = normalize(a["href"])
                    if href:
                        links.add(href)
                return links

            # Structural-based classification
            structural_tags_found = any([header, nav, footer])

            if structural_tags_found:
                # Collect boilerplate
                boilerplate_links |= extract_links(header)
                boilerplate_links |= extract_links(nav)
                boilerplate_links |= extract_links(footer)

                # If <main> exists, use it directly
                if main:
                    main_links |= extract_links(main)
                else:
                    # everything not in header/nav/footer is considered "body" for main content
                    for section in soup_copy.find_all(["div", "section", "article"]):
                        if not section.find_parent(["header", "nav", "footer"]):
                            main_links |= extract_links(section)
            else:
                candidates = []

                # Step 1: collect all div/section/article candidates with their words-per-link ratio
                for section in soup_copy.find_all(["div", "section", "article"]):
                    text = section.get_text(strip=True)
                    words = len(text.split())
                    links = section.find_all("a", href=True)
                    links_count = len(links)
                    links_count = (
                        1 if links_count == 0 else links_count
                    )  # avoid division by zero
                    ratio = words / links_count
                    candidates.append((ratio, section))

                if not candidates:
                    main_section = soup_copy
                else:
                    # Step 2: find the section with the highest words-per-link ratio
                    candidates.sort(key=lambda x: x[0], reverse=True)
                    best_ratio, current = candidates[0]

                    # Step 3: move upwards while parent has links and ratio > 5 words per link
                    while current.parent:
                        parent = current.parent
                        if not hasattr(parent, "find_all"):  # skip non-Tag parents
                            break

                        parent_text = parent.get_text(strip=True)
                        parent_words = len(parent_text.split())
                        parent_links = parent.find_all("a", href=True)
                        parent_link_count = len(parent_links)
                        parent_link_count = (
                            1 if parent_link_count == 0 else parent_link_count
                        )
                        parent_ratio = parent_words / parent_link_count

                        if parent_ratio > 20:
                            current = parent
                        else:
                            break

                    # Final main section
                    main_section = current

                    main_links |= extract_links(main_section)

            # Step 5: anything outside main_section is boilerplate
            all_links = set()
            for a in soup_copy.find_all("a", href=True):
                href = normalize(a["href"])
                if href:
                    all_links.add(href)

            # Boilerplate = all - main
            boilerplate_links |= all_links - main_links

            # --- STEP 3: Remove duplicates ---
            main_links -= boilerplate_links

            # --- STEP 4: Return result ---
            data = {
                "boilerplate_links": sorted(boilerplate_links),
                "main_links": sorted(main_links),
            }

            return {"status": True, "data": data, "error": "NONE"}

        except Exception as e:
            return {
                "status": False,
                "data": False,
                "error": f"extract_boilerplate_and_body_links_from_soup: EXCEPTION -> {e}",
            }

    def extract_boilerplate_and_body_links_from_soup(
        self, soup: BeautifulSoup, base_url: str = ""
    ) -> dict:
        """
        Classify links into boilerplate (header/nav/footer) and main content.
        Falls back to link-density heuristic if no structural tags found.
        Includes intelligent fallback rules when header, footer, or main are missing.

        Args:
            soup(BeautifulSoup): the soup obj to extract links from
            base_url(str): The page url to format relative links

        returns:
            dict(status, data, error)
                status(bool): True if the link data was extracted successfull else False
                data(dict): The data extracted and stored in a dictionary
                error(str): The details of the error if an error occured
        """
        try:
            soup_copy = copy.copy(soup)
            if not base_url:
                base_url = self.url

            def normalize(href: str):
                if not href or href.startswith(("mailto:", "tel:")):
                    return None
                return urljoin(base_url, href.strip())

            def extract_links(tag):
                links = set()
                if not tag:
                    return links
                for a in tag.find_all("a", href=True):
                    href = normalize(a["href"])
                    if href:
                        links.add(href)
                return links

            boilerplate_links = set()
            main_links = set()

            # STEP 1 — initial tag detection
            header = soup_copy.find("header")
            nav = soup_copy.find("nav")
            footer = soup_copy.find("footer")
            main = soup_copy.find("main")

            # ===== NEW LOGIC START =====
            # If one or more of header, footer, or main are missing, handle fallback cases
            if not (header and footer and main):
                # Case 1: header and footer found but main missing
                if header and footer and not main:
                    # main = everything except header + footer
                    main_candidates = []
                    for div in soup_copy.find_all(True, recursive=False):
                        if div not in (header, footer):
                            main_candidates.append(div)
                    if main_candidates:
                        main = BeautifulSoup(
                            "".join(str(x) for x in main_candidates), "html.parser"
                        )

                # Case 2: only main + one of (header/footer)
                elif main and (header or footer) and not (header and footer):
                    # identify which one is missing
                    if not header:
                        # header = soup - main - footer
                        header_candidate = []
                        for div in soup_copy.find_all(True, recursive=False):
                            if div not in (main, footer):
                                header_candidate.append(div)
                        if header_candidate:
                            header = BeautifulSoup(
                                "".join(str(x) for x in header_candidate), "html.parser"
                            )

                    if not footer:
                        # footer = soup - main - header
                        footer_candidate = []
                        for div in soup_copy.find_all(True, recursive=False):
                            if div not in (main, header):
                                footer_candidate.append(div)
                        if footer_candidate:
                            footer = BeautifulSoup(
                                "".join(str(x) for x in footer_candidate), "html.parser"
                            )

                # Case 3: only main found
                elif main and not (header or footer):
                    all_tags = list(soup_copy.children)
                    main_index = all_tags.index(main) if main in all_tags else None
                    if main_index is not None:
                        before_main = all_tags[:main_index]
                        after_main = all_tags[main_index + 1 :]
                        header = (
                            BeautifulSoup(
                                "".join(str(x) for x in before_main), "html.parser"
                            )
                            if before_main
                            else None
                        )
                        footer = (
                            BeautifulSoup(
                                "".join(str(x) for x in after_main), "html.parser"
                            )
                            if after_main
                            else None
                        )

                # Case 4: none found
                elif not any([header, footer, main]):
                    # find divs with id/class containing header or footer
                    for div in soup_copy.find_all("div"):
                        attrs = " ".join(
                            div.get("class", []) + [div.get("id", "")]
                        ).lower()
                        if not header and "header" in attrs:
                            header = div
                        elif not footer and "footer" in attrs:
                            footer = div
                        if header and footer:
                            break

                    if header and footer:
                        # main = soup - header - footer
                        main_candidates = []
                        for div in soup_copy.find_all(True, recursive=False):
                            if div not in (header, footer):
                                main_candidates.append(div)
                        if main_candidates:
                            main = BeautifulSoup(
                                "".join(str(x) for x in main_candidates), "html.parser"
                            )
                    # else — leave main as None so density method applies
            # ===== NEW LOGIC END =====

            structural_tags_found = any([header, nav, footer, main])

            if structural_tags_found:
                boilerplate_links |= extract_links(header)
                boilerplate_links |= extract_links(nav)
                boilerplate_links |= extract_links(footer)
                if main:
                    main_links |= extract_links(main)
                else:
                    for section in soup_copy.find_all(["div", "section", "article"]):
                        if not section.find_parent(["header", "nav", "footer"]):
                            main_links |= extract_links(section)
            else:
                # Density-based fallback (unchanged)
                candidates = []
                for section in soup_copy.find_all(["div", "section", "article"]):
                    text = section.get_text(strip=True)
                    words = len(text.split())
                    links = section.find_all("a", href=True)
                    links_count = len(links) or 1
                    ratio = words / links_count
                    candidates.append((ratio, section))

                if not candidates:
                    main_section = soup_copy
                else:
                    candidates.sort(key=lambda x: x[0], reverse=True)
                    best_ratio, current = candidates[0]
                    while current.parent:
                        parent = current.parent
                        if not hasattr(parent, "find_all"):
                            break
                        parent_text = parent.get_text(strip=True)
                        parent_words = len(parent_text.split())
                        parent_links = parent.find_all("a", href=True)
                        parent_link_count = len(parent_links) or 1
                        parent_ratio = parent_words / parent_link_count
                        if parent_ratio > 20:
                            current = parent
                        else:
                            break
                    main_section = current

                main_links |= extract_links(main_section)

            all_links = set()
            for a in soup_copy.find_all("a", href=True):
                href = normalize(a["href"])
                if href:
                    all_links.add(href)

            boilerplate_links |= all_links - main_links
            main_links -= boilerplate_links

            data = {
                "boilerplate_links": sorted(boilerplate_links),
                "main_links": sorted(main_links),
            }

            return {"status": True, "data": data, "error": "NONE"}

        except Exception as e:
            return {
                "status": False,
                "data": False,
                "error": f"extract_boilerplate_and_body_links_from_soup: EXCEPTION -> {e}",
            }

    def classify_page_type(self, urls: Union[str, List[str]]) -> Dict[str, str]:
        """
        Classifies page type(s) based on URL route patterns only.

        Accepts:
            - a single URL string
            - a list of URLs

        Returns:
            dict(status, data, error)
                status(bool): True if the link(s) was classified successfull else False
                data(dict): dict mapping each URL to its page type:
                                homepage, services, blog, contact, listing, about us, faq, careers, reviews, team, other
                error(str): The details of the error if an error occured

        """
        try:
            if isinstance(urls, str):
                urls_list = [urls]
            elif isinstance(urls, list):
                urls_list = urls
            else:
                raise ValueError("Input must be a string or a list of strings")

            patterns = {
                "services": r"(^|.*/)services?|solutions?|offerings?(?:/|$)",
                "about": r"(^|.*/)about|company|who-we-are|our-story(?:/|$)",
                "contact": r"(^|.*/)contact|get-in-touch|support|help|contact[-_]us(?:/|$)",
                "faq": r"(^|.*/)faq|faqs|questions|knowledge[-_]base(?:/|$)",
                "careers": r"(^|.*/)careers?|jobs?|join[-_]us(?:/|$)",
                "reviews": r"(^|.*/)reviews?|testimonials?|ratings?(?:/|$)",
                "team": r"(^|.*/)team|staff|leadership|our[-_]people|our[-_]team(?:/|$)",
                "blog": r"(^|.*/)blog|news|articles?(?:/|$)",
                "listing": r"category|products?|portfolio|shop|store(?:/|$)",
                "homepage": r"^$|index.html|home|homepage",
            }

            results = {}

            for url in urls_list:
                url_lower = url.lower().strip()
                path = urlparse(url_lower).path.strip("/")

                homepage_paths = ["", "index.html", "home", "homepage"]
                if path in homepage_paths:
                    results[url] = "homepage"
                    continue

                page_type = "other"
                # --- Route-based detection ---
                for category, pattern in patterns.items():
                    if re.search(pattern, path):
                        page_type = category
                        break

                results[url] = page_type

            return {"status": True, "data": results, "error": "NONE"}

        except Exception as e:
            return {
                "status": False,
                "data": False,
                "error": f"classify_page_type: EXCEPTION -> {e}",
            }

    def extract_boilerplate_and_body_links_from_soup_with_metadata(
        self, soup: BeautifulSoup, base_url: str = ""
    ) -> dict:
        """
        Extended version of extract_boilerplate_and_body_links_from_soup.
        In addition to classifying links into boilerplate and main content,
        this function returns metadata such as the actual <a> tag elements
        and their surrounding containers.

        Returns a dictionary with:
            all_links: all normalized links in the page
            boilerplate_links: links from boilerplate (header/nav/footer)
            main_links: links from main content
            boilerplate_link_elements: <a> tag objects in boilerplate region
            main_links_elements: <a> tag objects in main region
            boilerplate_surround_links_elements: parent container tags of boilerplate <a> tags
            main_surround_links_elements: parent container tags of main <a> tags
        """

        try:
            soup_copy = copy.copy(soup)
            if not base_url:
                base_url = self.url

            def normalize(href: str):
                if not href or href.startswith(("mailto:", "tel:")):
                    return None
                return urljoin(base_url, href.strip())

            # --- metadata containers ---
            all_links = set()
            boilerplate_links = set()
            main_links = set()

            boilerplate_link_elements = []
            main_links_elements = []
            boilerplate_surround_links_elements = []
            main_surround_links_elements = []

            # --- Step 1: Identify structural sections ---
            header = soup_copy.find("header")
            nav = soup_copy.find("nav")
            footer = soup_copy.find("footer")
            main = soup_copy.find("main")

            def extract_links_and_metadata(tag):
                """
                Extract hrefs, <a> tags, and their parent container tags.
                """
                hrefs, a_tags, parents = set(), [], []
                if not tag:
                    return hrefs, a_tags, parents
                for a in tag.find_all("a", href=True):
                    href = normalize(a["href"])
                    if href:
                        hrefs.add(href)
                        a_tags.append(a)
                        parents.append(a.find_parent())  # immediate parent container
                return hrefs, a_tags, parents

            # --- Step 2: Fallback reconstruction logic (same as improved version) ---
            if not (header and footer and main):
                if header and footer and not main:
                    main_candidates = []
                    for div in soup_copy.find_all(True, recursive=False):
                        if div not in (header, footer):
                            main_candidates.append(div)
                    if main_candidates:
                        main = BeautifulSoup(
                            "".join(str(x) for x in main_candidates), "html.parser"
                        )

                elif main and (header or footer) and not (header and footer):
                    if not header:
                        header_candidate = []
                        for div in soup_copy.find_all(True, recursive=False):
                            if div not in (main, footer):
                                header_candidate.append(div)
                        if header_candidate:
                            header = BeautifulSoup(
                                "".join(str(x) for x in header_candidate), "html.parser"
                            )

                    if not footer:
                        footer_candidate = []
                        for div in soup_copy.find_all(True, recursive=False):
                            if div not in (main, header):
                                footer_candidate.append(div)
                        if footer_candidate:
                            footer = BeautifulSoup(
                                "".join(str(x) for x in footer_candidate), "html.parser"
                            )

                elif main and not (header or footer):
                    all_tags = list(soup_copy.children)
                    main_index = all_tags.index(main) if main in all_tags else None
                    if main_index is not None:
                        before_main = all_tags[:main_index]
                        after_main = all_tags[main_index + 1 :]
                        header = (
                            BeautifulSoup(
                                "".join(str(x) for x in before_main), "html.parser"
                            )
                            if before_main
                            else None
                        )
                        footer = (
                            BeautifulSoup(
                                "".join(str(x) for x in after_main), "html.parser"
                            )
                            if after_main
                            else None
                        )

                elif not any([header, footer, main]):
                    for div in soup_copy.find_all("div"):
                        attrs = " ".join(
                            div.get("class", []) + [div.get("id", "")]
                        ).lower()
                        if not header and "header" in attrs:
                            header = div
                        elif not footer and "footer" in attrs:
                            footer = div
                        if header and footer:
                            break

                    if header and footer:
                        main_candidates = []
                        for div in soup_copy.find_all(True, recursive=False):
                            if div not in (header, footer):
                                main_candidates.append(div)
                        if main_candidates:
                            main = BeautifulSoup(
                                "".join(str(x) for x in main_candidates), "html.parser"
                            )
                    # otherwise, density method will handle

            # --- Step 3: Extract link metadata ---
            structural_tags_found = any([header, nav, footer, main])

            if structural_tags_found:
                # Boilerplate (header, nav, footer)
                for region in [header, nav, footer]:
                    hrefs, a_tags, parents = extract_links_and_metadata(region)
                    boilerplate_links |= hrefs
                    boilerplate_link_elements.extend(a_tags)
                    boilerplate_surround_links_elements.extend(parents)

                # Main content
                if main:
                    hrefs, a_tags, parents = extract_links_and_metadata(main)
                    main_links |= hrefs
                    main_links_elements.extend(a_tags)
                    main_surround_links_elements.extend(parents)
                else:
                    for section in soup_copy.find_all(["div", "section", "article"]):
                        if not section.find_parent(["header", "nav", "footer"]):
                            hrefs, a_tags, parents = extract_links_and_metadata(section)
                            main_links |= hrefs
                            main_links_elements.extend(a_tags)
                            main_surround_links_elements.extend(parents)

            else:
                # --- Density-based fallback (unchanged) ---
                candidates = []
                for section in soup_copy.find_all(["div", "section", "article"]):
                    text = section.get_text(strip=True)
                    words = len(text.split())
                    links = section.find_all("a", href=True)
                    links_count = len(links) or 1
                    ratio = words / links_count
                    candidates.append((ratio, section))

                if not candidates:
                    main_section = soup_copy
                else:
                    candidates.sort(key=lambda x: x[0], reverse=True)
                    best_ratio, current = candidates[0]
                    while current.parent:
                        parent = current.parent
                        if not hasattr(parent, "find_all"):
                            break
                        parent_text = parent.get_text(strip=True)
                        parent_words = len(parent_text.split())
                        parent_links = parent.find_all("a", href=True)
                        parent_link_count = len(parent_links) or 1
                        parent_ratio = parent_words / parent_link_count
                        if parent_ratio > 20:
                            current = parent
                        else:
                            break
                    main_section = current

                hrefs, a_tags, parents = extract_links_and_metadata(main_section)
                main_links |= hrefs
                main_links_elements.extend(a_tags)
                main_surround_links_elements.extend(parents)

            # --- Step 4: All links ---
            for a in soup_copy.find_all("a", href=True):
                href = normalize(a["href"])
                if href:
                    all_links.add(href)

            # --- Step 5: Boilerplate cleanup ---
            boilerplate_links |= all_links - main_links
            main_links -= boilerplate_links

            data = {
                "all_links": sorted(all_links),
                "boilerplate_links": sorted(boilerplate_links),
                "main_links": sorted(main_links),
                "boilerplate_link_elements": boilerplate_link_elements,
                "main_links_elements": main_links_elements,
                "boilerplate_surround_links_elements": boilerplate_surround_links_elements,
                "main_surround_links_elements": main_surround_links_elements,
            }

            return {"status": True, "data": data, "error": "NONE"}

        except Exception as e:
            return {
                "status": False,
                "data": False,
                "error": f"extract_boilerplate_and_body_links_from_soup_with_metadata: EXCEPTION -> {e}",
            }

    def extract_metadata_from_outbound_links_element_with_metadata(
        self, tags, base_url=""
    ):
        results = []

        try:
            # Ensure tags is always a list
            if isinstance(tags, Tag):
                tags = [tags]
            elif not isinstance(tags, list):
                return {
                    "status": False,
                    "data": [],
                    "error": "extract_metadata_from_outbound_links_element_with_metadata: Invalid input type for tags",
                }

            # Default base_url if not provided
            if not base_url:
                base_url = self.url

            # print(base_url)

            # Parse base domain
            base_domain = urlparse(base_url).netloc.lower()

            for tag in tags:
                try:
                    if not isinstance(tag, Tag):
                        continue

                    # Find the <a> tag inside the element
                    a_tag = tag.find("a")
                    if not a_tag or not a_tag.get("href"):
                        continue

                    target_url = urljoin(base_url, a_tag.get("href").strip())
                    parsed_target = urlparse(target_url)
                    target_domain = parsed_target.netloc.lower()

                    # Check if outbound
                    if not target_domain or target_domain == base_domain:
                        continue

                    # Extract data
                    anchor_text = a_tag.get_text(strip=True) if a_tag.get_text() else ""
                    context_snippet = (
                        tag.get_text(" ", strip=True) if tag.get_text() else ""
                    )
                    rel_attr = " ".join(a_tag.get("rel")) if a_tag.get("rel") else ""

                    results.append(
                        {
                            "source_url": base_url,
                            "source_domain": base_domain,
                            "target_url": target_url,
                            "anchor_text": anchor_text,
                            "context_snippet": context_snippet,
                            "rel_attributes": rel_attr,
                        }
                    )
                except Exception as inner_error:
                    # Continue processing other tags even if one fails
                    print(
                        f"extract_metadata_from_outbound_links_element_with_metadata - Error processing a tag: {inner_error}"
                    )

            return {"status": True, "data": results, "error": "NONE"}

        except Exception as e:
            return {
                "status": False,
                "data": [],
                "error": f"extract_metadata_from_outbound_links_element_with_metadata: {traceback.format_exc()}",
            }

    def extract_metadata_from_link_elements_with_metadata(self, tags, page_url, region):
        results = []

        try:
            # Ensure tags is always a list
            if isinstance(tags, Tag):
                tags = [tags]
            elif not isinstance(tags, list):
                return {
                    "status": False,
                    "data": [],
                    "error": "extract_metadata_from_outbound_links_element_with_metadata: Invalid input type for tags",
                }

            # base_domain = urlparse(page_url).netloc.lower()
            base_domain = tldextract.extract(page_url).domain.lower()

            for tag in tags:
                try:
                    if not isinstance(tag, Tag):
                        continue

                    # Find the <a> tag inside the element
                    a_tag = tag.find("a")
                    if not a_tag or not a_tag.get("href"):
                        continue

                    target_url = urljoin(page_url, a_tag.get("href").strip())
                    target_domain = tldextract.extract(target_url).domain.lower()

                    # Check if outbound
                    if not target_domain or target_domain == base_domain:
                        outbound_or_inbound = "inbound"
                    else:
                        outbound_or_inbound = "outbound"

                    # Extract data
                    anchor_text = a_tag.get_text(strip=True) if a_tag.get_text() else ""
                    context_snippet = (
                        tag.get_text(" ", strip=True) if tag.get_text() else ""
                    )
                    rel_attr = " ".join(a_tag.get("rel")) if a_tag.get("rel") else ""

                    results.append(
                        {
                            "outbound_or_inbound": outbound_or_inbound,
                            "source_url": page_url,
                            "source_domain": base_domain,
                            "target_url": target_url,
                            "anchor_text": anchor_text,
                            "context_snippet": context_snippet,
                            "rel_attributes": rel_attr,
                            "source_region": region,
                        }
                    )
                except Exception as inner_error:
                    # Continue processing other tags even if one fails
                    print(
                        f"extract_metadata_from_outbound_links_element_with_metadata - Error processing a tag: {inner_error}"
                    )

            return {"status": True, "data": results, "error": "NONE"}

        except Exception as e:
            return {
                "status": False,
                "data": [],
                "error": f"extract_metadata_from_outbound_links_element_with_metadata: {traceback.format_exc()}",
            }

    def get_links_from_google_search_page(self, search_text, num_pages: int = 3):
        """
        Launches headless driver and extracts links for every result on the result page
        Args:
            search_text(str): the text to search on google
            num_pages(int): the number of pages to search links from
        Returns:
            return_data(dict):
                status(bool): True if linkswere successfully extracted else False
                return_data(list): a list of all the inks from the result page
                error(str): details of the error if any occured
        """
        AI_OVERVIEW_RESULTS_ELEMENT = 'div[class="bzXtMb M8OgIe dRpWwb"]'
        RESULTS_SECTION_ELEMENT = 'div[id="center_col"]'
        EACH_SEARCH_RESULT_ELEMENT = 'div[class="A6K0A"]'
        PEOPLE_ALSO_ASK_ELEMENT = ' div[class="eJH8qe adDDi"]'
        SEARCH_RESULT_A_ELEMENT = 'a[class="zReHs"]'
        NEXT_BUTTON_ELEMENT = (By.CSS_SELECTOR, 'a[class="LLNLxf"]')

        def get_href_from_each_result(element):
            try:
                return element.select_one(SEARCH_RESULT_A_ELEMENT).get("href")
            except:
                return False

        try:
            driver = Drivers.seleniumbase_uc_google_results_driver(Drivers)
            all_result_links = []

            search_str = f"""https://www.google.com/search?q={quote(search_text)}"""

            driver.get(search_str)

            # prevent beakage if numpages is 0 or -ve
            num_pages = [num_pages if num_pages > 1 else 1][0]

            for page in range(int(num_pages)):
                html = driver.page_source
                soup = BeautifulSoup(html, "html.parser")

                main_section = soup.select_one(RESULTS_SECTION_ELEMENT)

                results_list = main_section.select(EACH_SEARCH_RESULT_ELEMENT)

                # people_also_ask_section = [i for i in results_list if i.select(PEOPLE_ALSO_ASK_ELEMENT)][0]

                # remove people also ask section element from the results
                results_list = [
                    i for i in results_list if not i.select(PEOPLE_ALSO_ASK_ELEMENT)
                ]

                page_links = [
                    get_href_from_each_result(each_result)
                    for each_result in results_list
                    if get_href_from_each_result(each_result)
                ]
                all_result_links += page_links

                # print(f"Extrcted {len(page_links)} links from page {page + 1}")
                try:
                    wait = WebDriverWait(driver, 10)
                    next_button_element = wait.until(
                        EC.element_to_be_clickable(NEXT_BUTTON_ELEMENT)
                    )
                    time.sleep(2)
                    Drivers.click_a_button_element(driver, next_button_element)
                except:
                    break

            data = all_result_links
            status = True
            error = "NONE"

        except Exception as e:
            status = False
            data = False
            error = f"get_links_from_google_search_page: {e}"
        try:
            driver.quit()
        except:
            pass

        return_dict = {"status": status, "data": data, "error": error}
        return return_dict

    def get_outbound_links_from_results_page_for_specific_website(
        self, brand_name: str, site_url: int, logger
    ):
        """
        Extracts google page results for backlinks.
        Goes to google, searches "brandname" -site:yourdomain.com
        For each result in the result page, go to the page, extract outbound links from page, and check if the target is yourdomain.com
        If an outbound link is found, add it as a valid backlink, with metagadat(source url, target url, rel attributes, anchor text, context snippet)
        If an outbound link for yourdomain.com wasn't found, add it as a linked mention

        Args:
            search_text(str): the text to search on google
            num_pages(int): the number of pages to search links from
        Returns:
            return_data(dict):
                status(bool): True if the whole process was successfull for all results else false
                return_data(list): a dictionary with 2 items:
                                        extracted_backlinks: a ist of dictionaries that contain valid backlinks data
                                        unlinked_mention: a list of unlinked mentions(brand name mentioned but  no backlink)
                error(str): details of the error if any occured
        """

        def update_region_to_dict_item(dict_item, update_key, update_value):
            try:
                # dict_item[update_key] = update_value

                dict_item.update({update_key: update_value})

                return dict_item
            except:
                return None

        try:
            # site_url = self.url
            # website_netloc = urlparse(site_url).netloc
            website_netloc = tldextract.extract(site_url).domain

            excluded_domains = ReadConfig.get_backlinks_excluded_domains()
            preference = ReadConfig.get_backlinks_search_by_website_or_brand_name()

            if preference == "website":
                preferred = website_netloc
            else:
                preferred = brand_name

            excluded_domains_str = " -site:".join([""] + excluded_domains)
            google_search_text = (
                f'"{preferred}" -site:{website_netloc}{excluded_domains_str}'
            )
            pages_to_search = (
                ReadConfig.get_backlinks_max_number_of_google_pages_to_extract()
            )

            if logger:
                logger.info(f"Searching on google: {google_search_text}")
            status, result_page_links, error = self.get_links_from_google_search_page(
                google_search_text, int(pages_to_search)
            ).values()

            extracted_backlinks = []
            unlinked_mention = []

            
            if status:
                if logger:
                    logger.info(
                        f"Found {len(result_page_links)} results frm google result page"
                    )
                for each_outbound_link in result_page_links:
                    try:
                        if logger:
                            logger.info(f"Checking backlink from {each_outbound_link}")
                        status, soup, error = (
                            self.get_page_soup_using_requests_or_driver(
                                each_outbound_link
                            ).values()
                        )
                        if not status:
                            if logger:
                                logger.error(
                                    f"Error getting data from {each_outbound_link}"
                                )
                        else:
                            status, extracted_data, error = (
                                self.extract_boilerplate_and_body_links_from_soup_with_metadata(
                                    soup, each_outbound_link
                                ).values()
                            )
                            if not status:
                                if logger:
                                    logger.error(
                                        "Error extracting boilerplate and body links from pade source"
                                    )
                            else:
                                boilerplate_region_link_elements = extracted_data[
                                    "boilerplate_surround_links_elements"
                                ]
                                main_region_link_elements = extracted_data[
                                    "main_surround_links_elements"
                                ]

                                status, boilerplate_region_outbound_links, error = (
                                    self.extract_metadata_from_outbound_links_element_with_metadata(
                                        boilerplate_region_link_elements,
                                        each_outbound_link,
                                    ).values()
                                )
                                if status and boilerplate_region_outbound_links:
                                    boilerplate_region_outbound_links = [
                                        update_region_to_dict_item(
                                            item, "source_region", "boilerplate"
                                        )
                                        for item in boilerplate_region_outbound_links
                                    ]

                                status, main_region_outbound_links, error = (
                                    self.extract_metadata_from_outbound_links_element_with_metadata(
                                        main_region_link_elements, each_outbound_link
                                    ).values()
                                )
                                if status and main_region_outbound_links:
                                    main_region_outbound_links = [
                                        update_region_to_dict_item(
                                            item, "source_region", "main"
                                        )
                                        for item in main_region_outbound_links
                                    ]

                                all_outbound_links = (
                                    main_region_outbound_links
                                    + boilerplate_region_outbound_links
                                )

                                # if logger:
                                #     logger.info(f"{len(all_outbound_links)} outbound links found")
                                if all_outbound_links:
                                    valid_brand_backlinks = [
                                        link
                                        for link in all_outbound_links
                                        if tldextract.extract(link["target_url"]).domain
                                        == website_netloc
                                    ]

                                    # link = all_outbound_links[0]

                                    if valid_brand_backlinks:
                                        extracted_backlinks += valid_brand_backlinks
                                        if logger:
                                            logger.info(
                                                f"Extracted {len(valid_brand_backlinks)} valid backlinks from {each_outbound_link}"
                                            )

                                    else:
                                        parsed = urlparse(each_outbound_link)
                                        unlinked_mention_data = {
                                            "source_url": each_outbound_link,
                                            "source_domain": f"{parsed.scheme}://{parsed.netloc}",
                                        }
                                        if logger:
                                            logger.info(
                                                f"Extracted unlinked mention from {each_outbound_link}"
                                            )

                                        unlinked_mention.append(unlinked_mention_data)

                                else:
                                    parsed = urlparse(each_outbound_link)
                                    unlinked_mention_data = {
                                        "source_url": each_outbound_link,
                                        "source_domain": f"{parsed.scheme}://{parsed.netloc}",
                                    }
                                    if logger:
                                        logger.info(
                                            f"Extracted unlinked mention from {each_outbound_link}"
                                        )

                                    unlinked_mention.append(unlinked_mention_data)

                    except Exception as E:
                        if logger:
                            logger.info(f"Unable to extract {each_outbound_link}.")

                if logger:
                    logger.info("Extracted all backlinks from google search page.")
                status = True
                data = {
                    "extracted_backlinks": extracted_backlinks,
                    "unlinked_mention": unlinked_mention,
                }
                error = "NONE"

            else:
                if logger:
                    logger.error(f"Unable to extract backlinks from google search page: Error: {error}")
            

        except Exception as e:
            status = False
            data = False
            error = f"get_outbound_links_from_results_page_for_specific_website:{e}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_brand_from_schema(self, schema_list):
        try:
            brand_name = ""
            for item in schema_list:
                graph = item.get("@graph")
                if graph:
                    for sub_item in graph:
                        try:
                            if sub_item.get("@type") in [
                                "LocalBusiness",
                                "WebSite",
                                "Organization",
                            ]:
                                brand_name = sub_item.get("name")
                                if brand_name:
                                    break
                                else:
                                    continue
                        except:
                            continue

                else:
                    try:
                        if item.get("@type") in [
                            "LocalBusiness",
                            "WebSite",
                            "Organization",
                        ]:
                            brand_name = item.get("name")
                            if brand_name:
                                break
                            else:
                                continue
                    except:
                        continue

                if brand_name:
                    break

            return brand_name

        except:
            return ""

    def extract_telephone_from_schema(self, schema_list):
        try:
            telephone = ""
            for item in schema_list:
                graph = item.get("@graph")
                if graph:
                    for sub_item in graph:
                        try:
                            if sub_item.get("@type") in [
                                "LocalBusiness",
                                "WebSite",
                                "Organization",
                            ]:
                                telephone = sub_item.get("telephone")
                                if telephone:
                                    break
                                else:
                                    continue
                        except:
                            continue

                else:
                    try:
                        if item.get("@type") in [
                            "LocalBusiness",
                            "WebSite",
                            "Organization",
                        ]:
                            telephone = item.get("telephone")
                            if telephone:
                                break
                            else:
                                continue
                    except:
                        continue

                if telephone:
                    break

            return telephone

        except:
            return ""

    def extract_value_from_key_info_from_schema(self, schema_list, key):
        try:
            value = ""
            for item in schema_list:
                if value:
                    break
                graph = item.get("@graph")
                if graph:
                    for sub_item in graph:
                        if value:
                            break
                        try:
                            if sub_item.get("@type").lower() in [
                                "localbusiness",
                                "website",
                                "organization",
                            ]:
                                if not value:
                                    value = sub_item.get(key)
                                    if value:
                                        print(f"found value: {value}")
                                        break
                                    else:
                                        continue
                        except:
                            continue

                else:
                    try:
                        if item.get("@type") in [
                            "LocalBusiness",
                            "WebSite",
                            "Organization",
                        ]:
                            value = item.get(key)
                            if value:
                                break
                            else:
                                continue
                    except:
                        continue

                if value:
                    break

            return value

        except:
            return ""

    def extract_data_from_schema(self, schema):
        """
        Extracts important data from schema
        """
        try:
            brand_name = ""
            telephone = ""
            url = ""

            if len(schema) > 1:
                list_subitems = isinstance(schema[0], list)
            else:
                list_subitems = False

            if list_subitems:
                for each_schema in schema:
                    if not brand_name:
                        brand_name = self.extract_brand_from_schema(each_schema)
                    if not telephone:
                        telephone = self.extract_telephone_from_schema(each_schema)
                    if not url:
                        url = self.extract_value_from_key_info_from_schema(
                            each_schema, "url"
                        )
            else:
                each_schema = schema
                brand_name = self.extract_brand_from_schema(each_schema)
                telephone = self.extract_telephone_from_schema(each_schema)
                url = self.extract_value_from_key_info_from_schema(each_schema, "url")

            status = True
            data = {"brand_name": brand_name, "telephone": telephone, "url": url}
            error = None

        except Exception as e:
            status = False
            data = False
            error = f"extract_data_from_schema:{e}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def get_this_site_backlinks_from_google_search(self):
        """ """
        try:
            status, soup, error = self.get_page_soup_using_requests_or_driver(
                self.url
            ).values()

            # This will be the default brand name if it's not extracted from schema
            brand_name = ""
            if status:
                status, schema, error = self.extract_schema_from_soup(soup).values()
                if status:
                    status, extracted_schema_data, error = (
                        self.extract_data_from_schema(schema).values()
                    )

                    if status and extracted_schema_data.get("brand_name"):
                        brand_name = extracted_schema_data.get("brand_name")
            if not brand_name:
                brand_name = tldextract.extract(self.url).domain

            status, data, error = (
                self.get_outbound_links_from_results_page_for_specific_website(
                    brand_name=brand_name, site_url=self.url
                ).values()
            )

        except Exception as e:
            status = False
            data = False
            error = f"get_outbound_links_from_results_page_for_specific_website:{e}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def get_serp_and_paa_detailed_data_original(
        self, logger, keyword: str = "", number_of_paa_questions: int = 6
    ):
        """
        Performs SERP data and People also Ask data extration from google
        Searches provided keyword and extracts:
            1. AI overview result if present, extracting the text and websites used for the search result
            2. Answer data: google may provide an answer for the search. Extract the text and the website used
            3. Search results: each web result from search page, extracting the website, page title, link, domain, anchor text used
            4. People Also Ask data: extract n number of people also ask results, extracting the question, answer, article title, website name, link, domain

        Args:
            keyword(str) -> the keyword to search on google
            number_of_paa_questions(int): the number of people also ask questions to extract
        Returns:
            status(bool): True if the search was successfull, else false
            data(dict): a nested dictionary with data for every section:
                {
                    "ai_overview_data": {
                                        "ai_overview_text": ai_overview_text,
                                        "ai_overview_links": ai_overview_links,
                                        "error": f"{E}"
                                    },
                    "answer_data": {
                                        "answer_text": answer_text,
                                        "answer_links": answer_links,
                                        "error": error
                                    },
                    "results_page_data": {
                                        "results_page_data": {
                                                        "website_name": website_name,
                                                        "result_title": result_title,
                                                        "result_link": result_link,
                                                        "result_domain": result_domain,
                                                        "result_text": result_text
                                                    },
                                        "error": "NONE"
                                        },
                    "people_also_ask_data": {
                                        "people_also_ask_data": {
                                                        "question": question,
                                                        "answer": answer,
                                                        "article_title": article_title,
                                                        "website_name": website_name,
                                                        "website_link": website_link,
                                                        "website_domain": website_domain
                                                    },
                                        "error": "NONE"
                                    },
                }

            error(str): any error that might have occurred
        """

        # AI_OVERVIEW_RESULTS_ELEMENT = 'div[class="bzXtMb M8OgIe dRpWwb"]'
        AI_OVERVIEW_RESULTS_ELEMENT = 'div[class="YzCcne"]'
        RESULTS_SECTION_ELEMENT = 'div[id="center_col"]'
        EACH_SEARCH_RESULT_ELEMENT = 'div[class="A6K0A"]'
        PEOPLE_ALSO_ASK_ELEMENT = ' div[class="eJH8qe adDDi"]'
        SHOW_MORE_AI_BUTTON = 'div[class="zNsLfb Jzkafd"]'
        SEARCH_RESULT_ANSWER_ELEMENT = 'div[class="A6K0A z4oRIf"]'

        try:
            if logger:
                logger.info("Setting up SERPs driver")
            driver = Drivers.seleniumbase_uc_google_results_driver(Drivers)

            wait_time = ReadConfig.get_serp_driver_wait_time()
            wait = WebDriverWait(driver, wait_time)
            search_str = f"""https://www.google.com/search?q={quote(keyword)}"""
            if logger:
                logger.info("Searched keyword on google")
            driver.get(search_str)

            time.sleep(1)
            html = driver.page_source
            soup = BeautifulSoup(html, "html.parser")

            try:
                # Extract AI OVERVIEW data
                if logger:
                    logger.info("Extracting AI overview data")
                ai_overview_section = soup.select_one(AI_OVERVIEW_RESULTS_ELEMENT)

                if ai_overview_section:
                    unwanted_answer_elements_list = [
                        'span[class="YWpX0d"]',
                        'div[class="F0OfWd"]',
                        'div[class="bzXtMb M8OgIe dRpWwb"]',
                        'div[class="gke0pe"]',
                        "h1",
                    ]
                    for element in unwanted_answer_elements_list:
                        unwanted_element = ai_overview_section.select(element)
                        if unwanted_element:
                            for each_unwanted_element in unwanted_element:
                                # print('bingo')
                                each_unwanted_element.decompose()

                    ai_overview_text = ai_overview_section.get_text(separator="\n")
                    ai_overview_links = list(
                        set([a.get("href") for a in ai_overview_section.select("a")])
                    )

                    ai_overview_data = {
                        "ai_overview_text": ai_overview_text,
                        "ai_overview_links": ai_overview_links,
                        "error": "NONE",
                    }
                    if logger:
                        logger.info("Extracted AI overview data")
                else:
                    if logger:
                        logger.info("AI overview data not present")
                    ai_overview_data = {
                        "ai_overview_text": "",
                        "ai_overview_links": "",
                        "error": "NO AI OVERVIEW DATA AVAILABLE",
                    }

            except Exception as E:
                if logger:
                    logger.error("AI overview data extraction error")
                ai_overview_data = {
                    "ai_overview_text": "",
                    "ai_overview_links": "",
                    "error": f"{E}",
                }

            try:
                if logger:
                    logger.info("Extracting answer text")
                error = "NONE"
                answer_element = soup.select_one(SEARCH_RESULT_ANSWER_ELEMENT)
                if answer_element:
                    ANSWER_HEADER = 'div[class="MDY31c"]'

                    unwanted_answer_elements_list = [
                        'div[class="r2VLS"]',
                        'div[class="BUX91"]',
                        'div[class="gbAFme"]',
                        'div[class="VfL2Y LRZwuc"]',
                        'div[class="YB4h9 ky4hfd"]',
                    ]
                    for element in unwanted_answer_elements_list:
                        unwanted_element = answer_element.select(element)
                        if unwanted_element:
                            for each_unwanted_element in unwanted_element:
                                each_unwanted_element.decompose()

                    answer_text = answer_element.select_one(ANSWER_HEADER).text
                    try:
                        answer_links = [
                            a.get("href") for a in answer_element.select("a")
                        ]

                    except Exception as E:
                        answer_links = []
                        error = E

                    answer_data = {
                        "answer_text": answer_text,
                        "answer_links": answer_links,
                        "error": error,
                    }
                    if logger:
                        logger.info("Extracted answer text data")
                else:
                    if logger:
                        logger.info("No answer text data")
                    answer_data = {
                        "answer_text": "",
                        "answer_links": [],
                        "error": "NO ANSWER DATA AVAILABLE",
                    }

            except Exception as E:
                if logger:
                    logger.info("No answer text data")
                answer_data = {"answer_text": "", "answer_links": [], "error": E}

            def parse_each_result(each_result_object):
                RESULT_BUSINESS_NAME_ELEMENT = 'span[class="VuuXrf"]'
                RESULT_TITLE_ELEMENT = "h3"
                RESULT_LINK_ELEMENT = 'a[class="zReHs"]'
                TEXT_ELEMENT = 'div[class="kb0PBd A9Y9g"]'

                website_name = ""
                result_title = ""
                result_link = ""
                result_domain = ""
                result_text = ""

                try:
                    website_name = each_result_object.select_one(
                        RESULT_BUSINESS_NAME_ELEMENT
                    ).text
                    result_title = each_result_object.select_one(
                        RESULT_TITLE_ELEMENT
                    ).text
                    result_link = each_result_object.select_one(
                        RESULT_LINK_ELEMENT
                    ).get("href")
                    result_domain = urlparse(result_link).netloc
                    result_text = each_result_object.select_one(TEXT_ELEMENT).text
                except:
                    pass

                return {
                    "website_name": website_name,
                    "result_title": result_title,
                    "result_link": result_link,
                    "result_domain": result_domain,
                    "result_text": result_text,
                }

            try:
                if logger:
                    logger.info("Extracting results on first page")

                main_section = soup.select_one(RESULTS_SECTION_ELEMENT)

                if main_section:
                    results_list = main_section.select(EACH_SEARCH_RESULT_ELEMENT)

                    results_list = [
                        i
                        for i in results_list
                        if not (
                            i.select(PEOPLE_ALSO_ASK_ELEMENT)
                            or i.select(SEARCH_RESULT_ANSWER_ELEMENT)
                        )
                    ]

                    results_data = []

                    rank = 1
                    if results_list:
                        for each_result in results_list:
                            parsed_data = parse_each_result(each_result)

                            if parsed_data["result_link"]:
                                parsed_data["rank"] = rank
                                results_data.append(parsed_data)
                                rank += 1

                    search_results_data = {
                        "results_page_data": results_data,
                        "error": "NONE",
                    }
                    if logger:
                        logger.info("Extracted first page results")
                else:
                    if logger:
                        logger.error("NO DATA FOR SEARCH RESULTS")
                    search_results_data = {
                        "results_page_data": "",
                        "error": "NO DATA FOR SEARCH RESULTS",
                    }

            except Exception as E:
                if logger:
                    logger.error("NO DATA FOR SEARCH RESULTS")
                search_results_data = {"results_page_data": [], "error": E}

            # PEOPLE_ALSO_ASK
            def parse_pople_also_ask_elements(paa_element):
                QUESTION_ELEMENT = 'span[class="CSkcDe"]'
                ANSWER_ELEMENT = 'div[class="wDYxhc"]'
                ARTICLE_TITLE = "h3"
                WEBSITE_NAME = 'span[class="VuuXrf"]'
                WEBSITE_LINK = 'a[class="zReHs"]'

                question = ""
                answer = ""
                article_title = ""
                website_name = ""
                website_link = ""
                website_domain = ""

                try:
                    question = paa_element.select_one(QUESTION_ELEMENT).text
                    answer = paa_element.select_one(ANSWER_ELEMENT).get_text()
                    article_title = paa_element.select_one(ARTICLE_TITLE).text
                    website_name = paa_element.select_one(WEBSITE_NAME).text
                    website_link = paa_element.select_one(WEBSITE_LINK).get("href")
                    website_domain = urlparse(website_link).netloc
                except:
                    pass

                return {
                    "question": question,
                    "answer": answer,
                    "article_title": article_title,
                    "website_name": website_name,
                    "website_link": website_link,
                    "website_domain": website_domain,
                }

            try:
                if logger:
                    logger.info("Extracting People Also Ask data")
                PEOPLE_ALSO_ASK_SELENIUM_ELEMENT = (
                    By.CSS_SELECTOR,
                    'div[class="cUnQKe"]',
                )
                EXPAND_QUESTION_BUTTON_ELEMENT = (
                    By.CSS_SELECTOR,
                    'div[class="p8Jhnd"]',
                )
                EACH_PAA_QUESTION_ELEMENT = 'div[jsname="yEVEwb"]'

                people_also_ask_data = []

                last_opened_question = 0
                last_unopened_question = number_of_paa_questions + 3
                while len(people_also_ask_data) < number_of_paa_questions:
                    people_also_ask_element = wait.until(
                        EC.presence_of_element_located(PEOPLE_ALSO_ASK_SELENIUM_ELEMENT)
                    )

                    for each_button in range(
                        last_opened_question, last_unopened_question
                    ):
                        all_buttons = wait.until(
                            EC.visibility_of_all_elements_located(
                                EXPAND_QUESTION_BUTTON_ELEMENT
                            )
                        )
                        Drivers.click_a_button_element(
                            driver=driver, button_element=all_buttons[each_button]
                        )

                    last_opened_question = last_unopened_question

                    people_also_ask_element = wait.until(
                        EC.presence_of_element_located(PEOPLE_ALSO_ASK_SELENIUM_ELEMENT)
                    )

                    people_also_ask_soup = BeautifulSoup(
                        people_also_ask_element.get_attribute("outerHTML"),
                        "html.parser",
                    )

                    all_paa_questions = people_also_ask_soup.select(
                        EACH_PAA_QUESTION_ELEMENT
                    )

                    for paa_element in all_paa_questions:
                        paa_data = parse_pople_also_ask_elements(paa_element)
                        if (
                            paa_data["answer"]
                            and paa_data["website_link"]
                            and paa_data["website_domain"]
                        ):
                            people_also_ask_data.append(paa_data)

                        if len(people_also_ask_data) >= number_of_paa_questions:
                            break

                    if len(people_also_ask_data) < number_of_paa_questions:
                        last_unopened_question += (
                            number_of_paa_questions - len(people_also_ask_data)
                        ) + 5
                    else:
                        break

                people_also_ask_data = {
                    "people_also_ask_data": people_also_ask_data,
                    "error": "NONE",
                }
                if logger:
                    logger.info("Successfully extracted People Also Ask data")
            except Exception as e:
                if logger:
                    logger.error("Error extracting People Also Ask data")
                people_also_ask_data = {"people_also_ask_data": [], "error": e}

            data = {
                "ai_overview_data": ai_overview_data,
                "answer_data": answer_data,
                "results_page_data": search_results_data,
                "people_also_ask_data": people_also_ask_data,
            }
            status = True
            error = "NONE"

        except Exception as E:
            if logger:
                logger.error("Error Extracting SERP DATA")
            status = False
            data = False
            error = f": Exception -> {E}"

        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def serps_analysis(cls):
        """
        Performs SERP data and People also Ask data extration from google
        Searches provided keyword and extracts:
            1. AI overview result if present, extracting the text and websites used for the search result
            2. Answer data: google may provide an answer for the search. Extract the text and the website used
            3. Search results: each web result from search page, extracting the website, page title, link, domain, anchor text used
            4. People Also Ask data: extract n number of people also ask results, extracting the question, answer, article title, website name, link, domain

        Args:
            keyword(str) -> the keyword to search on google
            number_of_paa_questions(int): the number of people also ask questions to extract
        Returns:
            status(bool): True if the search was successfull, else false
            data(dict): a nested dictionary for each keyword with data for every section:
                "searched_keyword": {
                    "ai_overview_data": {
                                        "ai_overview_text": ai_overview_text,
                                        "ai_overview_links": ai_overview_links,
                                        "error": f"{E}"
                                    },
                    "answer_data": {
                                        "answer_text": answer_text,
                                        "answer_links": answer_links,
                                        "error": error
                                    },
                    "results_page_data": {
                                        "results_page_data": {
                                                        "website_name": website_name,
                                                        "result_title": result_title,
                                                        "result_link": result_link,
                                                        "result_domain": result_domain,
                                                        "result_text": result_text
                                                    },
                                        "error": "NONE"
                                        },
                    "people_also_ask_data": {
                                        "people_also_ask_data": {
                                                        "question": question,
                                                        "answer": answer,
                                                        "article_title": article_title,
                                                        "website_name": website_name,
                                                        "website_link": website_link,
                                                        "website_domain": website_domain
                                                    },
                                        "error": "NONE"
                                    },
                }

            error(str): any error that might have occurred
        """
        # cls = CrawlerFuncs()

        # AI_OVERVIEW_RESULTS_ELEMENT = 'div[class="bzXtMb M8OgIe dRpWwb"]'
        AI_OVERVIEW_RESULTS_ELEMENT = 'div[class="YzCcne"]'
        RESULTS_SECTION_ELEMENT = 'div[id="center_col"]'
        EACH_SEARCH_RESULT_ELEMENT = 'div[class="A6K0A"]'
        PEOPLE_ALSO_ASK_ELEMENT = ' div[class="eJH8qe adDDi"]'
        SHOW_MORE_AI_BUTTON = 'div[class="zNsLfb Jzkafd"]'
        SEARCH_RESULT_ANSWER_ELEMENT = 'div[class="A6K0A z4oRIf"]'

        try:
            logger = CustomLog("SERPs").get_logger()
            if logger:
                logger.info("Setting up SERPs driver")

            extracted_serps_data = {}

            driver = Drivers.seleniumbase_uc_google_results_driver(Drivers)

            wait_time = ReadConfig.get_serp_driver_wait_time()
            wait = WebDriverWait(driver, wait_time)

            # Get keywords and number of PAA questins to expand for each keyword
            keywords = ReadConfig.get_serp_keywords()
            number_of_paa_questions = ReadConfig.get_serp_paa_questions_to_expand()
            serp_max_retries = 3
            error_times = 0

            extraction_completed = False

            keyword = keywords[0]
            while extraction_completed is False:
                try:
                    search_str = f"""https://www.google.com/search?q={quote(keyword)}"""
                    if logger:
                        logger.info("Searched keyword on google")
                    driver.get(search_str)

                    time.sleep(1)
                    html = driver.page_source
                    soup = BeautifulSoup(html, "html.parser")

                    try:
                        # Extract AI OVERVIEW data
                        if logger:
                            logger.info("Extracting AI overview data")
                        ai_overview_section = soup.select_one(
                            AI_OVERVIEW_RESULTS_ELEMENT
                        )

                        if ai_overview_section:
                            unwanted_answer_elements_list = [
                                'span[class="YWpX0d"]',
                                'div[class="F0OfWd"]',
                                'div[class="bzXtMb M8OgIe dRpWwb"]',
                                'div[class="gke0pe"]',
                                "h1",
                            ]
                            for element in unwanted_answer_elements_list:
                                unwanted_element = ai_overview_section.select(element)
                                if unwanted_element:
                                    for each_unwanted_element in unwanted_element:
                                        # print('bingo')
                                        each_unwanted_element.decompose()

                            ai_overview_text = ai_overview_section.get_text(
                                separator="\n"
                            )
                            ai_overview_links = list(
                                set(
                                    [
                                        a.get("href")
                                        for a in ai_overview_section.select("a")
                                    ]
                                )
                            )

                            ai_overview_data = {
                                "ai_overview_text": ai_overview_text,
                                "ai_overview_links": ai_overview_links,
                                "error": "NONE",
                            }
                            if logger:
                                logger.info("Extracted AI overview data")
                        else:
                            if logger:
                                logger.info("AI overview data not present")
                            ai_overview_data = {
                                "ai_overview_text": "",
                                "ai_overview_links": "",
                                "error": "NO AI OVERVIEW DATA AVAILABLE",
                            }

                    except Exception as E:
                        if logger:
                            logger.error("AI overview data extraction error")
                        ai_overview_data = {
                            "ai_overview_text": "",
                            "ai_overview_links": "",
                            "error": f"{E}",
                        }

                    try:
                        if logger:
                            logger.info("Extracting answer text")
                        error = "NONE"
                        answer_element = soup.select_one(SEARCH_RESULT_ANSWER_ELEMENT)
                        if answer_element:
                            ANSWER_HEADER = 'div[class="MDY31c"]'

                            unwanted_answer_elements_list = [
                                'div[class="r2VLS"]',
                                'div[class="BUX91"]',
                                'div[class="gbAFme"]',
                                'div[class="VfL2Y LRZwuc"]',
                                'div[class="YB4h9 ky4hfd"]',
                            ]
                            for element in unwanted_answer_elements_list:
                                unwanted_element = answer_element.select(element)
                                if unwanted_element:
                                    for each_unwanted_element in unwanted_element:
                                        each_unwanted_element.decompose()

                            answer_text = answer_element.select_one(ANSWER_HEADER).text
                            try:
                                answer_links = [
                                    a.get("href") for a in answer_element.select("a")
                                ]

                            except Exception as E:
                                answer_links = []
                                error = E

                            answer_data = {
                                "answer_text": answer_text,
                                "answer_links": answer_links,
                                "error": error,
                            }
                            if logger:
                                logger.info("Extracted answer text data")
                        else:
                            if logger:
                                logger.info("No answer text data")
                            answer_data = {
                                "answer_text": "",
                                "answer_links": [],
                                "error": "NO ANSWER DATA AVAILABLE",
                            }

                    except Exception as E:
                        if logger:
                            logger.info("No answer text data")
                        answer_data = {
                            "answer_text": "",
                            "answer_links": [],
                            "error": E,
                        }

                    def parse_each_result(each_result_object):
                        RESULT_BUSINESS_NAME_ELEMENT = 'span[class="VuuXrf"]'
                        RESULT_TITLE_ELEMENT = "h3"
                        RESULT_LINK_ELEMENT = 'a[class="zReHs"]'
                        TEXT_ELEMENT = 'div[class="kb0PBd A9Y9g"]'

                        website_name = ""
                        result_title = ""
                        result_link = ""
                        result_domain = ""
                        result_text = ""

                        try:
                            website_name = each_result_object.select_one(
                                RESULT_BUSINESS_NAME_ELEMENT
                            ).text
                            result_title = each_result_object.select_one(
                                RESULT_TITLE_ELEMENT
                            ).text
                            result_link = each_result_object.select_one(
                                RESULT_LINK_ELEMENT
                            ).get("href")
                            result_domain = urlparse(result_link).netloc
                            result_text = each_result_object.select_one(
                                TEXT_ELEMENT
                            ).text
                        except:
                            pass

                        return {
                            "website_name": website_name,
                            "result_title": result_title,
                            "result_link": result_link,
                            "result_domain": result_domain,
                            "result_text": result_text,
                        }

                    try:
                        if logger:
                            logger.info("Extracting results on first page")

                        main_section = soup.select_one(RESULTS_SECTION_ELEMENT)

                        if main_section:
                            results_list = main_section.select(
                                EACH_SEARCH_RESULT_ELEMENT
                            )

                            results_list = [
                                i
                                for i in results_list
                                if not (
                                    i.select(PEOPLE_ALSO_ASK_ELEMENT)
                                    or i.select(SEARCH_RESULT_ANSWER_ELEMENT)
                                )
                            ]

                            results_data = []

                            rank = 1
                            if results_list:
                                for each_result in results_list:
                                    parsed_data = parse_each_result(each_result)

                                    if parsed_data["result_link"]:
                                        parsed_data["rank"] = rank
                                        results_data.append(parsed_data)
                                        rank += 1

                            search_results_data = {
                                "results_page_data": results_data,
                                "error": "NONE",
                            }
                            if logger:
                                logger.info("Extracted first page results")
                        else:
                            if logger:
                                logger.error("NO DATA FOR SEARCH RESULTS")
                            search_results_data = {
                                "results_page_data": "",
                                "error": "NO DATA FOR SEARCH RESULTS",
                            }

                    except Exception as E:
                        if logger:
                            logger.error("NO DATA FOR SEARCH RESULTS")
                        search_results_data = {"results_page_data": [], "error": E}

                    # PEOPLE_ALSO_ASK
                    def parse_pople_also_ask_elements(paa_element):
                        QUESTION_ELEMENT = 'span[class="CSkcDe"]'
                        ANSWER_ELEMENT = 'div[class="wDYxhc"]'
                        ARTICLE_TITLE = "h3"
                        WEBSITE_NAME = 'span[class="VuuXrf"]'
                        WEBSITE_LINK = 'a[class="zReHs"]'

                        question = ""
                        answer = ""
                        article_title = ""
                        website_name = ""
                        website_link = ""
                        website_domain = ""

                        try:
                            question = paa_element.select_one(QUESTION_ELEMENT).text
                            answer = paa_element.select_one(ANSWER_ELEMENT).get_text()
                            article_title = paa_element.select_one(ARTICLE_TITLE).text
                            website_name = paa_element.select_one(WEBSITE_NAME).text
                            website_link = paa_element.select_one(WEBSITE_LINK).get(
                                "href"
                            )
                            website_domain = urlparse(website_link).netloc
                        except:
                            pass

                        return {
                            "question": question,
                            "answer": answer,
                            "article_title": article_title,
                            "website_name": website_name,
                            "website_link": website_link,
                            "website_domain": website_domain,
                        }

                    try:
                        if logger:
                            logger.info("Extracting People Also Ask data")
                        PEOPLE_ALSO_ASK_SELENIUM_ELEMENT = (
                            By.CSS_SELECTOR,
                            'div[class="cUnQKe"]',
                        )
                        EXPAND_QUESTION_BUTTON_ELEMENT = (
                            By.CSS_SELECTOR,
                            'div[class="p8Jhnd"]',
                        )
                        EACH_PAA_QUESTION_ELEMENT = 'div[jsname="yEVEwb"]'

                        people_also_ask_data = []

                        last_opened_question = 0
                        last_unopened_question = number_of_paa_questions + 3
                        while len(people_also_ask_data) < number_of_paa_questions:
                            people_also_ask_element = wait.until(
                                EC.presence_of_element_located(
                                    PEOPLE_ALSO_ASK_SELENIUM_ELEMENT
                                )
                            )

                            for each_button in range(
                                last_opened_question, last_unopened_question
                            ):
                                all_buttons = wait.until(
                                    EC.visibility_of_all_elements_located(
                                        EXPAND_QUESTION_BUTTON_ELEMENT
                                    )
                                )
                                Drivers.click_a_button_element(
                                    driver=driver,
                                    button_element=all_buttons[each_button],
                                )

                            last_opened_question = last_unopened_question

                            people_also_ask_element = wait.until(
                                EC.presence_of_element_located(
                                    PEOPLE_ALSO_ASK_SELENIUM_ELEMENT
                                )
                            )

                            people_also_ask_soup = BeautifulSoup(
                                people_also_ask_element.get_attribute("outerHTML"),
                                "html.parser",
                            )

                            all_paa_questions = people_also_ask_soup.select(
                                EACH_PAA_QUESTION_ELEMENT
                            )

                            for paa_element in all_paa_questions:
                                paa_data = parse_pople_also_ask_elements(paa_element)
                                if (
                                    paa_data["answer"]
                                    and paa_data["website_link"]
                                    and paa_data["website_domain"]
                                ):
                                    people_also_ask_data.append(paa_data)

                                if len(people_also_ask_data) >= number_of_paa_questions:
                                    break

                            if len(people_also_ask_data) < number_of_paa_questions:
                                last_unopened_question += (
                                    number_of_paa_questions - len(people_also_ask_data)
                                ) + 5
                            else:
                                break

                        people_also_ask_data = {
                            "people_also_ask_data": people_also_ask_data,
                            "error": "NONE",
                        }
                        if logger:
                            logger.info("Successfully extracted People Also Ask data")
                    except Exception as e:
                        if logger:
                            logger.error("Error extracting People Also Ask data")
                        people_also_ask_data = {"people_also_ask_data": [], "error": e}

                    data = {
                        "ai_overview_data": ai_overview_data,
                        "answer_data": answer_data,
                        "results_page_data": search_results_data,
                        "people_also_ask_data": people_also_ask_data,
                    }

                    extracted_serps_data[keyword] = data
                    keywords.remove(keyword)
                    if keywords:
                        keyword = keywords[0]
                        time.sleep(1)
                    else:
                        extraction_completed = True
                        break

                except:
                    error_times += 1
                    if error_times > serp_max_retries:
                        extraction_completed = True
                    try:
                        driver.close
                    except:
                        pass

                    try:
                        driver = Drivers.seleniumbase_uc_google_results_driver(Drivers)
                    except:
                        pass

            status = True
            error = "NONE"
            if data and status:
                try:
                    if logger:
                        logger.info("Saving the extracted SERPs data into the database")

                    db_logger = CustomLog("SERPs-DATABASE").get_logger()

                    database = DatabaseInserter(
                        serp_data=extracted_serps_data, logger=db_logger
                    )
                    database.insert_serp_data_into_database()
                    print("SERPs COMPLETED SUCCESSFULLY")

                except Exception as E:
                    if logger:
                        logger.error("Error saving extracted SERP DATA into db")

        except Exception as E:
            if logger:
                logger.error("Error Extracting SERP DATA")
            status = False
            data = False
            error = f": Exception -> {E}"

        finally:
            try:
                driver.quit()
            except:
                pass

        return_data = {"status": status, "data": extracted_serps_data, "error": error}

        return return_data

    def store_snapshot(self, soup: BeautifulSoup, name: str):
        """
        Store a snapshot of a BeautifulSoup object as HTML.
        """
        try:
            path = os.path.join(ReadConfig.get_hot_snaphots_dir(), name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(soup.prettify())

            status = True
            data = ""
            error = "NONE"
        except Exception as E:
            status = False
            data = []
            error = f"store_snapshot: Exception : -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def fetch_snapshot(self, name: str) -> BeautifulSoup:
        """
        Fetch a stored HTML snapshot and return as BeautifulSoup object.
        """
        try:
            path = os.path.join(ReadConfig.get_hot_snaphots_dir(), name)
            # sort by date
            if not os.path.exists(path):
                error = f"No snapshot found with name '{name}'"
            with open(path, "r", encoding="utf-8") as f:
                html = f.read()

            status = True
            data = BeautifulSoup(html, "html.parser")
            error = "NONE"
        except Exception as E:
            status = False
            data = []
            error = f"store_snapshot: Exception : -> {E}"

        return_data = {"status": status, "data": data, "error": error}

        return return_data

    def compute_changes(self, old_soup: BeautifulSoup, new_soup: BeautifulSoup) -> dict:
        """
        Compute differences between two BeautifulSoup objects' HTML structures.
        Returns a unified diff text.
        """
        try:
            text1 = set(old_soup.get_text(separator=' ', strip=True).split())
            text2 = set(new_soup.get_text(separator=' ', strip=True).split())

            # Compute differences
            added = list(text2 - text1)
            removed = list(text1 - text2)
            
            diff_text = {
                        "added_text": added,
                        "removed_text": removed
                    }

            # old_html = old_soup.prettify().splitlines()
            # new_html = new_soup.prettify().splitlines()

            # diff = difflib.unified_diff(
            #     old_html,
            #     new_html,
            #     fromfile="old_snapshot",
            #     tofile="new_snapshot",
            #     lineterm="",
            # )

            # diff_text = "\n".join(diff)

            if diff_text:
                status = True
                data = diff_text or "No changes detected."
                error = "NONE"
            else:
                status = False
                data = "No human readable changes detected."
                error = "No human readable changes detected"

        except Exception as E:
            status = False
            data = ""
            error = f"compute_changes: Exception : -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data

    def extract_citations_guide_data_from_soup(cls, soup, page_url=None):
        """

        Extract bu siness info (address, phone, canonical, domain, business_name)
        from JSON-LD schema (preferred) or fallback from page text/meta.
        Returns a dict of lists.

        """
        try:
            # data = {
            #     "phone_numbers": [],
            #     "addresses": [],
            #     "canonical": [],
            #     "domain": [],
            #     "business_names": [],
            # }

            # text = soup.get_text(separator="\n", strip=True)

            # # --- PHONE NUMBERS ---
            # phone_pattern = re.compile(r"(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})")
            # phones = list(set(phone_pattern.findall(text)))
            # data["phone_numbers"] = phones

            # # --- ADDRESSES ---
            # # # US-style address detection: number + street + city + state + zip
            # # address_pattern = re.compile(
            # #     r"\d{1,5}\s+[\w\s.,-]+(?:Street|St|Avenue|Ave|Boulevard|Blvd|Road|Rd|Drive|Dr|Way|Lane|Ln|Court|Ct|Circle|Cir|Highway|Hwy)[\w\s.,-]+?(?:[A-Z][a-z]+,\s*[A-Z]{2}\s*\d{5})",
            # #     re.MULTILINE,
            # # )
            # # addresses = list(set(address_pattern.findall(text)))
            # # data["addresses"] = addresses
            # lines = [l.strip() for l in text.splitlines() if l.strip()]
            # addresses = []
            # buffer = []
            # for line in lines:
            #     # likely a city/state/zip line
            #     if re.search(r'\b[A-Z]{2}\b\s*\d{5}', line):
            #         buffer.append(line)
            #         addresses.append(", ".join(buffer))
            #         buffer = []
            #     elif re.search(r'\d{1,5}\s+\w+', line):  # line starts like an address
            #         buffer = [line]
            #     elif buffer and not re.search(r'\(\d{3}\)\s*\d{3}-\d{4}', line):  # line might be continuation
            #         buffer.append(line)
            # data["addresses"] = addresses

            # # --- CANONICAL URL ---
            # canonical_tag = soup.find("link", rel="canonical")
            # if canonical_tag and canonical_tag.get("href"):
            #     canonical = canonical_tag["href"]
            # else:
            #     canonical = page_url
            # if canonical:
            #     data["canonical"].append(canonical)

            # # --- DOMAIN ---
            # if canonical:
            #     ext = tldextract.extract(canonical)
            #     domain = f"{ext.domain}.{ext.suffix}" if ext.suffix else ext.domain
            #     data["domain"].append(domain)
            # elif page_url:
            #     ext = tldextract.extract(page_url)
            #     domain = f"{ext.domain}.{ext.suffix}" if ext.suffix else ext.domain
            #     data["domain"].append(domain)

            # --- BUSINESS NAME ---
            # Try <title>, <meta property="og:site_name">, and <meta name="og:title">
            # name_candidates = []
            # title_tag = soup.find("title")
            # if title_tag and title_tag.get_text(strip=True):
            #     name_candidates.append(title_tag.get_text(strip=True))

            # for meta_name in ["og:site_name"]:
            #     meta_tag = soup.find("meta", property=meta_name) or soup.find(
            #         "meta", attrs={"name": meta_name}
            #     )
            #     if meta_tag and meta_tag.get("content"):
            #         name_candidates.append(meta_tag["content"].strip())

            # # Deduplicate and keep the cleanest version
            # business_name = list(set(name_candidates))
            # data["business_names"] = business_name

            data = {
                "phone_numbers": [],
                "addresses": [],
                "canonical": [],
                "domain": [],
                "business_names": [],
            }

            # --- 1️⃣ Extract from JSON-LD scripts ---
            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    json_data = json.loads(script.string)
                except Exception:
                    continue

                # Sometimes it's a list of dicts
                json_objects = json_data if isinstance(json_data, list) else [json_data]

                for obj in json_objects:
                    # Business name
                    name = obj.get("name")
                    if name:
                        data["business_names"].append(name)

                    # Phone
                    phone = obj.get("telephone") or obj.get("contactPoint", {}).get(
                        "telephone"
                    )
                    if phone:
                        data["phone_numbers"].append(phone)

                    # Address extraction
                    addr_obj = obj.get("address")
                    if isinstance(addr_obj, dict):
                        parts = [
                            addr_obj.get("streetAddress"),
                            addr_obj.get("addressLocality"),
                            addr_obj.get("addressRegion"),
                            addr_obj.get("postalCode"),
                            addr_obj.get("addressCountry"),
                        ]
                        address = ", ".join([p for p in parts if p])
                        if address:
                            data["addresses"].append(address)
                    elif isinstance(addr_obj, str):
                        data["addresses"].append(addr_obj)

            # Fallback to text for phones if none found
            if not data["phone_numbers"]:
                text = soup.get_text(" ", strip=True)
                phone_pattern = re.compile(r"\(?\b\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")
                phones = list(set(phone_pattern.findall(text)))
                data["phone_numbers"] = phones

            # Canonical
            canonical_tag = soup.find("link", rel="canonical")
            if canonical_tag and canonical_tag.get("href"):
                canonical = canonical_tag["href"]
                data["canonical"].append(canonical)
            elif page_url:
                data["canonical"].append(page_url)

            #  Domain
            domain_source = data["canonical"][0] if data["canonical"] else page_url
            if domain_source:
                ext = tldextract.extract(domain_source)
                domain = f"{ext.domain}.{ext.suffix}" if ext.suffix else ext.domain
                data["domain"].append(domain)

            # --- BUSINESS NAME ---
            # Try <title>, <meta property="og:site_name">, and <meta name="og:title">
            name_candidates = []
            title_tag = soup.find("title")
            if title_tag and title_tag.get_text(strip=True):
                name_candidates.append(title_tag.get_text(strip=True))

            for meta_name in ["og:site_name"]:
                meta_tag = soup.find("meta", property=meta_name) or soup.find(
                    "meta", attrs={"name": meta_name}
                )
                if meta_tag and meta_tag.get("content"):
                    name_candidates.append(meta_tag["content"].strip())

            # Deduplicate and keep the cleanest version
            business_name = list(set(name_candidates))
            data["business_names"] = business_name

            # Clean up lists (deduplicate and strip) ---
            for key in data:
                data[key] = list({v.strip() for v in data[key] if v})

            status = True
            error = "NONE"

        except Exception as E:
            status = False
            data = {}
            error = f"extract_citations_guide_data_from_soup: Exception : -> {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data


class Crawler:
    def __init__(self, url: str):
        self.domain = tldextract.extract(url).top_domain_under_public_suffix
        self.url = f"https://{self.domain}"
        self.website_data = {}
        self.all_webpages_data = []
        self.crawlerfunctions = CrawlerFuncs(self.url)
        self.logger = CustomLog(self.domain).get_logger()

        self.logger.info(f"A crawler instance for {self.url} created successfully")

    def get_sitemap_robots_and_rss_data(self):
        """
        Gets sitemap data, robots.txt data, and rss data
        """
        raw_robots_txt = ""
        robots_txt_formatted_data = ""
        sitemap_data = ""
        rss_data = ""

        try:
            self.logger.info("Getting robots.txt, sitemap and rss data")

            robots_data = self.crawlerfunctions.get_and_parse_robots_txt_file()
            if robots_data["status"]:
                # robots file found. Extract its data
                self.logger.info(
                    "robots.txt file found. Extracting content and checking for sitemap data url"
                )

                raw_robots_txt = robots_data["data"]["raw_robots_txt"]
                robots_txt_formatted_data = robots_data["data"]["formatted_result"]
                sitemap_url_list = robots_txt_formatted_data.get("sitemaps")

                if sitemap_url_list:
                    self.logger.info("Sitemap link found. Extracting sitemap data")
                    extracted_sitemap_data = self.crawlerfunctions.extract_sitemap_data_if_nested_or_not_using_curl_requests_and_xml_url_list(
                        sitemap_url_list
                    )
                    if extracted_sitemap_data["status"]:
                        self.logger.info("sitemap data extracted successfully!")
                        sitemap_data = extracted_sitemap_data["data"].to_dict(
                            orient="records",
                        )
                    else:
                        self.logger.error(
                            f"Sitemap data NOT extracted!: {extracted_sitemap_data['error']}"
                        )
                else:
                    self.logger.info(
                        "Sitemap link not found in robots.txt. Extracting using normal sitemap endpoints"
                    )

                    extracted_sitemap_data = (
                        self.crawlerfunctions.get_sitemap_from_normal_sitemap_endpoint()
                    )
                    if extracted_sitemap_data["status"]:
                        self.logger.info("sitemap data extracted successfully!")
                        sitemap_data = extracted_sitemap_data["data"].to_dict(
                            orient="records"
                        )
                    else:
                        self.logger.error(
                            f"Sitemap data NOT extracted!: ({extracted_sitemap_data['error']})"
                        )
            else:
                self.logger.error(
                    f"Unable to extract robots.txt file : Error -> {robots_data['error']}"
                )
                self.logger.info(
                    "Extracting sitemap data using normal sitemap endpoints"
                )

                extracted_sitemap_data = (
                    self.crawlerfunctions.get_sitemap_from_normal_sitemap_endpoint()
                )
                if extracted_sitemap_data["status"]:
                    self.logger.info("sitemap data extracted successfully!")
                    sitemap_data = extracted_sitemap_data["data"].to_dict(
                        orient="records"
                    )
                else:
                    self.logger.error(
                        f"Sitemap data NOT extracted!: {extracted_sitemap_data['error']}"
                    )

            ## INFO
            extracted_rss_data = (
                self.crawlerfunctions.get_feed_data_using_feed_endpoint()
            )
            if extracted_rss_data["status"]:
                rss_data = extracted_rss_data["data"]
                self.logger.info("rss data extracted successfully using feed endpoint")
            else:
                self.logger.info(
                    "Unable to extract rss data using feed endpoint. Extracting by checking feed url from page source"
                )
                extracted_rss_data = (
                    self.crawlerfunctions.get_feed_data_from_page_source()
                )
                if extracted_rss_data["status"]:
                    rss_data = extracted_rss_data["data"]
                    self.logger.info(
                        "rss data extracted successfully using feed endpoint"
                    )
                else:
                    self.logger.error(
                        "Unable to extract rss data using endpoint or page source. RSS DATA UNAVAILABLE"
                    )

        except Exception as E:
            self.logger.error(
                f"Unexpected error occurred when geting robots, sitemap and feed data: {E}"
            )

        self.website_data["site_url"] = self.url
        self.website_data["site_domain"] = self.domain
        self.website_data["robots_txt_raw_data"] = raw_robots_txt
        self.website_data["robots_txt_formatted_data"] = robots_txt_formatted_data
        self.website_data["sitemap_data"] = sitemap_data
        self.website_data["rss_data"] = rss_data

    def get_webpages_to_be_crawled(self):
        """
        Extracts the top n websites to be crawled by the crawler
        """
        try:
            self.logger.info("Extracting webpages to be crawled for this website")
            self.logger.info("Reading crawling preferences from config file")
            number_of_page_per_site = (
                ReadConfig.get_crawler_preferences_number_of_page_per_site()
            )
            webpages_presedence_preference = (
                ReadConfig.get_crawler_preferences_webpages_presedence_preference()
            )
            number_of_concurrent_webpages = (
                ReadConfig.get_crawler_preferences_number_of_concurrent_webpages()
            )

            pages_to_extract = []
            self.logger.info("Getting homepage soup")
            homepage_soup = (
                self.crawlerfunctions.get_page_soup_using_requests_or_driver(self.url)
            )
            if homepage_soup["status"]:
                self.logger.info(
                    "Successfully got html soup for the homepage. Extracting nav links"
                )
                extracted_nav_links = self.crawlerfunctions.extract_links_in_nav_tag(
                    self.url, homepage_soup["data"]
                )
                if extracted_nav_links["status"]:
                    self.logger.info(
                        "Successfully extracted nav links in navigation. Proceeding to classify the links"
                    )
                    classified_link = self.crawlerfunctions.classify_page_type(
                        extracted_nav_links["data"]
                    )
                    if classified_link["status"]:
                        self.logger.info(
                            "Successfully classified the links. Sorting and selecting pages based on the set crawler preferences"
                        )
                        df = pd.DataFrame(
                            classified_link["data"], index=["category"]
                        ).T.reset_index()
                        df = df[df.category != "homepage"].reset_index(drop=True)
                        df.loc[len(df), :] = [self.url, "homepage"]
                        df["category"] = pd.Categorical(
                            df["category"],
                            categories=webpages_presedence_preference,
                            ordered=True,
                        )
                        df = df.sort_values(["category", "index"], na_position="last")
                        df = df.dropna()

                        if len(df) > 1:
                            if len(df) > len(webpages_presedence_preference):
                                pages_to_extract = list(
                                    df.drop_duplicates("category")["index"].values
                                )
                                self.logger.info(
                                    f"Successfully sorted and selected desired webpages to crawl. Number of webpages found: {len(pages_to_extract)}. Links: {pages_to_extract}"
                                )
                            else:
                                pages_to_extract = list(df["index"].values)
                                self.logger.info(
                                    f"Successfully sorted and selected desired webpages to crawl. Number of webpages found: {len(pages_to_extract)}. Links: {pages_to_extract}"
                                )

            if not pages_to_extract:
                self.logger.info(
                    "NO webpages found to crawl. Using sitemap data to get webpages to crawl"
                )
                ## NO NAV LINKS, USE sitemap data
                sitemap_data = self.website_data["sitemap_data"]
                if sitemap_data:
                    self.logger.info(
                        "Sitemap data available. Classifying links to extract desired webpages"
                    )
                    classified_link = self.crawlerfunctions.classify_page_type(
                        list(pd.DataFrame(sitemap_data)["loc"].values)
                    )
                    if classified_link["status"]:
                        self.logger.info(
                            "Successfully classified the links. Sorting and selecting pages based on the set crawler preferences"
                        )
                        df = pd.DataFrame(
                            classified_link["data"], index=["category"]
                        ).T.reset_index()
                        df = df[df.category != "homepage"].reset_index(drop=True)
                        df.loc[len(df), :] = [self.url, "homepage"]
                        df["category"] = pd.Categorical(
                            df["category"],
                            categories=webpages_presedence_preference,
                            ordered=True,
                        )
                        df = df.sort_values(["category", "index"], na_position="last")
                        df = df.dropna()

                        if len(df) > 1:
                            if len(df) > len(webpages_presedence_preference):
                                pages_to_extract = list(
                                    df.drop_duplicates("category")["index"].values
                                )
                                self.logger.info(
                                    f"Successfully sorted and selected desired webpages to crawl. Number of webpages found: {len(pages_to_extract)}. Links: {pages_to_extract}"
                                )
                            else:
                                pages_to_extract = list(df["index"].values)
                                self.logger.info(
                                    f"Successfully sorted and selected desired webpages to crawl. Number of webpages found: {len(pages_to_extract)}. Links: {pages_to_extract}"
                                )
                else:
                    self.logger.error("No sitemap data found.")

                if not pages_to_extract:
                    self.logger.info(
                        "Webpages to extract still not found. Using all available homepage links to get webpages to crawl"
                    )
                    # NO LINKS IN NAV, NO SITEMAP DATA. GET LINKS FROM HOMEPAGE SOUP, CLASSIFY, EXTRACT
                    homepage_links = self.crawlerfunctions.get_links_from_page_soup(
                        homepage_soup["data"]
                    )
                    if homepage_links["status"]:
                        self.logger.info(
                            "Successfully extracted all available links from the homepage. Classifying the links"
                        )
                        classified_link = self.crawlerfunctions.classify_page_type(
                            list(homepage_links["data"]["internal"])
                        )
                        if classified_link["status"]:
                            self.logger.info(
                                "Homepage links classified successfully. Extracting desired webpages as set in crawler preferences"
                            )
                            df = pd.DataFrame(
                                classified_link["data"], index=["category"]
                            ).T.reset_index()
                            df = df[df.category != "homepage"].reset_index(drop=True)
                            df.loc[len(df), :] = [self.url, "homepage"]
                            df["category"] = pd.Categorical(
                                df["category"],
                                categories=webpages_presedence_preference,
                                ordered=True,
                            )
                            df = df.sort_values(
                                ["category", "index"], na_position="last"
                            )
                            df = df.dropna()

                            if len(df) > 1:
                                if len(df) > len(webpages_presedence_preference):
                                    pages_to_extract = list(
                                        df.drop_duplicates("category")["index"].values
                                    )
                                    self.logger.info(
                                        f"Successfully sorted and selected desired webpages to crawl. Number of webpages found: {len(pages_to_extract)}. Links: {pages_to_extract}"
                                    )
                                else:
                                    pages_to_extract = list(df["index"].values)
                                    self.logger.info(
                                        f"Successfully sorted and selected desired webpages to crawl. Number of webpages found: {len(pages_to_extract)}. Links: {pages_to_extract}"
                                    )
                    else:
                        self.logger.error("Unable to extract homepage links!")

            if not pages_to_extract:
                self.logger.error(
                    "All attempts to extract webpages to crawl for this website FAILED! No webpages to crawl. Crawling homepage only"
                )
                pages_to_extract = [self.url]
                
            return pages_to_extract
        except Exception as E:
            self.logger.error(
                f"Unexpected error in function get_webpages_to_be_crawled: {E}"
            )
            return []

    def crawl_and_extract_data_from_webpage(self, webpage_url: str):
        """
        This functions extracts all the required data in a webpage.
        Args:
            webpage_url: str - the webpage to deeply crawl
        """
        try:
            self.logger.info(f" {webpage_url} | Initializing webpage data extraction for {webpage_url}")
            webpage_data = {
                "url": webpage_url,
                "page_type": self.crawlerfunctions.classify_page_type(webpage_url)[
                    "data"
                ][webpage_url],
                "changes_occurred": "",
                "is_new_page": "",
                "changes": "",
                "new_html_snapshot": "",
                "new_hash": "",
                "meta_title": "",
                "meta_description": "",
                "meta_data": {},
                "headers_data": "",
                "schema_data": [],
                "images_data": {},
                "videos_data": [],
                "links_data": [],
                "citations_guide_data": {},
                "page_audit_data": {},
            }  # stores this webpage's data. Has default values at the beggining

            # Get webpage soup
            self.logger.info(f" {webpage_url} | Fetching html data for {webpage_url}")
            soup = self.crawlerfunctions.get_page_soup_using_requests_or_driver(
                webpage_url
            )
            if not soup["status"]:
                self.logger.error(
                    f" {webpage_url} | Unable to get html for {webpage_url}. Error: {soup['error']}. Crawing this webpage terminated!"
                )
                return webpage_data
            else:
                self.logger.info(f" {webpage_url} | Successfully fetched html data for {webpage_url}")

            # Normalizing the html
            try:
                normalized_soup = self.crawlerfunctions.normalize_html(soup["data"])
                # soup_to_normalize = soup['data']
                if normalized_soup["status"]:
                    self.logger.info(f" {webpage_url} | Successfully normalized DOM for {webpage_url}")
                    soup = normalized_soup["data"]
                else:
                    self.logger.error(
                        f" {webpage_url} | Unable to normalize DOM for {webpage_url}. Error: {normalized_soup['error']}"
                    )
            except Exception as E:
                self.logger.error(
                    f" {webpage_url} | Unable to normalize DOM for {webpage_url}. Error: {E}"
                )

            # COMPUTE HASH and check if it changed
            self.logger.info(f" {webpage_url} | Computing new hash for normalized DOM for {webpage_url}")
            new_hash = self.crawlerfunctions.compute_hash(soup)

            if new_hash["status"]:
                # Get old hash from db
                
                new_hash = new_hash["data"]
                self.logger.info(
                    f" {webpage_url} | Computed new hash for {webpage_url} || Hash: {new_hash}"
                )

                # Getting old hash from dbm
                try:
                    self.logger.info(
                        f" {webpage_url} | Getting old hash from db for {webpage_url}"
                    )
                    hash_present, old_hash = DatabaseInserter(logger=self.logger).get_competitor_page_hash(url=webpage_url)
                    if hash_present:
                        self.logger.info(
                        f" {webpage_url} | Successfully retrieved old hash from db for {webpage_url}"
                    )
                    else:
                        self.logger.error(
                        f" {webpage_url} | Unable to retrieve old hash from db for {webpage_url} || Error: {old_hash}"
                    )
                except Exception as E:
                    self.logger.error(
                        f" {webpage_url} | Error occurred while retrieving old hash from db for {webpage_url} || Error: {E}"
                    )


                if old_hash:
                    webpage_data["is_new_page"] = False
                    if new_hash == old_hash:
                        webpage_data["changes_occurred"] = False
                        self.logger.info(
                            f" {webpage_url} | No changes for {webpage_url}. Hash NOT changed. Exiting..."
                        )
                        return webpage_data
                    else:
                        # Hash changed. Computing the changes
                        webpage_data["changes_occurred"] = True
                        webpage_data["new_hash"] = new_hash
                        self.logger.info(
                            f" {webpage_url} | Hash changed for {webpage_url} || Old hash: {old_hash} || New hash: {new_hash}"
                        )
                        self.logger.info(
                            f" {webpage_url} | Fetching most recent html snapshot to calculate diff(changes that occurred). "
                        )

                        # get last snapshot path
                        try:
                            old_snapshot_html_content = ''
                            self.logger.info(
                                f" {webpage_url} | Fetching most recent snapshot path from db for {webpage_url}"
                            )
                            last_snapshot_path = DatabaseInserter(logger=self.logger).get_html_snapshot_path(url=webpage_url)
                            if last_snapshot_path:
                                self.logger.info(
                                f" {webpage_url} | Successfully fetched most recent snapshot path from db for {webpage_url}"
                            )
                                with open(last_snapshot_path, "r", encoding="utf-8") as file:
                                    old_snapshot_html_content = file.read()

                            else:
                                self.logger.error(
                                f" {webpage_url} | Unable to fetch most recent snapshot path from db for {webpage_url}|| Most likely first time crawling webpage"
                            )
                        except Exception as E:
                            self.logger.error(
                                f" {webpage_url} | Error occurred while fetching and parsing last snapshot for {webpage_url} || Error: {E}"
                            )
                         
                        old_html_snapshot = BeautifulSoup(old_snapshot_html_content, "html.parser")

                        ###
                        self.logger.info(
                            f" {webpage_url} | Computing changes that occurred for webpage: {webpage_url}"
                        )
                        changes = self.crawlerfunctions.compute_changes(
                            old_html_snapshot, soup
                        )
                        if changes["status"]:
                            # Chenges occurred
                            self.logger.info(
                                f" {webpage_url} | Changes calculated successfully for {webpage_url}"
                            )

                            changes = changes["data"]

                            webpage_data["changes"] = changes
                            webpage_data["new_html_snapshot"] = soup

                        else:
                            self.logger.error(
                                f" {webpage_url} | Detecting changes for {webpage_url} : Error {changes['error']}"
                            )

                else:
                    self.logger.info(f" {webpage_url} | First time crawling {webpage_url}.")
                    webpage_data["is_new_page"] = True

            ## Get site data
            self.logger.info(f" {webpage_url} | Extracting meta tags data for {webpage_url}")
            meta_status, meta_data, meta_error = (
                self.crawlerfunctions.extract_data_from_meta_tags_from_soup(
                    soup
                ).values()
            )
            if meta_status:
                self.logger.info(f" {webpage_url} | Extracting meta data for {webpage_url}")
                webpage_data["meta_data"] = meta_data
            else:
                self.logger.error(
                    f" {webpage_url} | Error extracting meta data for {webpage_url} || Error: {meta_error}"
                )
            # EXTRACT META TITLE AND DESCRIPTION
            try:
                self.logger.info(
                    f" {webpage_url} | Extracting meta title and description for {webpage_url}"
                )
                if soup.title and soup.title.string:
                    title = soup.title.string.strip()
                    webpage_data["meta_title"] = title

                meta_desc = soup.find("meta", attrs={"name": "description"})
                if meta_desc and meta_desc.get("content"):
                    description = meta_desc["content"].strip()
                    webpage_data["meta_description"] = description

            except Exception as E:
                self.logger.error(
                    f" {webpage_url} | Error extracting meta title and description for {webpage_url} || Error: {E}"
                )

            # Extracting H1 and H2 data
            header_status, headers_data, header_error = (
                self.crawlerfunctions.extract_all_h1_and_h2_tags_from_soup(
                    soup
                ).values()
            )
            if header_status:
                self.logger.info(
                    f" {webpage_url} | Successfully extracted H1 and H2 heading text data for {webpage_url}"
                )
                headers_data = [i.text for i in headers_data]
                webpage_data["headers_data"] = headers_data
            else:
                self.logger.error(
                    f" {webpage_url} | Error extracting H1 and h2 data for {webpage_url} || Error: {header_error}"
                )

            # SCHEMA DATA
            schema_status, schema_data, schema_error = (
                self.crawlerfunctions.extract_schema_from_soup(soup).values()
            )
            if schema_status:
                self.logger.info(
                    f" {webpage_url} | Successfully extracted schema data for {webpage_url}"
                )
                webpage_data["schema_data"] = schema_data
            else:
                self.logger.error(
                    f" {webpage_url} | Error extracting schema data for {webpage_url} || Error: {schema_error}"
                )

            # images_data
            images_status, images_data, images_error = (
                self.crawlerfunctions.extract_image_alts_from_soup(soup).values()
            )
            if images_status:
                self.logger.info(
                    f" {webpage_url} | Successfully extracted images data for {webpage_url}"
                )
                webpage_data["images_data"] = images_data
            else:
                self.logger.error(
                    f" {webpage_url} | Error extracting images data for {webpage_url} || Error: {images_error}"
                )

            #  VIDEOS DATA
            videos_status, videos_data, videos_error = (
                self.crawlerfunctions.extract_videos_from_soup(soup).values()
            )
            if videos_status:
                self.logger.info(
                    f" {webpage_url} | Successfully extracted videos data for {webpage_url}"
                )
                webpage_data["videos_data"] = videos_data
            else:
                self.logger.error(
                    f" {webpage_url} | Error extracting videos data for {webpage_url} || Error: {videos_error}"
                )

            #  LINKS DATA
            self.logger.info(f" {webpage_url} | Extracting links data for {webpage_url}")
            links_status, raw_links_data, links_error = (
                self.crawlerfunctions.extract_boilerplate_and_body_links_from_soup_with_metadata(
                    soup
                ).values()
            )

            ## Extract data for boilerplate and main region
            if links_status:
                self.logger.info(
                    f" {webpage_url} | successfully extracted links raw metadata for {webpage_url}. Processing the raw data"
                )
                self.logger.info(
                    f" {webpage_url} | Processing boilerplate region links for  {webpage_url}"
                )
                boilerplate_region_links_data = self.crawlerfunctions.extract_metadata_from_link_elements_with_metadata(
                    raw_links_data["boilerplate_surround_links_elements"],
                    page_url=webpage_url,
                    region="boilerplate",
                )
                self.logger.info(f" {webpage_url} | Processing main region links for {webpage_url}")
                main_region_links_data = self.crawlerfunctions.extract_metadata_from_link_elements_with_metadata(
                    raw_links_data["main_surround_links_elements"],
                    page_url=webpage_url,
                    region="main",
                )

                if (
                    boilerplate_region_links_data["status"]
                    and main_region_links_data["status"]
                ):
                    self.logger.info(
                        f" {webpage_url} | Both boilerplate and main region links data for {webpage_url} extracted and processed successfully"
                    )
                    links_data = (
                        boilerplate_region_links_data["data"]
                        + main_region_links_data["data"]
                    )
                elif boilerplate_region_links_data["status"]:
                    self.logger.info(
                        f" {webpage_url} | Boilerplate region links ONLY processed for {webpage_url}"
                    )
                    links_data = boilerplate_region_links_data["data"]
                elif main_region_links_data["status"]:
                    self.logger.info(
                        f" {webpage_url} | Main region links ONLY processed for {webpage_url}"
                    )
                    links_data = main_region_links_data["data"]

                if links_data:
                    self.logger.info(
                        f" {webpage_url} | Links data processed successfully for {webpage_url} || Total extrated links {len(links_data)}"
                    )
                    webpage_data["links_data"] = links_data
                else:
                    self.logger.error(
                        f" {webpage_url} | Error extracting links data for {webpage_url} || NO links found in page"
                    )
            else:
                self.logger.error(
                    f" {webpage_url} | Error extracting links data for {webpage_url} || Error: {links_error}"
                )

            ### citations_guide_data
            citations_guide_status, citations_guide_data, citations_guide_error = (
                self.crawlerfunctions.extract_citations_guide_data_from_soup(
                    soup
                ).values()
            )
            if citations_guide_status:
                self.logger.info(f" {webpage_url} | Data for citations search found from {webpage_url}")
                webpage_data["citations_guide_data"] = citations_guide_data
            else:
                self.logger.error(
                    f" {webpage_url} | Data for citations search NOT found from {webpage_url} || Error: {citations_guide_error}"
                )

            self.logger.info(f" {webpage_url} | Finished webpage extraction for {webpage_url}")

            ## Audit page
            audit_status, page_audit_data, error = (
                PageAuditor().audit(webpage_url, self.logger).values()
            )
            if audit_status:
                webpage_data["page_audit_data"] = page_audit_data
        except Exception as E:
            self.logger.error(
                f" {webpage_url} | Unexpected error occurred when crawling webpage {webpage_url}: Exception:{E}"
            )

        try:
            self.all_webpages_data.append(webpage_data)
        except Exception as E:
            self.logger.error(
                f" {webpage_url} | Error saving extracted webpage's data for {webpage_url} || Exception: {E}"
            )
        return webpage_data

    def crawl_desired_webpages(self):
        try:
            webpages = self.get_webpages_to_be_crawled()
            self.logger.info(f"Crawling all desired webpages concurrently: {', '.join(webpages)}")

            results = []
            max_workers = ReadConfig.get_crawler_preferences_number_of_concurrent_webpages()
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_webpage = {
                    executor.submit(self.crawl_and_extract_data_from_webpage, webpage): webpage
                    for webpage in webpages
                }

                for future in as_completed(future_to_webpage):
                    webpage = future_to_webpage[future]
                    try:
                        result = future.result()
                        if result:
                            results.append(result)
                    except Exception as e:
                        self.logger.error(f"Error crawling {webpage}: {e}")

            self.all_webpages_data = results
            self.website_data["all_webpages_data"] = self.all_webpages_data

        except Exception as E:
            self.website_data["all_webpages_data"] = []
            self.logger.error(f"UNABLE TO CRAWL DESIRED WEBPAGES. Error: {E}")

    def get_brand_name_from_extracted_webpages_data(self):
        """
        Parses all pages data and extracts brand name
        """
        try:
            self.logger.info("Getting brand name from extracted webpage's data")
            webpage_data = self.all_webpages_data[0]
            webpage_data.get("meta_data")
            webpage_data.get("citations_guide_data")

            for webpage_data in self.all_webpages_data:
                try:
                    # 1 Extract from meta_data
                    brand_name = webpage_data.get("meta_data").get("og:site_name")
                    if brand_name:
                        if isinstance(brand_name, list):
                            brand_name = brand_name[0]
                        self.logger.info(f"Brand name found in meta data: {brand_name}")
                        return brand_name
                    # 2. Extract from citations guide data
                    brand_name = webpage_data.get("citations_guide_data").get(
                        "business_names"
                    )[0]
                    if brand_name:
                        self.logger.info(f"Brand name found in meta data: {brand_name}")
                        return brand_name
                except:
                    pass

            # 2. Extract from citations guide data
            for webpage_data in self.all_webpages_data:
                try:
                    brand_name = webpage_data.get("citations_guide_data").get(
                        "business_names"
                    )[0]
                    if brand_name:
                        self.logger.info(f"Brand name found in meta data: {brand_name}")
                        return brand_name
                except:
                    pass

            # use default domain as brand name.
            brand_name = tldextract.extract(self.url).domain
            self.logger.error(
                f"NO BRAND NAME FOUND IN EXTRACTED WEBPAGES' DATA. Using default domain as business name: {brand_name}"
            )
            return brand_name

        except Exception as E:
            try:
                self.logger.error(
                    f"Exception error when getting business name: {E}. Using default domain as business name: {brand_name}"
                )

                return tldextract.extract(self.url).domain
            except:
                self.logger.error(f"Exception error when getting business name {E}.")
                return ""

    def backlinks(self):
        """'
        Uses brand name or website domain to search google for valid backlinks for this website.
        Backlinks are extracted as valid backlinks(link found) or unlinked mentions(link not found)

        After extracting backlinks, all the extracted outbound links are preprocessed since they are other website's backlinks

        """
        try:
            # First, extract backlinks from google page
            self.logger.info("Extracting backlinks from google results page")
            backlinks_from_google_results_page = {
                "extracted_backlinks": [],
                "unlinked_mention": [],
            }
            brand_name = self.get_brand_name_from_extracted_webpages_data()
            status, backlinks_from_google_results_page, error = (
                self.crawlerfunctions.get_outbound_links_from_results_page_for_specific_website(
                    brand_name=brand_name, site_url=self.url, logger=self.logger
                )
            ).values()

            # Extract all outbound links for current website. These are backlinks to other sites

            self.logger.info(
                "Filetring and processing all the website's outbound links"
            )
            outbound_backlinks_from_current_website = [
                each_link_data
                for each_webpage in copy.deepcopy(self.all_webpages_data)
                for each_link_data in each_webpage["links_data"]
                if each_link_data["outbound_or_inbound"] == "outbound"
            ]

            # Remove all links from excluded sites
            excluded_domains = ReadConfig.get_backlinks_excluded_domains()
            excluded_domains = [
                tldextract.extract(each_excluded_domain).domain.lower()
                for each_excluded_domain in excluded_domains
            ]

            outbound_backlinks_from_website = [
                {k: v for k, v in each_backlink.items() if k != "outbound_or_inbound"}
                for each_backlink in outbound_backlinks_from_current_website
                if tldextract.extract(each_backlink["target_url"]).domain.lower()
                not in excluded_domains
            ]

            self.logger.info(
                f"{len(outbound_backlinks_from_website)} valid outbound links from this website found."
            )

        except Exception as E:
            self.logger.error(
                f"Exception error when getting backlinks data from google results page {E}."
            )
        try:
            # store this data in a structured way
            backlinks_data = {
                "backlinks_from_google_results_page": backlinks_from_google_results_page,
                "outbound_backlinks_from_website": outbound_backlinks_from_website,
            }

            self.website_data["backlinks_data"] = backlinks_data
            self.logger.info("Successfully extracted backlinks data!")
        except:
            pass

    def normalize_citations_data(self):
        """
        Extracts citations_guide_data from all webpages into one unified dictionary
        """
        try:
            citations_guide_data = {
                "phone_numbers": [],
                "addresses": [],
                "canonical": [],
                "domain": [],
                "business_names": [],
            }

            self.logger.info("Normalizing citations guide data ")
            self.website_data["citations_guide_data"] = citations_guide_data

            for webpage in self.all_webpages_data:
                citations_data = webpage.get("citations_guide_data")
                # print(citations_data)
                for key in citations_guide_data.keys():
                    try:
                        existing_data = citations_guide_data.get(key)
                        new_data = list(set(existing_data + citations_data.get(key)))
                        citations_guide_data[key] = new_data
                    except:
                        pass
            try:
                citations_guide_data["canonical"] = [
                    citations_guide_data["canonical"][0]
                ]
            except:
                pass

            self.website_data["citations_guide_data"] = citations_guide_data

            self.logger.info("Successfully normalized citations guide data ")

        except:
            self.logger.error("Error normalizing citations guide data")

    def crawl(self):
        """
        Follows all steps to successfully crawl a website and extract all the available data
        """
        # Get sitemap and rss data
        self.get_sitemap_robots_and_rss_data()

        # 2. Get and crawl desired webpages for this site. Extract all important data for each webpage
        self.crawl_desired_webpages()

        # 3. Normalize citations_guide_data and use it to extract citations data for each citation site
        self.normalize_citations_data()

        # 4. Extract Citations data
        status, citations_data, error = (
            Citations()
            .get_citations_data_using_citations_guide_data(
                self.website_data["citations_guide_data"], logger=self.logger, business_domain=self.domain
            )
            .values()
        )
        if status:
            self.logger.info("Successfully extrated citations data")
        else:
            self.logger.error(f"Error when extracting citations data || Error: {error}")

        self.website_data["extracted_citations_data"] = citations_data

        # 5. Extract backlinks
        self.backlinks()

        # 6. Insert extracted data to db
        customdb_logger = CustomLog(self.domain+' - database').get_logger()
        database = DatabaseInserter(website_data=self.website_data, logger=customdb_logger)
        database.insert_website_crawl_data()
