from dataclasses import dataclass, field

@dataclass
class ProductItem:
    id: int
    name: str
    description: str
    price: float
    stock: int
    image_url: str = ""

@dataclass
class CartItem:
    product: ProductItem
    qty: int = 1

class AppState:
    def __init__(self):
        self.user_level = "user"  # 'user' or 'superUser'
        self.cart: dict[int, CartItem] = {}  # product_id -> CartItem
        self.cart = {}

state = AppState()
