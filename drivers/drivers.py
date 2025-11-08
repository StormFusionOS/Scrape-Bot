import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import time

from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium import webdriver

from seleniumbase import Driver

from curl_cffi import requests as curl_requests

from config.read_properties import ReadConfig
from proxy.proxy import Proxy
from custom_logging.custom_logging import CustomLog

# logger = CustomLog(__name__).get_logger()


class Drivers:
    config_headless_mode = ReadConfig.get_driver_headless_mode()

    def curl_requests(url):
        """
        Returns a curl_cffi requests without headers
        """
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": "https://google.com/",
            }
            # logger.info(f'Initialising a curl_cffi requests. Requesting data from {url}')
            response = curl_requests.get(
                url=url, headers=headers, timeout=40, allow_redirects=True
            )

            # logger.info(f'Successfully got response from curl_cffi requests for {url}')

            return response

        except:
            # logger.error(
            #     f"Error initialising or requesting data from {url} using a curl_cffi requests instance"
            # )
            pass

    def click_a_button_element(driver, button_element):
        """
        Performs a user-like button click
        """

        driver.execute_script(
            "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
            button_element,
        )
        time.sleep(1)
        actions = ActionChains(driver)

        actions.move_to_element(button_element).move_to_element(
            button_element
        ).click().perform()

    def seleniumbase_uc_driver(headless_mode: bool = config_headless_mode):
        try:
            # logger.info("Initialising a seleniumbase uc driver. Getting proxy")
            proxy = Proxy.get_a_proxy()[0]
            if proxy == "NO PROXY IN PROXY LIST":
                driver = Driver(uc=True, headless=headless_mode, locale_code="en")
                # logger.error("NO PROXY FOUND!")
                # logger.info("Initialising a seleniumbase uc driver WITHOUT proxy")

            else:
                driver = Driver(
                    uc=True, headless=headless_mode, proxy=proxy, locale_code="en"
                )
                # logger.info(
                #     "Successfully initialised a seleniumbase uc driver with proxy: {proxy}"
                # )

            return driver
        except:
            # logger.error("ERROR Initialising a seleniumbase uc driver")
            return False

    def page_showing_google_results(self, driver):
        """
        Performs checks on a driver to ensure its fit for google results page use

        Returns:
            status: True if it can be used else False

        """
        RECAPTCHA_ELEMENT = (By.CSS_SELECTOR, 'iframe[title="reCAPTCHA"]')
        ACCEPT_ALL_GOOGLE_ELEMENT = (By.CSS_SELECTOR, 'button[id="L2AGLb"]')
        GOOGLE_RAISED_BUTTON_ELEMENT = (By.CSS_SELECTOR, "g-raised-button")
        SITE_CANT_BE_REACHED = (By.CSS_SELECTOR, 'div[class="icon icon-generic"]')

        GOOGLE_LOGO_ELEMENT = (By.CSS_SELECTOR, 'div[class="logo"]')
        PEOPLE_ALSO_ASK_TEXT_ELEMENT = (
            By.CSS_SELECTOR,
            'div[class="eJH8qe adDDi"]',
        )
        GOOGLE_MENU_BAR_ELEMENT = (
            By.CSS_SELECTOR,
            'div[class="Fgyi2e rZj61 caNvfd"]',
        )

        CLOSE_POPPUP_ELEMENT = (By.CSS_SELECTOR, 'a[role="button"][class="ZWOrEc"]')
        LINK_ELEMENT = (By.TAG_NAME, "a")

        tries = 0
        page_showing_results = False
        driver_wait_time = ReadConfig.get_google_results_page_driver_wait_time()

        wait = WebDriverWait(driver, driver_wait_time)
        tried_location_search = False
        translated_to_english = False

        while tries < 3 and not page_showing_results:
            # print("Entered_while")
            if not tried_location_search:
                driver.get("https://www.google.com/search?q=whats happening today")
            else:
                search_str = "https://www.google.com/search?q=weather status now"

                driver.get(search_str)
            # SITE UNREACHABLE. NETWORK ERROR OR PROXY
            try:
                site_unreachable_image = wait.until(
                    EC.visibility_of_all_elements_located(SITE_CANT_BE_REACHED)
                )

                if site_unreachable_image:
                    print("Site unreachable")
                    return False
                # self.click_a_button_element(driver, accept_all_element)

            except Exception as E:
                pass

            # CAPTCHA PRESENT
            try:
                captcha_element_cisible = wait.until(
                    EC.visibility_of_all_elements_located(RECAPTCHA_ELEMENT)
                )

                if captcha_element_cisible:
                    print("Recaptcha present")
                    return False
                # self.click_a_button_element(driver, accept_all_element)

            except Exception as E:
                pass

            # Detect if there is an accept all poppup that shows up on google search, ep in europe
            try:
                accept_all_element = wait.until(
                    EC.element_to_be_clickable(ACCEPT_ALL_GOOGLE_ELEMENT)
                )
                # self.click_a_button_element(driver, accept_all_element)

                self.click_a_button_element(driver, accept_all_element)

            except Exception as E:
                pass

            # Check if there's a g-raised button(Asks for location precision)
            try:
                GOOGLE_RAISED_BUTTON_ELEMENT = (By.CSS_SELECTOR, "g-raised-button")

                time.sleep(1)

                all_g_raised_elements = wait.until(
                    EC.presence_of_all_elements_located(GOOGLE_RAISED_BUTTON_ELEMENT)
                )

                if all_g_raised_elements:
                    elements_text = [
                        element.text.lower() for element in all_g_raised_elements
                    ]
                    try:
                        if "not now" in elements_text:
                            # print(
                            #     f'Google raised button elements located({len(all_g_raised_elements)} elements). "not now" IS an option. Selecting it'
                            # )
                            not_now_element = all_g_raised_elements[
                                elements_text.index("not now")
                            ]
                            # self.click_a_button_element(driver, not_now_element)
                            self.click_a_button_element(driver, not_now_element)

                        else:
                            # print(
                            #     f'Google raised button elements located({len(all_g_raised_elements)} elements) but "not now" is not an option. Selecting the last option'
                            # )
                            not_now_element = all_g_raised_elements[-1]
                            self.click_a_button_element(driver, not_now_element)
                    except:
                        print(
                            'Google raised button elements located but unable to click "not now" or the last option'
                        )

            ## Successfully clicked not now if a g raised element was found.
            except:
                pass

            # Cancel a location popup that appears
            try:
                close_element = wait.until(
                    EC.element_to_be_clickable(CLOSE_POPPUP_ELEMENT)
                )
                # self.click_a_button_element(driver, accept_all_element)

                self.click_a_button_element(driver, close_element)

            except Exception as E:
                pass

            try:
                # google_logo_element = wait.until(
                #     EC.visibility_of_element_located(GOOGLE_LOGO_ELEMENT)
                # )

                # if google_logo_element:
                google_header_element = wait.until(
                    EC.visibility_of_element_located(GOOGLE_MENU_BAR_ELEMENT)
                )
                if google_header_element:
                    if not tried_location_search:
                        tried_location_search = True
                    else:
                        page_showing_results = True

            except Exception as E:
                # print(E)
                pass

            if not translated_to_english:
                try:
                    LINK_ELEMENT = (By.TAG_NAME, "a")

                    change_to_english = wait.until(
                        EC.presence_of_all_elements_located(LINK_ELEMENT)
                    )

                    change_to_english = [
                        a
                        for a in change_to_english
                        if a.text.lower() == "change to english"
                    ]

                    if change_to_english:
                        change_to_english = change_to_english[0]
                        self.click_a_button_element(driver, change_to_english)
                        translated_to_english = True

                except Exception as E:
                    print(f"BTN: {E}")
                    pass
            tries += 1
        return page_showing_results

    def seleniumbase_uc_google_results_driver(
        self, headless_mode: bool = config_headless_mode
    ) -> Driver:
        """
        Initializes a seleniumbase driver that can be used for google results page actions.
        """
        try:
            page_showing_results = False
            retries = 0
            retry_attempts = (
                ReadConfig.get_google_results_page_driver_setup_retry_attempts()
            )
            while retries < retry_attempts:
                try:
                    # print("1")
                    proxy = Proxy.get_a_proxy()[0]
                    if proxy == "NO PROXY IN PROXY LIST":
                        driver = Driver(
                            uc=True, headless=headless_mode, locale_code="en"
                        )

                    else:
                        driver = Driver(
                            uc=True,
                            headless=headless_mode,
                            proxy=proxy,
                            locale_code="en",
                        )
                    driver.maximize_window()

                    # print(2)
                    page_showing_results = self.page_showing_google_results(
                        self, driver=driver
                    )

                    # print(3)
                    if page_showing_results:
                        return driver
                    else:
                        # print(4)
                        driver.close()
                except Exception as E:
                    print(f"Exception: -> {E}")
                    try:
                        driver.quit()
                    except:
                        pass

                retries += 1

        except Exception as E:
            return False

    def accept_yelp_cookies(self, driver):
        """
        Clicks yelp's allow cookies btn
        """
        # Acept cookies\\
        ACCEPT_COOKIES_BUTTON = 'button[id="onetrust-accept-btn-handler"]'
        wait_time = ReadConfig.get_yelp_driver_wait_time()
        wait = WebDriverWait(driver, wait_time)

        # wait = WebDriverWait(driver, 15)

        try:
            accept_cookie = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ACCEPT_COOKIES_BUTTON))
            )
            # time.sleep(2)
            ActionChains(driver).move_to_element(accept_cookie).click().perform()
            # time.sleep(2)
            # print("accepted cookies")
        except:
            pass

    def loaded_yelp_successfully(self, driver):
        """
        checks if the driver is usable for yelp scraping
        returns a list with2 elements (status, error):
                status: True if the driver is usable else False
                error: error that occurred if any, else NONE
        """

        yelp_url = ReadConfig.get_yelp_base_url()
        PAGE_WRAPPER_VISIBILITY = (By.CSS_SELECTOR, 'div[data-testid="page-wrapper"]')
        PAGE_NOT_AVAILABLE = (
            By.TAG_NAME,
            "h1",
        )  # this page is not available ->text for blocked drver instance
        CAPTCHA_ELEMENT = (By.CSS_SELECTOR, 'div[class="captcha"]')
        ACCEPT_COOKIES_BUTTON = 'button[id="onetrust-accept-btn-handler"]'

        driver.get(yelp_url)
        # time.sleep(3)
        wait_time = ReadConfig.get_yelp_driver_wait_time()
        wait = WebDriverWait(driver, wait_time)

        page_wrapper_visible = False
        page_not_available = False

        # Check if the yelp capcha is visible/present. if so, break and return False
        try:
            iframe_elements = driver.find_elements(By.TAG_NAME, "iframe")

            for iframe in iframe_elements:
                try:
                    driver.switch_to.frame(iframe)
                    captcha_element = wait.until(
                        EC.visibility_of_all_elements_located(CAPTCHA_ELEMENT)
                    )
                    if captcha_element:
                        return [False, "CAPTCHA PRESENT"]
                except:
                    pass
                finally:
                    driver.switch_to.default_content()
        except:
            pass
        finally:
            driver.switch_to.default_content()

        # Check if page wrapper is visible. This indicates a usable driver
        try:
            page_wrapper_elements = wait.until(
                EC.visibility_of_all_elements_located(PAGE_WRAPPER_VISIBILITY)
            )
            page_wrapper_elements[0].text
            if page_wrapper_elements:
                page_wrapper_visible = True

        except:
            pass

        # Acept cookies
        try:
            accept_cookie = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ACCEPT_COOKIES_BUTTON))
            )
            ActionChains(driver).move_to_element(accept_cookie).click().perform()
            time.sleep(2)
            # print("accepted cookie")
        except:
            pass

        # Check if there's 'This page is not visible' element
        try:
            h1_elements = wait.until(
                EC.visibility_of_all_elements_located(PAGE_NOT_AVAILABLE)
            )

            # [e.text for e in h1_elements]
            page_not_available = [
                element
                for element in h1_elements
                if element.text.lower() == "this page is not available"
            ]
            if page_not_available:
                page_not_available = True
                # return
        except:
            pass

        if page_not_available or (not page_wrapper_visible):
            if page_not_available:
                return [False, "PAGE NOT VISIBLE"]
            else:
                return [False, "Page wrapper not visible"]
        else:
            return [True, "NONE"]

    def seleniumbase_yelp_driver(
        self, headless_mode: bool = config_headless_mode
    ) -> Driver:
        """
        Initializes a seleniumbase driver that can be used for yelp crawling.
        """
        try:
            yelp_usable = False
            retries = 0
            retry_attempts = ReadConfig.get_yelp_driver_setup_retry_attempts()

            while retries < retry_attempts:
                try:
                    # print("1")
                    proxy = Proxy.get_a_proxy()[0]
                    if proxy == "NO PROXY IN PROXY LIST":
                        driver = Driver(
                            uc=True, headless=headless_mode, locale_code="en"
                        )

                    else:
                        driver = Driver(
                            uc=True,
                            headless=headless_mode,
                            proxy=proxy,
                            locale_code="en",
                        )
                    driver.maximize_window()

                    # print(2)
                    yelp_usable, error = self.loaded_yelp_successfully(
                        self, driver=driver
                    )

                    # print(3)
                    if yelp_usable:
                        return driver
                    else:
                        # print(f"Error when setting up yelp driver: {error}")
                        driver.close()
                except:
                    pass

                retries += 1
        except Exception as E:
            return False

    def seleniumbase_bbb_driver(
        self, headless_mode: bool = config_headless_mode
    ) -> Driver:
        """
        Initializes a seleniumbase driver that can be used to check listing on bbb.
        """
        try:
            bbb_usable = False
            retries = 0
            retry_attempts = ReadConfig.get_bbb_driver_setup_retry_attempts()
            while retries < retry_attempts:
                try:
                    # print("1")
                    proxy = Proxy.get_a_proxy()[0]
                    if proxy == "NO PROXY IN PROXY LIST":
                        driver = Driver(
                            uc=True, headless=headless_mode, locale_code="en"
                        )

                    else:
                        driver = Driver(
                            uc=True,
                            headless=headless_mode,
                            proxy=proxy,
                            locale_code="en",
                        )
                    driver.maximize_window()

                    # print(2)
                    bbb_usable, error = self.loaded_bbb_successfully(
                        self, driver=driver
                    )

                    # print(3)
                    if bbb_usable:
                        return driver
                    else:
                        print(f"Error when setting up bbb driver: {error}")
                        driver.close()
                except:
                    pass

                retries += 1
        except Exception as E:
            return False

    def loaded_bbb_successfully(self, driver):
        """
        checks if the driver is usable for yelp scraping
        returns a list with2 elements (status, error):
                status: True if the driver is usable else False
                error: error that occurred if any, else NONE
        """

        bbb_url = "https://www.bbb.org/"
        ACCEPT_COOKIES_BUTTON = 'button[name="allow-all"][class="bds-button"]'

        driver.get(bbb_url)
        time.sleep(1)
        bbb_driver_wait_time = ReadConfig.get_bbb_driver_wait_time()
        wait = WebDriverWait(driver, bbb_driver_wait_time)

        page_wrapper_visible = False
        page_not_available = False

        try:
            accept_cookie = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ACCEPT_COOKIES_BUTTON))
            )
            ActionChains(driver).move_to_element(accept_cookie).click().perform()
            time.sleep(2)
            # print("accepted cookie")
        except:
            pass

        return [True, "NONE"]

    def bbb_cloudflare_present(self, driver):
        """
        Checks if the current yelp page being displayed has captcha
        Returns:
            True if capcha present else False
        """
        CAPTCHA_ELEMENT = (
            'iframe[title="Widget containing a Cloudflare security challenge"]'
        )
        wait = WebDriverWait(driver, 10)

        try:
            iframe_elements = wait.until(
                EC.visibility_of_all_elements_located(CAPTCHA_ELEMENT)
            )
            if iframe_elements:
                return True
            else:
                return False

        except:
            return True

    def loaded_yellowpages_successfully(self, driver):
        """
        checks if the driver is usable for yelp scraping
        returns a list with 2 elements (status, error):
                status: True if the driver is usable else False
                error: error that occurred if any, else NONE
        """

        url = "https://www.yellowpages.com/"
        GLOBAL_LOGO_ELEMENT = (By.CSS_SELECTOR, 'img[id="global-logo"]')

        driver.get(url)
        time.sleep(3)
        wait = WebDriverWait(driver, 10)

        page_loaded_successfully = False

        # Check if page wrapper is visible. This indicates a usable driver
        try:
            logo_element = wait.until(
                EC.visibility_of_all_elements_located(GLOBAL_LOGO_ELEMENT)
            )
            if logo_element:
                page_loaded_successfully = True

        except:
            pass

        if page_loaded_successfully:
            return [True, "NONE"]
        else:
            return [False, "PAGE NOT VISIBLE"]

    def seleniumbase_yellowpages_driver(
        self, headless_mode: bool = config_headless_mode
    ) -> Driver:
        """
        Initializes a seleniumbase driver that can be used for yellowpages crawling.
        """
        try:
            yellowpages_usable = False
            retries = 0
            retry_attempts = ReadConfig.get_yellowpages_driver_setup_retry_attempts()
            while retries < retry_attempts:
                try:
                    proxy = Proxy.get_a_proxy()[0]
                    if proxy == "NO PROXY IN PROXY LIST":
                        driver = Driver(
                            uc=True, headless=headless_mode, locale_code="en"
                        )

                    else:
                        driver = Driver(
                            uc=True,
                            headless=headless_mode,
                            proxy=proxy,
                            locale_code="en",
                        )
                    driver.maximize_window()

                    yellowpages_usable, error = self.loaded_yellowpages_successfully(
                        self, driver=driver
                    )
                    # yellowpages_usable = True

                    # print(3)
                    if yellowpages_usable:
                        return driver
                    else:
                        # print("Error when setting up  driver")
                        driver.close()
                except:
                    pass
                retries += 1
        except Exception as E:
            return False

    @classmethod
    def gbp_loaded_successfully(cls, driver):
        """
        checks if the driver is usable for gbp scraping
        returns a list with 2 elements (status, error):
                status: True if the driver is usable else False
                error: error that occurred if any, else NONE
        """

        maps_url = "https://www.google.com/maps"

        ACCEPT_ALL_GOOGLE_ELEMENT = (By.CSS_SELECTOR, 'button[jsname="b3VHJd"]')
        LINK_ELEMENT = (By.TAG_NAME, "a")
        INPUT_ELEMENT = (By.CSS_SELECTOR, 'input[role="combobox"]')
        GOOGLE_RAISED_BUTTON_ELEMENT = (By.CSS_SELECTOR, "g-raised-button")

        wait = WebDriverWait(driver, 5)

        driver.get("https://www.google.com/search?q=whats happening today")

        try:
            ACCEPT_ALL_GOOGLE_ELEMENT = (By.CSS_SELECTOR, 'button[id="L2AGLb"]')
            accept_all_element = wait.until(
                EC.element_to_be_clickable(ACCEPT_ALL_GOOGLE_ELEMENT)
            )
            # self.click_a_button_element(driver, accept_all_element)

            cls.click_a_button_element(driver, accept_all_element)

        except Exception as E:
            pass

            # Check if there's a g-raised button(Asks for location precision)
        try:
            time.sleep(1)
            tries = 0

            all_g_raised_elements = wait.until(
                EC.visibility_of_all_elements_located(GOOGLE_RAISED_BUTTON_ELEMENT)
            )

            # while tries < 3:
            if all_g_raised_elements:
                elements_text = [
                    element.text.lower() for element in all_g_raised_elements
                ]
                try:
                    if "not now" in elements_text:
                        # print(
                        #     f'Google raised button elements located({len(all_g_raised_elements)} elements). "not now" IS an option. Selecting it'
                        # )
                        not_now_element = all_g_raised_elements[
                            elements_text.index("not now")
                        ]
                        # self.click_a_button_element(driver, not_now_element)
                        cls.click_a_button_element(driver, not_now_element)

                    else:
                        # print(
                        #     f'Google raised button elements located({len(all_g_raised_elements)} elements) but "not now" is not an option. Selecting the last option'
                        # )
                        not_now_element = all_g_raised_elements[-1]
                        cls.click_a_button_element(driver, not_now_element)
                except:
                    # print(
                    #     'Google raised button elements located but unable to click "not now" or the last option'
                    # )
                    pass

        ## Successfully clicked not now if a g raised element was found.
        except:
            pass

        try:
            change_to_english = wait.until(
                EC.presence_of_all_elements_located(LINK_ELEMENT)
            )

            change_to_english = [
                a for a in change_to_english if a.text.lower() == "change to english"
            ]

            if change_to_english:
                change_to_english = change_to_english[0]
                cls.click_a_button_element(driver, change_to_english)

            time.sleep(1)

        except Exception as E:
            print(f"BTN: {E}")

        driver.get(maps_url)
        time.sleep(1)

        try:
            accept_all_element = wait.until(
                EC.element_to_be_clickable(ACCEPT_ALL_GOOGLE_ELEMENT)
            )
            # self.click_a_button_element(driver, accept_all_element)

            cls.click_a_button_element(driver=driver, button_element=accept_all_element)

        except Exception as E:
            pass

        try:
            inputbox_element = wait.until(
                EC.visibility_of_element_located(INPUT_ELEMENT)
            )

            if inputbox_element:
                return [True, "Vamoos"]
            else:
                return [False, "Input element not visible"]

        except Exception as E:
            return [False, "Exception viewing inputbox"]

    @classmethod
    def seleniumbase_google_business_profile_driver(
        cls, headless_mode: bool = config_headless_mode
    ) -> Driver:
        """
        Initializes a seleniumbase driver that can be used for google business profile crawling.
        """
        try:
            gbp_usable = False
            retries = 0
            retry_attempts = (
                ReadConfig.get_google_business_profiles_driver_setup_retry_attempts()
            )
            while retries < retry_attempts:
                try:
                    proxy = Proxy.get_a_proxy()[0]
                    if proxy == "NO PROXY IN PROXY LIST":
                        driver = Driver(
                            uc=True,
                            headless=headless_mode,
                            locale_code="en",
                            chromium_arg="--enable-translate",
                        )

                    else:
                        driver = Driver(
                            uc=True,
                            headless=headless_mode,
                            proxy=proxy,
                            locale_code="en",
                        )
                    driver.maximize_window()
                    # driver = cls.seleniumbase_uc_google_results_driver(self)
                    gbp_usable, error = cls.gbp_loaded_successfully(driver)

                    # print(3)
                    if gbp_usable:
                        return driver
                    else:
                        # print(f"Error when setting up gbp driver: {error}")
                        driver.close()
                except Exception as E:
                    print(f"Exception -> {E}")
                    pass

                retries += 1
        except Exception as E:
            return False
