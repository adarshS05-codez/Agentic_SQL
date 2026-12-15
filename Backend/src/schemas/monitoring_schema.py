from pydantic import BaseModel
from decimal import Decimal


class KPIResponse(BaseModel):
    total_revenue: Decimal
    total_orders: int
    average_order_value: Decimal
    cancellation_rate: Decimal
    payment_failure_rate: Decimal


class SalesTrendPoint(BaseModel):
    period: str
    revenue: Decimal
    orders: int


class CategorySalesPoint(BaseModel):
    category: str
    revenue: Decimal
    units: int


class CitySalesPoint(BaseModel):
    city: str
    revenue: Decimal
    orders: int


class ProductSalesPoint(BaseModel):
    product_name: str
    category: str | None
    units: int
    revenue: Decimal


class AnalyticsOverviewResponse(BaseModel):
    kpis: KPIResponse
    trends: list[SalesTrendPoint]
    categories: list[CategorySalesPoint]
    cities: list[CitySalesPoint]
    top_products: list[ProductSalesPoint]


class AnomalyResponse(BaseModel):
    id: int
    metric_name: str
    observed_value: Decimal
    expected_value: Decimal
    deviation_percentage: Decimal
    severity: str
    description: str | None
    status: str

    model_config = {"from_attributes": True}
