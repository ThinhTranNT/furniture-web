"""Which products a query may see. The one place that hides products from visitors.

Every ORM query on Product is limited to what visitors may see, on its own, wherever it is
written: lists, details, joins and relationships. Admin code that needs more must say so:

    select(Product)                                  # visible to visitors
    select(Product).execution_options(**CURRENT)     # hidden ones too, but not the trash

Forgetting the option can therefore hide a product from an admin page, but never show a hidden
or trashed product to a visitor. Raw SQL and Product.__table__ bypass this; do not read
products with them.
"""
from sqlalchemy import event, true
from sqlalchemy.orm import Session, with_loader_criteria

from app.models.product import Product

_OPTION = "product_scope"
CURRENT = {_OPTION: "current"}  # the normal admin list: visible and hidden
TRASH = {_OPTION: "trash"}  # only trashed products
EVERY = {_OPTION: "every"}  # everything, e.g. to check that an SKU is free

_VISITOR = "visitor"
_CRITERIA = {
    _VISITOR: Product.trashed_at.is_(None) & Product.is_hidden.is_(False),
    "current": Product.trashed_at.is_(None),
    "trash": Product.trashed_at.is_not(None),
    "every": true(),
}
_LIMITS = {
    scope: with_loader_criteria(Product, criteria, include_aliases=True)
    for scope, criteria in _CRITERIA.items()
    if scope != "every"
}


@event.listens_for(Session, "do_orm_execute")
def limit_products(state):
    # Reloading a product already at hand is not a new search. Relationship loads
    # inherit the limit from the query that started them.
    if not state.is_select or state.is_column_load or state.is_relationship_load:
        return
    scope = state.execution_options.get(_OPTION, _VISITOR)
    if scope not in _CRITERIA:
        raise ValueError(f"Unknown product scope: {scope}")
    if scope != "every":
        state.statement = state.statement.options(_LIMITS[scope])
