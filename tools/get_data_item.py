from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List
import requests
from tools.get_basket_id import get_num_basket
from tools.models import ProductModel
from loguru import logger


def added_data_detail(product_models: List[ProductModel], headers: dict, max_workers: int = 10):
    
    def process_product(product):
        """Обработка одного товара в отдельном потоке"""
        headers_copy = headers.copy()
        headers_copy['Referer'] = f'https://www.wildberries.ru/catalog/{product.id}/detail.aspx'
        
        short_id = product.id // 100000
        part = product.id // 1000
        basket = get_num_basket(short_id=short_id)
        
        url = f'https://basket-{basket}.wbbasket.ru/vol{short_id}/part{part}/{product.id}/info/ru/card.json'
        
        try:
            response = requests.get(url, headers=headers_copy, timeout=10)
            
            if response.status_code == 200:
                data_detail = response.json()
                product.description = data_detail.get('description', '')
                
                base_images_url = f"https://basket-{basket}.wbbasket.ru/vol{short_id}/part{part}/{product.id}/images/big/"
                product.image_links = "\u200B" + ",".join(
                    base_images_url + f"{i}.webp"
                    for i in range(1, product.pics + 1)
                )
                
                options = data_detail.get('options', [])
                product.characteristics = ",".join(
                    f"{i.get('name')}:{i.get('value')}"
                    for i in options if i.get('name') and i.get('value')
                )
                for option in options:
                    if option.get('name') == "Страна производства":
                        product.product_country = option.get('value', '')
                        break
        except Exception as e:
            logger.error(f'{product.id} - {e}')
        
        return product
    
    results = []
    total = len(product_models)
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_product, product): product for product in product_models}
        
        for i, future in enumerate(as_completed(futures)):
            try:
                result = future.result()
                results.append(result)
                
                if (i + 1) % 100 == 0:
                    logger.info(f'Прогресс: {i + 1}/{total} ({((i + 1)/total)*100:.1f}%)')
                    
            except Exception as e:
                logger.error(f'Ошибка: {e}')
                results.append(futures[future])
    
    logger.info(f'Завершено! Обработано {len(results)} товаров')
    return results
