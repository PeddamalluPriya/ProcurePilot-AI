from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, Field, ConfigDict, model_validator

class PurchaseRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: str
    product_type: str
    material_grade: str
    length_mm: int = Field(gt=0)
    width_mm: int = Field(gt=0)
    height_mm: int = Field(gt=0)
    quantity: int = Field(gt=0)
    budget_inr: float = Field(gt=0)
    delivery_deadline_days: int = Field(gt=0)
    required_by: Optional[date] = None

class SupplierQuote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quote_id: str
    supplier_name: str
    product_description: str
    product_type: str
    material_grade: str
    length_mm: int = Field(gt=0)
    width_mm: int = Field(gt=0)
    height_mm: int = Field(gt=0)
    quantity: int = Field(gt=0)
    unit_price_inr: float = Field(ge=0)
    setup_charge_inr: float = Field(default=0, ge=0)
    freight_inr: Optional[float] = Field(default=None, ge=0)
    tax_rate: Optional[float] = Field(default=None, ge=0, le=1)
    moq: int = Field(gt=0)
    delivery_days: int = Field(gt=0)
    valid_until: date
    source_type: Literal["synthetic", "quoted", "unknown"] = "synthetic"
    source_file: Optional[str] = None
    evidence: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_tax_and_freight(self):
        # None means unknown; zero is an explicitly supplied zero.
        return self

class SupplierEvaluation(BaseModel):
    supplier_name: str
    status: Literal["ELIGIBLE", "INELIGIBLE", "REQUIRES_REVIEW"]
    reason: str
    goods_cost_inr: Optional[float] = None
    setup_charge_inr: Optional[float] = None
    freight_inr: Optional[float] = None
    tax_inr: Optional[float] = None
    landed_cost_inr: Optional[float] = None
    delivery_days: int
