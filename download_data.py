"""Загрузка набора данных California Housing."""
import requests

URL = ("https://raw.githubusercontent.com/ageron/handson-ml/master/"
       "datasets/housing/housing.csv")


def main(target="data/housing.csv"):
    """Скачивает CSV-файл и сохраняет его на диск."""
    response = requests.get(URL, timeout=30)
    response.raise_for_status()
    with open(target, "wb") as handle:
        handle.write(response.content)


if __name__ == "__main__":
    main()
