import os
import pyexcel as pe
from loguru import logger
from datetime import datetime

from tools.models import ProductModel

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


class SaveWbData:
    def __init__(self, filename: str = "wb"):
        self.filename = filename

    @staticmethod
    def now_for_title():
        current_datetime = datetime.now()
        formatted_datetime = current_datetime.strftime("%Y-%m-%d_%H-%M-%S")
        return formatted_datetime

    def generate_filepath(self, filename):
        """Генерирует абсолютный путь к файлу в папке results"""
        timestamp = self.now_for_title()
        filename_with_timestamp = f"{filename}-{timestamp}.xlsx"
        full_path = os.path.join(RESULTS_DIR, filename_with_timestamp)
        return full_path, filename_with_timestamp

    def book_save_to_path(self, book_data, filename=None):
        """Сохраняет книгу Excel с указанным именем файла"""
        if filename is None:
            filename = self.filename
            
        file_path, full_filename = self.generate_filepath(filename=filename)
        logger.debug(file_path)

        new_book = pe.Book(book_data)
        new_book.save_as(file_path)
        return full_filename

    def prepare_data(self, products: list[ProductModel]):
        """Подготавливает данные для сохранения в Excel"""
        data = [
            ["Ссылка на товар",
             "Артикул",
             "Название",
             "Цена",
             "Описание",
             "Ссылки на изображения через запятую",
             "Все характеристики с сохранением их структуры",
             "Название селлера",
             "Ссылка на селлера",
             "Размеры товара через запятую",
             "Остатки по товару (число)",
             "Рейтинг",
             "Количество отзывов",
             ],
        ]

        all_saved_sku = []  # для контроля дублей
        for product in products:
            if not product:
                continue

            if str(product.id) in all_saved_sku:
                continue

            all_saved_sku.append(str(product.id))

            data.append(
                [f"\u200Bhttps://www.wildberries.ru/catalog/{product.id}/detail.aspx",
                product.id,
                product.name,
                product.price_rub,
                product.description,
                product.image_links,
                product.characteristics,
                product.supplier,
                f"https://www.wildberries.ru/seller/{product.supplierId}",
                product.sizes_str,
                product.totalQuantity,
                product.nmReviewRating,
                product.nmFeedbacks
                ]
            )
        return data

    def filter_products(self, products: list[ProductModel]):
        """Фильтрует товары по условиям: цена < 10000 и рейтинг > 4.5"""
        filtered_products = []
        all_saved_sku = []  # для контроля дублей
        
        for product in products:
            if not product:
                continue
                
            if str(product.id) in all_saved_sku:
                continue
                
            # Проверяем условия фильтрации
            price = product.price_rub if product.price_rub is not None else float('inf')
            rating = product.nmReviewRating if product.nmReviewRating is not None else 0
            country = product.product_country if product.product_country is not None else 'country'
            
            if price < 10000 and rating > 4.5 and country == 'Россия':
                all_saved_sku.append(str(product.id))
                filtered_products.append(product)
                
        return filtered_products

    def wb_save(self, products: list[ProductModel]):
        """Сохраняет два файла: все товары и отфильтрованные"""
        
        # Подготавливаем данные для всех товаров
        all_data = self.prepare_data(products)
        book_data_all = {"Sheet_1": all_data}
        
        # Сохраняем файл со всеми товарами
        full_filename_all = self.book_save_to_path(book_data_all)
        logger.info(f"Сохранён файл со всеми товарами: {full_filename_all}")
        
        # Фильтруем товары
        filtered_products = self.filter_products(products)
        
        if filtered_products:
            # Подготавливаем данные для отфильтрованных товаров
            filtered_data = self.prepare_data(filtered_products)
            book_data_filtered = {"Sheet_1": filtered_data}
            
            # Сохраняем файл с отфильтрованными товарами
            full_filename_filtered = self.book_save_to_path(
                book_data_filtered, 
                filename=f"{self.filename}_filtered"
            )
            logger.info(f"Сохранён файл с отфильтрованными товарами (цена < 10000, рейтинг > 4.5): {full_filename_filtered}")
            logger.info(f"Количество отфильтрованных товаров: {len(filtered_products)}")
        else:
            logger.warning("Нет товаров, подходящих под условия фильтрации (цена < 10000 и рейтинг > 4.5)")
        
        return full_filename_all