import requests
from bs4 import BeautifulSoup
import csv
from urllib.parse import urljoin
import time
import json
import os

url = "https://books.toscrape.com/"

headers = {
    "User-Agent": "Mozilla/5.0"
}

progress_file = "progress.json"

if os.path.exists(progress_file):
    with open(progress_file, "r", encoding="utf-8") as file:
        progress = json.load(file)

    next_url = progress["next_url"]

    try:
        with open("books.csv", "r", newline="", encoding="utf-8-sig") as file:
            books_data = list(csv.DictReader(file, delimiter=";"))

    except FileNotFoundError:
        books_data = []

    print("Продолжаем сбор с:", next_url)
    print("Уже сохранено книг:", len(books_data))

else:
    next_url = url
    books_data = []

def get_books_from_page(html):
    soup = BeautifulSoup(html, "html.parser")

    books = soup.find_all("article", class_="product_pod")

    return books,soup

def save_to_csv(books_data):
    with open("books.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["Название", "Цена", "Рейтинг", "Ссылка", "Наличие"],
            delimiter=";"
        )

        writer.writeheader()
        writer.writerows(books_data)

    print("Данные сохранены в books.csv")



while next_url:
    for attempt in range(1, 4):
        try:
            response = requests.get(next_url, headers=headers, timeout=15)
            response.raise_for_status()
            break

        except requests.exceptions.RequestException as error:
            print(f"Попытка {attempt} не удалась: {error}")

            if attempt == 3:
                print("Не удалось загрузить страницу. Завершаем сбор.")
            else:
                time.sleep(2)

    else:
        break



    books, soup = get_books_from_page(response.text)

    print("Найдено книг:", len(books))

    for book in books:

        # Проверяем название и ссылку
        title_element = book.find("h3")
        link_element = title_element.find("a") if title_element else None

        if not link_element:
            print("Пропускаем книгу: ссылка не найдена")
            continue

        title = link_element.get("title")
        book_url = link_element.get("href")

        if not title or not book_url:
            print("Пропускаем книгу: нет названия или ссылки")
            continue

        # Проверяем цену
        price_element = book.find("p", class_="price_color")

        if price_element:
            price = price_element.get_text(strip=True)
        else:
            price = "Не указано"

        # Проверяем рейтинг
        rating_element = book.find("p", class_="star-rating")

        if rating_element and len(rating_element.get("class", [])) > 1:
            rating = rating_element.get("class")[1]
        else:
            rating = "Не указано"

        # Проверяем наличие
        availability_element = book.find(
            "p", class_="instock availability"
        )

        if availability_element:
            availability = availability_element.get_text(strip=True)
        else:
            availability = "Не указано"

        full_book_url = urljoin(next_url, book_url)

        books_data.append({
            "Название": title,
            "Цена": price,
            "Ссылка": full_book_url,
            "Рейтинг": rating,
            "Наличие": availability,
        })

    save_to_csv(books_data)

    next_page = soup.find("li", class_="next")

    if next_page and next_page.find("a"):
        next_url = urljoin(next_url, next_page.a.get("href"))
    else:
        next_url = None
    # Сохраняем адрес следующей страницы
    if next_url:
        with open(progress_file, "w", encoding="utf-8") as file:
            json.dump({"next_url": next_url}, file)
    else:
    # Если все страницы обработаны, удаляем файл прогресса
        if os.path.exists(progress_file):
            os.remove(progress_file)

    time.sleep(1)




print("Всего собрано книг:", len(books_data))
