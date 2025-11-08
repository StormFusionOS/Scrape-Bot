import sys, os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from curl_cffi import requests
import pandas as pd
from config.read_properties import ReadConfig
import threading


class Proxy:
    lock = threading.Lock()
    def get_formatted_proxy_list():
        '''
        Gets proxys from env variables and returns them as a list
        '''        
        url = 'https://proxy.webshare.io/api/v2/proxy/list/download/pnxpnzgrowjedtpfqyefwfqitreiyjvwkubmcydc/-/any/username/direct/-/?plan_id=11962307'

        resp = requests.get(url)
        
        df = pd.DataFrame(data=[i.split(':') for i in resp.text.replace('\r', '').split('\n')], columns = ['proxy', 'port', 'username', 'password']).dropna()

        df['formatted_proxy'] = df['username']+":"+df['password']+"@"+df['proxy']+":"+df['port']

        proxies_list = df['formatted_proxy'].to_list()

        proxies = [{"http": proxy, "https": proxy} for proxy in proxies_list]

        return proxies
    
    def get_a_proxy():
        '''
        Returns one proxy. Gets the proxy list and proxy number, rotates the proxy, and updates ini file with new proxy number
        '''

        proxy_list = ReadConfig.get_proxy_list()
        proxy_number = ReadConfig.get_proxy_number()

        if len(proxy_list) == 0:
            return 'NO PROXY IN PROXY LIST','NO PROXY IN PROXY LIST'
        
        if len(proxy_list) >= proxy_number-1:
            proxy = proxy_list[proxy_number]        
        else:
            proxy = proxy_list[0]
        
        if proxy_number+1 < len(proxy_list):
            new_proxy_number = proxy_number+1
        else:
            new_proxy_number = 0

        with Proxy.lock:
            ReadConfig.update_ini_file('PROXY', 'PROXY_NUMBER', str(new_proxy_number))

        formatted_proxy = {"http": proxy, "https": proxy}

        return proxy, formatted_proxy





