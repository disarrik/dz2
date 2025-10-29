from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support import expected_conditions as EC
from fake_useragent import UserAgent
from bs4 import BeautifulSoup
import regex as re
import json
import time

def parse_cian_offers(data):
    offers = []

    for item in data:
        offer = {
            'offer_id': item.get('id') or item.get('offer_id'),
            'title': item.get('title'),
            'address': item.get('address') or item.get('location_name') or '',
            'district': None,
            'price': item.get('bargainTerms').get('price'),
            'total_area': item.get('totalArea') or item.get('total_area'),
            'rooms': item.get('roomsCount') or item.get('rooms'),
            'floor': item.get('floorNumber') or item.get('floor'),
            'floors_total': item.get('floorsCount') or item.get('floors_total'),
            'house_type': None,
            'year_built': None,
            'description': item.get('description'),
            'link': None,
        }

        # Получаем район/округ, если есть
        district = item.get('district') or item.get('geoName') or item.get('location') or {}
        if isinstance(district, dict):
            # может быть вложенный словарь с названием района
            offer['district'] = district.get('name') or district.get('title') or ''
        elif isinstance(district, str):
            offer['district'] = district

        # Тип дома и год постройки берём из вложенных полей
        building = item.get('building') or {}
        if isinstance(building, dict):
            offer['house_type'] = building.get('materialType') or building.get('type')
            offer['year_built'] = building.get('buildYear') or building.get('yearBuilt')

        # Ссылка на объявление
        link = item.get('link') or item.get('url') or item.get('fullUrl')
        if link:
            offer['link'] = link if link.startswith('http') else f'https://www.cian.ru{link}'
        
        description = item.get('description')
        if description:
            offer['description'] = description.replace('\n', ' ')

        offers.append(offer)

    return offers


def get_offers_from_page(page):
    URL = "https://www.cian.ru/cat.php?bbox=54.98850533946645%2C35.13809668365866%2C56.229041460876296%2C39.67545019928366&center=55.61369999784865%2C37.40677344147117&deal_type=sale&engine_version=2&offer_type=flat&region=1&zoom=9&p=" + str(page)


    ua = UserAgent()
    user_agent = ua.random

    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(f"user-agent={user_agent}")

    options = webdriver.ChromeOptions()
    service = Service()  

    driver = webdriver.Firefox(service=service, options=options)
    wait = WebDriverWait(driver, 10)

    driver.get(URL)

    time.sleep(5)

    result = driver.execute_script('''
    return window._cianConfig['frontend-serp'][141]['value']['results']['offers']
    ''')

    driver.quit()
    return parse_cian_offers(result)

all_offers = []
for i in range(1, 4):
    offers_page = get_offers_from_page(i)
    all_offers.extend(offers_page)

import csv

with open('cian_raw.csv', mode='w', newline='', encoding='utf-8') as file:
    writer = csv.DictWriter(file, fieldnames=list(all_offers[0].keys()))
    writer.writeheader()
    for row in all_offers:
        writer.writerow(row)
