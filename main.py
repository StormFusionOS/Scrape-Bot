import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from crawler.crawler import Crawler, CrawlerFuncs
from config.read_properties import ReadConfig

from concurrent.futures import ThreadPoolExecutor, as_completed


def crawl_multiple_websites_concurrently(websites_list):
    try:
        def _worker_crawl(website):
            """
            Worker function that runs fully inside thread:
            - constructs Crawler inside the thread (so instantiation is concurrent)
            - executes crawl and returns result (or raises)
            """
            # instantiate inside thread to avoid main-thread blocking
            crawler = Crawler(website)
            return crawler.crawl()

        max_workers = ReadConfig.get_crawler_preferences_number_of_concurrent_websites()

        results = {}

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_website = {
                executor.submit(_worker_crawl, website): website
                for website in websites_list
            }

            for future in as_completed(future_to_website):
                website = future_to_website[future]
                try:
                    result = future.result()
                    results[website] = result
                    print(f"✅ Successfully crawled: {website}")
                except Exception as e:
                    print(f"❌ Error crawling {website}: {e}")
                    results[website] = None

        print("All crawling tasks completed.")
        

    except Exception as E:
        print(f"🚨 Critical error during concurrent crawling: {E}")


def main():
    if len(sys.argv) < 2:
        print("Invalid command! Usage: 'python main.py <command> <input data>'\nExample:\n'python main.py serps' -> Performs SERPS analysis\n'python main.py crawl https://example.com' -> crawls https://example.com/")
        sys.exit(1)

    command = sys.argv[1].lower()

    if command.startswith("serps"):
        print("Performing SERPs analysis for keywords in config file...")
        CrawlerFuncs().serps_analysis()
        
        
    elif command.startswith("crawl"):
        
        try:
            data = [website.strip() for website in sys.argv[2].split(',')]
            print(f"Crawling {data}...")
            crawl_multiple_websites_concurrently(data)
            
        except Exception as E:
            print("Invalid command! Usage: 'python main.py <command> <input data>'\nExample:\n'python main.py serps' -> Performs SERPS analysis\n'python main.py crawl https://example.com' -> crawls https://example.com/")
        
    else:
        print("Invalid command. Must start with 'serps' or 'crawl'.")


if __name__ == "__main__":
    main()


