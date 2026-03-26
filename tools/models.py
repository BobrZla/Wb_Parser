from pydantic import BaseModel, model_validator, field_validator
from typing import Optional, List, Any


class Size(BaseModel):
    name: str
    price: dict


class ProductModel(BaseModel):
    id: int # Артикул
    name: str # Название
    # priceU: Optional[float] = None #
    brand: str # бренд
    supplier: str = None # название селлера
    supplierId: int # айди селлера - для ссылки на него
    supplier_link: Optional[str] = None
    totalQuantity: int # Остатки товара
    nmReviewRating: Optional[float] # Рейтинг товара
    nmFeedbacks: Optional[int] # Количество отзывов
    pics: int # Количество фотографий
    image_links: Optional[str] = None #
    description: Optional[str] = None # Описание
    characteristics: Optional[str] = None # Достать из options карточки.
    sizes: Optional[List[Size]] = None # размеры товаров
    product_country: Optional[str] = None # Сюда засунем страну производства

    @property
    def priceU(self) -> Optional[int]:
        if self.sizes and len(self.sizes) > 0:
            return self.sizes[0].price.get('product')
        return None
    
    @property
    def basic_price(self) -> Optional[int]:
        if self.sizes and len(self.sizes) > 0:
            return self.sizes[0].price.get('basic')
        return None
    
    @property
    def price_rub(self) -> Optional[float]:
        if self.priceU:
            return self.priceU / 100
        return None
    
    @property
    def sizes_str(self) -> Optional[str]:
        if self.sizes:
            return ', '.join([size.name for size in self.sizes])
        return None

class ProductsModels(BaseModel):
    products: List[ProductModel]