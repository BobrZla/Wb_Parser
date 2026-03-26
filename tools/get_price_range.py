from loguru import logger
import requests
import json
from dto import DataPage
from common_data import HEADERS


class WbSearchParse:
    def __init__(self, search_str: str, cookies: dict = None):
        self.search_str = search_str
        self.cookies = cookies

        self.default_step = 5000 * 100
        self.max_search_count = 4000

        self.min_step = 10 * 100
        self.max_step = 50000 * 100

        self.max_split_deep = 10
        self.low_good_products = 5000

    def fetch_data(self, add_params: dict = None):
        params = {
            "ab_testid": "pmb_03",
            "appType": "1",
            "curr": "rub",
            "dest": "-1275627",
            "hide_vflags": "4294967296",
            "inheritFilters": "false",
            "lang": "ru",
            "page": "1",
            "query": self.search_str,
            "resultset": "filters",
            "sort": "popular",
            "spp": "30",
            "suppressSpellcheck": "false",
        }
        if add_params:
            params.update(add_params)
            logger.debug(add_params)

        response = requests.get(
            "https://www.wildberries.ru/__internal/u-search/exactmatch/ru/common/v18/search",
            params=params,
            cookies=self.cookies,
            headers=HEADERS,
        )

        if response.status_code == 200:
            return response.json()

        logger.error(f"WB_status_code: {response.status_code}")
        return None

    @staticmethod
    def _get_data_total(data: json):
        return data.get("data", {}).get("total")

    @staticmethod
    def _get_min_and_max_price(data: json) -> tuple:
        filters = data.get("data", {}).get("filters", [])

        for _filter in filters:
            if _filter.get("name") == "Цена":
                return _filter.get("minPriceU"), _filter.get("maxPriceU")
        return None, None

    def get_range_price(self, data: json) -> DataPage | None:
        if not data:
            return

        total = self._get_data_total(data=data)
        min_price, max_price = self._get_min_and_max_price(data=data)

        if not all([total, min_price, max_price]):
            return None

        return DataPage(min_price=min_price, max_price=max_price, total=total)

    def split_price_range(
        self, min_price, max_price, deep=0
    ) -> list[DataPage]:
        if deep > self.max_split_deep:
            logger.warning("превышена глубина дробления.")
            return []

        if max_price - min_price <= self.min_step:
            logger.warning("Достигли минимального шага.")
            response = self.fetch_data(
                add_params={"priceU": f"{min_price};{max_price}"}
            )
            data = self.get_range_price(response)

            return [DataPage(min_price, max_price, data.total) if data else 0]

        response = self.fetch_data(
            add_params={"priceU": f"{min_price};{max_price}"}
        )
        data = self.get_range_price(response)

        if not data:
            logger.error(f"Нет данных.")
            return []

        if data.total <= self.max_search_count:
            logger.info(f"Нашли - {data.total} позиций после дробления.")
            return [DataPage(min_price, max_price, data.total)]

        logger.warning(f"Дробим: {data.total}")

        mid = (min_price + max_price) // 2
        left = self.split_price_range(
            min_price=min_price, max_price=mid, deep=deep + 1
        )
        right = self.split_price_range(
            min_price=mid + 100, max_price=max_price, deep=deep + 1
        )

        return left + right

    def parse(self):
        logger.info(f"Начинаем парсинг: {self.search_str}")

        base_data = self.get_range_price(data=self.fetch_data())

        if not base_data:
            logger.error("Не удалось спарсить данные")
            return

        result: list[DataPage] = []
        step = self.default_step
        start_price = base_data.min_price

        while start_price < base_data.max_price:
            finish_price = min(start_price + step, base_data.max_price)

            logger.info(
                f"Диапозон цен {start_price/100} - {finish_price/100}, c шагом {step/100} рублей."
            )

            response = self.fetch_data(
                add_params={"priceU": f"{start_price};{finish_price}"}
            )
            data = self.get_range_price(data=response)

            if not data:
                logger.warning("Нет данных/товаров в этом ценовом диапазоне")
                start_price = finish_price
                step = self.max_step

                continue

            if data.total > self.max_search_count:
                logger.warning(
                    f"Слишком много товаров: {data.total}, дробим диапазон"
                )

                sub_range = self.split_price_range(start_price, finish_price)
                result.extend(sub_range)

                start_price = finish_price
                step = self.default_step
                continue

            if data.total < self.low_good_products:
                logger.info(f"Нашли мало товаров, увеличим шаг.")
                step = self.max_step

            else:
                step = self.default_step

            logger.info(f"Приняли диапазон {data.total}.")
            result.append((DataPage(start_price, finish_price, data.total)))
            start_price = finish_price

        logger.info(f"Всего достали {len(result)} диапазонов.")
        logger.info(result[1:5])
        return result
