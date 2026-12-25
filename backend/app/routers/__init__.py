from app.routers.products import router as products_router
from app.routers.categories import router as categories_router
from app.routers.rooms import router as rooms_router
from app.routers.contact_clicks import router as contact_clicks_router

__all__ = ["products_router", "categories_router", "rooms_router", "contact_clicks_router"]
