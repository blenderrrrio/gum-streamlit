import asyncio
import csv
import re
from lxml import html
import httpx
import dateparser
from datetime import datetime, timedelta

PROXY = "http://user-jht456_T5leU-region-de:ZXD94kXnNXaq@eu.proxy.piaproxy.com:5000"
transport = httpx.AsyncHTTPTransport(proxy=PROXY)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
}
START_URL = "https://www.kleinanzeigen.de/s-haushaltsgeraete/preis:500:1000/c176"
XPATH_ITEM_LINKS = '//ul[contains(@class, "itemlist")]/li//h2/a/@href'
XPATH_TITLE = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/h1/text()'
XPATH_PRICE = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/div[2]/div[2]/div[2]/span/text()'

XPATH_INFO = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/div[1]/h2/text()'
# Xpath для фото
XPATH_PHOTO = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[1]/div[1]/img/@src'
# Xpath для времени публикации
XPATH_PUBLISH_TIME = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/div[2]/div[2]/div[1]/span/text()'

SEM_LIMIT = 12  # Оптимально для скорости и стабильности


def extract_ad_id(url):
    m = re.search(r"/([0-9]+)-", url)
    if m:
        return m.group(1)
    m2 = re.search(r"/([0-9]+)$", url)
    return m2.group(1) if m2 else None


async def fetch_html(client, url):
    resp = await client.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


async def fetch_view_count(client, ad_id):
    if not ad_id:
        return ""
    api_url = f"https://www.kleinanzeigen.de/s-vac-inc-get.json?adId={ad_id}"
    try:
        resp = await client.get(api_url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return str(data.get("numVisits", ""))
    except Exception as e:
        print(f"Ошибка получения view_count для adId={ad_id}: {e}")
        return ""





XPATH_SKIP_ON_ITEM_PAGE = '/html/body/div[1]/div[2]/div/main/section[1]/section/section/article/div[3]/div[1]/li'

async def parse_item(client, url, sem, max_retries=3):
    async with sem:
        for attempt in range(1, max_retries + 1):
            try:
                html_text = await fetch_html(client, url)
                tree = html.fromstring(html_text)
                # Если на странице товара есть элемент по XPATH_SKIP_ON_ITEM_PAGE — пропускаем
                if tree.xpath(XPATH_SKIP_ON_ITEM_PAGE):
                    print(f"Пропущен (по XPATH_SKIP_ON_ITEM_PAGE): {url}")
                    return None
                title = tree.xpath(XPATH_TITLE)
                price = tree.xpath(XPATH_PRICE)
                info = tree.xpath(XPATH_INFO)
                photo = tree.xpath(XPATH_PHOTO)
                photo_url = photo[0] if photo else ""
                publish_time = tree.xpath(XPATH_PUBLISH_TIME)
                publish_time_val = publish_time[0].strip() if publish_time else ""
                ad_id = extract_ad_id(url)
                view_count = await fetch_view_count(client, ad_id)
                return {
                    "title": title[0].strip() if title else "",
                    "price": price[0].strip() if price else "",
                    "info": info[0].strip() if info else "",
                    "photo_url": photo_url,
                    "publish_time": publish_time_val,
                    "view_count": view_count,
                    "url": url
                }
            except Exception as e:
                print(f"Ошибка для {url} (попытка {attempt}): {e}")
                if attempt == max_retries:
                    return None



XPATH_SKIP_CARD = './div[2]/div[3]/div/a[1]/div'


async def main():
    async with httpx.AsyncClient(http2=True, follow_redirects=True, transport=transport) as client:
        stop_parsing = False
        page_num = 1
        with open("items_async.csv", "w", newline='', encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "price", "info", "photo_url", "publish_time", "view_count", "url"])
            writer.writeheader()
            while not stop_parsing:
                if page_num == 1:
                    page_url = START_URL
                else:
                    page_url = f"https://www.kleinanzeigen.de/s-haushaltsgeraete/preis:500:1000/seite:{page_num}/c176"
                main_html = await fetch_html(client, page_url)
                tree = html.fromstring(main_html)
                # Получаем все li с товарами
                li_items = tree.xpath('//ul[contains(@class, "itemlist")]/li')
                item_links = []
                for li in li_items:
                    # Если есть элемент по XPATH_SKIP_CARD — пропускаем
                    if li.xpath(XPATH_SKIP_CARD):
                        continue
                    link = li.xpath('.//h2/a/@href')
                    if link:
                        item_links.append("https://www.kleinanzeigen.de" + link[0])
                print(f"Найдено товаров на странице {page_num}: {len(item_links)}")
                sem = asyncio.Semaphore(SEM_LIMIT)
                tasks = [parse_item(client, url, sem) for url in item_links]
                results = await asyncio.gather(*tasks)
                # Проверяем publish_time
                for row in results:
                    if not row:
                        continue
                    # Парсим дату публикации
                    pub_time = dateparser.parse(row["publish_time"], languages=["de", "ru", "en"])
                    if pub_time:
                        now = datetime.now()
                        if (now - pub_time) > timedelta(days=2):
                            print(f"Встречен товар старше 2 дней: {row['publish_time']} ({row['title']}) — остановка парсинга.")
                            stop_parsing = True
                            break
                    writer.writerow(row)
                page_num += 1

if __name__ == "__main__":
    asyncio.run(main())
