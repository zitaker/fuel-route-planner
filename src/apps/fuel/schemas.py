"""Pydantic schemas for rows of the fuel prices CSV."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class FuelPriceRow(BaseModel):
    """One validated row of the fuel prices CSV."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    opis_id: int = Field(alias="OPIS Truckstop ID", gt=0)
    name: str = Field(alias="Truckstop Name", min_length=1)
    address: str = Field(alias="Address")
    city: str = Field(alias="City", min_length=1)
    state: str = Field(alias="State", min_length=2, max_length=2)
    price: Decimal = Field(alias="Retail Price", gt=0, max_digits=10, decimal_places=8)
