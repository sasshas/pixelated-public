from typing import Any, Optional

from pydantic import BaseModel

# Where you are with a game, as picked from its page's status button. No status (NULL) is the Backlog.
PLAY_STATUSES = ("playing", "completed", "paused", "dropped")


class TitleSearch(BaseModel):
    title: str

class IGDBSearch(TitleSearch):
    pass


class BarcodeLookup(BaseModel):
    barcode: str


class GameCreate(BaseModel):
    title: str
    platform_id: Optional[int] = None
    item_type: Optional[str] = "game"
    quantity: Optional[int] = 1
    barcode: Optional[str] = None
    igdb_id: Optional[int] = None
    comicvine_id: Optional[str] = None
    hobbydb_id: Optional[str] = None
    mfc_id: Optional[str] = None
    release_date: Optional[str] = None
    publisher: Optional[str] = None
    developer: Optional[str] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    cover_url: Optional[str] = None
    region: Optional[str] = None
    condition: Optional[str] = None
    completeness: Optional[str] = None
    location: Optional[str] = None
    purchase_date: Optional[str] = None
    purchase_price: Optional[float] = None
    current_value: Optional[float] = None
    notes: Optional[str] = None
    is_wishlist: bool = False
    wishlist_max_price: Optional[float] = None
    character_name: Optional[str] = None
    series_name: Optional[str] = None
    scale: Optional[str] = None
    funko_number: Optional[str] = None
    vinyl_format: Optional[str] = None
    # One of PLAY_STATUSES; anything else is stored as no status.
    play_status: Optional[str] = None
    # How it plays (see lookup_service.play_modes_from_igdb); unknown keys are dropped.
    play_modes: Optional[dict[str, Any]] = None


class GameUpdate(GameCreate):
    title: Optional[str] = None
    platform_id: Optional[int] = None
    item_type: Optional[str] = None
    quantity: Optional[int] = None
    barcode: Optional[str] = None
    igdb_id: Optional[int] = None
    comicvine_id: Optional[str] = None
    hobbydb_id: Optional[str] = None
    mfc_id: Optional[str] = None
    release_date: Optional[str] = None
    publisher: Optional[str] = None
    developer: Optional[str] = None
    genre: Optional[str] = None
    description: Optional[str] = None
    cover_url: Optional[str] = None
    region: Optional[str] = None
    condition: Optional[str] = None
    completeness: Optional[str] = None
    location: Optional[str] = None
    purchase_date: Optional[str] = None
    purchase_price: Optional[float] = None
    current_value: Optional[float] = None
    notes: Optional[str] = None
    is_wishlist: Optional[bool] = None
    wishlist_max_price: Optional[float] = None
    character_name: Optional[str] = None
    series_name: Optional[str] = None
    scale: Optional[str] = None
    funko_number: Optional[str] = None
    vinyl_format: Optional[str] = None
    backdrop_url: Optional[str] = None
    # None keeps the current status; "" clears it. Setting a status takes the game out of Play Next.
    play_status: Optional[str] = None
    # None keeps what's saved; a dict (even {}) replaces it and marks it as set by hand.
    play_modes: Optional[dict[str, Any]] = None
    # True queues the game at the end of Play Next (and clears its status, so it is in the Backlog); False takes it
    # out; None leaves it as it is.
    play_next: Optional[bool] = None


class PlayNextOrder(BaseModel):
    # The queued games' ids, first to play first. Any queued game left out keeps its place after these.
    ids: list[int]


class PlatformCreate(BaseModel):
    name: str
    manufacturer: Optional[str] = None
    type: Optional[str] = None


class LotCreate(BaseModel):
    name: str
    purchase_date: Optional[str] = None
    seller: Optional[str] = None
    purchase_price_gross: Optional[float] = 0
    shipping_in: Optional[float] = 0
    fees_in: Optional[float] = 0
    other_costs: Optional[float] = 0
    notes: Optional[str] = None


class LotUpdate(BaseModel):
    name: Optional[str] = None
    purchase_date: Optional[str] = None
    seller: Optional[str] = None
    purchase_price_gross: Optional[float] = None
    shipping_in: Optional[float] = None
    fees_in: Optional[float] = None
    other_costs: Optional[float] = None
    notes: Optional[str] = None


class LotItemCreate(BaseModel):
    game_id: Optional[int] = None
    title_snapshot: Optional[str] = None
    platform_snapshot: Optional[str] = None
    item_type_snapshot: Optional[str] = None
    quantity: Optional[int] = 1
    estimated_value: Optional[float] = None
    cost_basis_override: Optional[float] = None
    status: Optional[str] = "inventory"
    notes: Optional[str] = None


class LotItemUpdate(BaseModel):
    game_id: Optional[int] = None
    unlink_game: bool = False
    title_snapshot: Optional[str] = None
    platform_snapshot: Optional[str] = None
    item_type_snapshot: Optional[str] = None
    quantity: Optional[int] = None
    estimated_value: Optional[float] = None
    cost_basis_override: Optional[float] = None
    clear_cost_basis_override: bool = False
    status: Optional[str] = None
    notes: Optional[str] = None


class LotSaleUpsert(BaseModel):
    sold_at: Optional[str] = None
    channel: Optional[str] = None
    sale_price_gross: Optional[float] = 0
    platform_fees: Optional[float] = 0
    shipping_out: Optional[float] = 0
    other_costs: Optional[float] = 0
    notes: Optional[str] = None
