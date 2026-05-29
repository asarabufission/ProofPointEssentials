from pydantic import BaseModel
from typing import Optional, List


class UserLicensesSchema(BaseModel):
    e_id: int
    licenses_count: Optional[int] = None
    active_billed_count: Optional[int] = None
    inactive_count: Optional[int] = None


class ProductSchema(BaseModel):
    e_id: int
    product_name: str
    description: Optional[str] = None
    status: Optional[str] = None
    package: Optional[str] = None
    start_date: Optional[str] = None


class JobResponse(BaseModel):
    status: str
    message: str
    csv_file: Optional[str] = None
    user_licenses: Optional[UserLicensesSchema] = None
    products: Optional[List[ProductSchema]] = None