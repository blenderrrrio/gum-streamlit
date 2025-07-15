import csv
from curl_cffi import requests
from lxml import html
import time

# Настройки прокси и заголовков
PROXY = "http://user-jht456_T5leU-region-de:ZXD94kXnNXaq@eu.proxy.piaproxy.com:5000"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
}

START_URL = "https://www.kleinanzeigen.de/s-haushaltsgeraete/preis:500:1000/c176"

# XPaths для сбора ссылок и данных
XPATH_ITEM_LINKS = '//ul[contains(@class, "itemlist")]/li//h2/a/@href'
XPATH_TITLE = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/h1/text()'
XPATH_PRICE = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/div[2]/div[2]/div[2]/span/text()'

XPATH_INFO = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/div[1]/h2/text()'
# Новый xpath для счетчика просмотров
XPATH_VIEW_COUNT = '//div[@id="viewad-cntr"]/span[@id="viewad-cntr-num"]/text()'


def get_html(url):
    resp = requests.get(url, headers=HEADERS, proxies={"http": PROXY, "https": PROXY}, impersonate="chrome101")
    resp.raise_for_status()
    return resp.content


def parse_main_page(content):
    tree = html.fromstring(content)
    links = tree.xpath(XPATH_ITEM_LINKS)
    # Преобразуем относительные ссылки в абсолютные
    return ["https://www.kleinanzeigen.de" + link for link in links]




import re
import json



def extract_ad_id(url):
    # Всегда берем число между последним / и первым -
    m = re.search(r"/([0-9]+)-", url)
    if m:
        return m.group(1)
    # Если нет -, берем все после последнего /
    m2 = re.search(r"/([0-9]+)$", url)
    return m2.group(1) if m2 else None


def get_view_count(ad_id):
    if not ad_id:
        return ""
    api_url = f"https://www.kleinanzeigen.de/s-vac-inc-get.json?adId={ad_id}"
    try:
        resp = requests.get(api_url, headers=HEADERS, proxies={"http": PROXY, "https": PROXY}, impersonate="chrome101")
        resp.raise_for_status()
        data = resp.json()
        # Берем именно numVisits
        return str(data.get("numVisits", ""))
    except Exception as e:
        print(f"Ошибка получения view_count для adId={ad_id}: {e}")
        return ""

def parse_item_page(content, url):
    tree = html.fromstring(content)
    title = tree.xpath(XPATH_TITLE)
    price = tree.xpath(XPATH_PRICE)
    info = tree.xpath(XPATH_INFO)
    ad_id = extract_ad_id(url)
    view_count = get_view_count(ad_id)
    return {
        "title": title[0].strip() if title else "",
        "price": price[0].strip() if price else "",
        "info": info[0].strip() if info else "",
        "view_count": view_count,
    }



def main():
    main_html = get_html(START_URL)
    item_links = parse_main_page(main_html)
    print(f"Найдено товаров: {len(item_links)}")

    with open("items.csv", "w", newline='', encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "price", "info", "view_count", "url"])
        writer.writeheader()

    for url in item_links:
        try:
            item_html = get_html(url)
            data = parse_item_page(item_html, url)
            data["url"] = url
            # Записываем каждую строку сразу
            with open("items.csv", "a", newline='', encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["title", "price", "info", "view_count", "url"])
                writer.writerow(data)
            print(f"Собрано: {url}")
            time.sleep(1)  # пауза между запросами
        except Exception as e:
            print(f"Ошибка для {url}: {e}")

if __name__ == "__main__":
    main()
