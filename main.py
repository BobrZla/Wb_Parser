from tools.get_price_range import WbSearchParse
from tools.catalog_parser import WbCatalogAsyncFetch
from tools.get_token_wb import get_token
import asyncio
from loguru import logger
from common_data import HEADERS_DETAIL
from tools.models import ProductsModels
from tools.get_data_item import added_data_detail
from save_data import SaveWbData


def parse(search_str):
    cookies = {"x_wbaas_token": get_token()}
    price_ranges = WbSearchParse(search_str=search_str, cookies=cookies).parse()
    fetcher = WbCatalogAsyncFetch(search_str=search_str, pages=price_ranges, cookies=cookies)

    results = asyncio.run(fetcher.fetch_all())

    logger.info('Результаты получены.')

    all_sku = []
    product_models = []
    for sku_data in results:
        all_sku.extend([sku.get('id') for sku in sku_data.get('products', [])])
        items_info = ProductsModels.model_validate(sku_data)
        if items_info.products:
            product_models.extend(items_info.products)
    logger.info('Добавляем детали.')
    product_models = added_data_detail(product_models, headers=HEADERS_DETAIL)
    SaveWbData().wb_save(products=product_models)
    logger.info(f'Достали {len(all_sku)} товаров')
    all_sku = set(all_sku)

    logger.success(f'Из них {len(all_sku)} уникальных.')



if __name__ == '__main__':
    parse(search_str='пальто из натуральной шерсти')
