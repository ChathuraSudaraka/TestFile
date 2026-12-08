from pydantic import BaseModel
from typing import Optional, Dict, List

class CompanySchema(BaseModel):
    name: str
    sector: Optional[str]
    category: Optional[str]
    description: Optional[str]
    location: Optional[str]
    meta_data: Optional[Dict] = None

class CompanyResponse(BaseModel):
    id: str
    name: str
    slug: str
    sector: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    meta_data: Optional[dict] = None

class SiteSchema(BaseModel):
    name: str
    sector: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    domain: Optional[str] = None
    parent_company_id: Optional[str] = None
    meta_data: Optional[Dict] = None

class SiteResponse(BaseModel):
    id: str
    name: str
    slug: str
    domain: str
    sector: Optional[str]
    category: Optional[str]
    description: Optional[str]
    parent_company_id: Optional[str]
    meta_data: Optional[dict]

class PaginatedSitesResponse(BaseModel):
    total: int
    page: int
    per_page: int
    sites: List[SiteResponse]