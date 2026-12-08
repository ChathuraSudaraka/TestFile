from fastapi import (
    APIRouter, HTTPException, Form, Request, Query, Depends, Body
)

from fastapi.responses import JSONResponse


from core import config
from functions import *
from database import *

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm.attributes import flag_modified
from slugify import slugify

router = APIRouter(
    prefix="/companies",
    tags=["companies"],
    responses={404: {"description": "Not found"}}
)

async def generate_unique_slug(name: str, session: AsyncSession) -> str:
    slug = slugify(name)
    count = 1

    while True:
        result = await session.execute(select(Company).filter_by(slug=slug))
        existing_slug = result.scalars().first()

        if not existing_slug:
            break

        slug = f"{slug}-{count}"
        count += 1

    return slug


# --- COMPANIES --- #
@router.post("/add-company", response_model=dict, status_code=201)
async def add_company(
    company: CompanySchema,
    session: AsyncSession = Depends(db_dependency),
):
    """
    Add a new company to the database.

    ## Request Body:
    - **name** (`str`, required): The official name of the company.
    - **sector** (`str`, optional): The industry sector the company operates in.
    - **category** (`str`, optional): The specific category within the sector.
    - **description** (`str`, optional): A brief overview of the company's activities.
    - **location** (`str`, optional): The company's headquarters or main operating location.
    - **meta_data** (`dict`, optional): Additional structured data, including:
      - **parent_company** (`str`, optional): The parent company, if applicable.
      - **affiliates** (`list[str]`, optional): A list of related companies or brands.
      - **contact** (`dict`, optional): Contact details such as email and phone.
      - **legal** (`dict`, optional): Legal information like business status and incorporation date.
      - **business** (`dict`, optional): Business-related data such as revenue and employee count.
      - **people** (`list[str]`, optional): Key people associated with the company.

    ## Responses:
    - **201 Created**: Successfully added the company.
      ```json
      {
        "message": "Company added successfully",
        "company_id": "generated-uuid"
      }
      ```
    - **400 Bad Request**: The company already exists.
      ```json
      {
        "detail": "Company already exists"
      }
      ```
    - **422 Unprocessable Entity**: Invalid data format or missing required fields.

    ## Example Request:
    ```json
    {
      "name": "Example Media Inc",
      "sector": "Adult Entertainment",
      "category": "Streaming Platform",
      "description": "Leading provider of adult video streaming services.",
      "location": "San Francisco, CA",
      "meta_data": {
        "parent_company": "Aylo",
        "affiliates": ["Pornhub", "RedTube"],
        "contact": {
          "email": "support@example.com",
          "phone": "(555) 010-0100"
        },
        "legal": {
          "status": "Active",
          "incorporation_date": "2015-06-22"
        },
        "business": {
          "employees": 150,
          "revenue": "$50M"
        },
        "people": ["John Doe (CEO)", "Jane Smith (CTO)"]
      }
    }
    ```

    """
    # Check if company already exists
    existing_company = await session.execute(select(Company).filter_by(name=company.name))
    if existing_company.scalars().first():
        raise HTTPException(status_code=400, detail="Company already exists")

    # Create new company entry
    new_company = Company(
        id=generate_id('uuid'),
        name=company.name,
        slug=await generate_unique_slug(company.name, session),
        sector=company.sector,
        category=company.category,
        description=company.description,
        location=company.location,
        meta_data=company.meta_data
    )

    session.add(new_company)
    await session.commit()
    await session.refresh(new_company)

    return JSONResponse(status_code=201, content={"message": "Company added successfully", "company_id": new_company.id})

@router.get("/companies")
async def get_companies(
    query: str = None,  # Optional search query
    limit: int = Query(20, ge=1, le=100),  # Default 20 results, max 100
    offset: int = Query(0, ge=0),          # Start offset (default 0)
    session: AsyncSession = Depends(db_dependency),
):
    """
    Fetch companies with optional search and pagination.
    - `query`: partial match on company name (case-insensitive)
    - `limit`: number of results per page
    - `offset`: number of records to skip
    """
    stmt = select(Company)

    if query:
        stmt = stmt.filter(Company.name.ilike(f"%{query}%"))

    stmt = stmt.offset(offset).limit(limit)
    result = await session.execute(stmt)
    companies = result.scalars().all()

    companies_list = [
        {
            "id": company.id,
            "name": company.name,
            "slug": company.slug,
            "sector": company.sector,
            "category": company.category,
            "description": company.description,
            "location": company.location,
            "meta_data": company.meta_data
        }
        for company in companies
    ]

    return JSONResponse(
        status_code=200,
        content={
            "results": companies_list,
            "limit": limit,
            "offset": offset,
            "count": len(companies_list)
        }
    )

@router.get("/get-company-by-slug/{slug}", response_model=CompanyResponse)
async def get_company_by_slug(slug: str, session: AsyncSession = Depends(db_dependency)):
    company = await session.execute(select(Company).filter_by(slug=slug))
    company = company.scalars().first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return company


@router.get("/get-company-by-id/{company_id}", response_model=CompanyResponse)
async def get_company_by_id(
    company_id: str,
    session: AsyncSession = Depends(db_dependency),
):
    """
    Fetch a company by its unique ID.

    ## Path Parameters:
    - `company_id` (`str`, required): The unique identifier of the company.

    ## Responses:
    - **200 OK**: Returns company details.
    - **404 Not Found**: If the company does not exist.

    ## Example Request:
    `GET /companies/123e4567-e89b-12d3-a456-426614174000`

    ## Example Response:
    ```json
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "name": "Example Media Inc",
      "sector": "Adult Entertainment",
      "category": "Streaming Platform",
      "description": "Leading provider of adult video streaming services.",
      "location": "San Francisco, CA",
      "meta_data": {
        "parent_company": "Aylo",
        "affiliates": ["Pornhub", "RedTube"],
        "contact": {
          "email": "support@example.com",
          "phone": "(555) 010-0100"
        }
      }
    }
    ```
    """
    company = await session.execute(select(Company).filter_by(id=company_id))
    company = company.scalars().first()

    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    return company

@router.put("/edit-company/{company_id}", response_model=dict, status_code=200)
async def edit_company(
    company_id: str,
    company_update: CompanySchema,
    session: AsyncSession = Depends(db_dependency),
):
    """
    Edit an existing company and its metadata by ID.

    ## Path Parameters:
    - `company_id` (`str`, required): The unique identifier of the company to edit.

    ## Request Body:
    - **name** (`str`, optional): Updated company name.
    - **sector** (`str`, optional): Updated industry sector.
    - **category** (`str`, optional): Updated category within the sector.
    - **description** (`str`, optional): Updated company description.
    - **location** (`str`, optional): Updated company location.
    - **meta_data** (`dict`, optional): Updated structured metadata, including:
      - **parent_company** (`str`, optional): Updated parent company.
      - **affiliates** (`list[str]`, optional): Updated list of affiliates.
      - **contact** (`dict`, optional): Updated contact details.
      - **legal** (`dict`, optional): Updated legal information.
      - **business** (`dict`, optional): Updated business data.
      - **people** (`list[str]`, optional): Updated key people.

    ## Responses:
    - **200 OK**: Successfully updated the company.
      ```json
      {
        "message": "Company updated successfully",
        "company_id": "updated-uuid"
      }
      ```
    - **404 Not Found**: If the company does not exist.
      ```json
      {
        "detail": "Company not found"
      }
      ```
    - **400 Bad Request**: If the updated name already exists for another company.
      ```json
      {
        "detail": "Company name already in use"
      }
      ```
    - **422 Unprocessable Entity**: Invalid data format.

    ## Example Request:
    ```json
    {
      "name": "Example Media Inc",
      "description": "Updated: Premier adult streaming service with global reach.",
      "meta_data": {
        "contact": {
          "email": "newsupport@example.com",
          "phone": "(555) 010-0199"
        },
        "business": {
          "employees": 200,
          "revenue": "$75M"
        }
      }
    }
    ```

    ## Example Response:
    ```json
    {
      "message": "Company updated successfully",
      "company_id": "123e4567-e89b-12d3-a456-426614174000"
    }
    ```
    """
    # Fetch the existing company
    company = await session.execute(select(Company).filter_by(id=company_id))
    company = company.scalars().first()

    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    # Check if the updated name is already in use by another company
    if company_update.name and company_update.name != company.name:
        existing_company = await session.execute(select(Company).filter_by(name=company_update.name))
        if existing_company.scalars().first():
            raise HTTPException(status_code=400, detail="Company name already in use")

    # Update only the provided fields
    if company_update.name is not None:
        company.name = company_update.name
    if company_update.sector is not None:
        company.sector = company_update.sector
    if company_update.category is not None:
        company.category = company_update.category
    if company_update.description is not None:
        company.description = company_update.description
    if company_update.location is not None:
        company.location = company_update.location
    if company_update.meta_data is not None:
        # Merge existing metadata with updates (preserves unmentioned fields)
        current_meta = company.meta_data or {}
        updated_meta = {**current_meta, **company_update.meta_data}
        company.meta_data = updated_meta

    # Commit the changes
    await session.commit()
    await session.refresh(company)

    return JSONResponse(status_code=200, content={"message": "Company updated successfully", "company_id": company.id})
# --- COMPANIES --- #



# --- SITES --- #
@router.post("/add-site", response_model=dict, status_code=201)
async def add_site(
    site: SiteSchema,
    session: AsyncSession = Depends(db_dependency),
):
    """
    Add a new site to the database.
    """
    existing_site = await session.execute(select(Site).filter_by(domain=site.domain))
    if existing_site.scalars().first():
        raise HTTPException(status_code=400, detail="Site already exists")

    new_site = Site(
        id=generate_id('uuid'),
        name=site.name,
        slug=await generate_unique_slug(site.name, session),
        domain=site.domain,
        sector=site.sector,
        category=site.category,
        description=site.description,
        parent_company_id=site.parent_company_id,
        meta_data=site.meta_data if site.meta_data else {},
    )

    session.add(new_site)
    await session.commit()
    await session.refresh(new_site)

    return JSONResponse(status_code=201, content={"message": "Site added successfully", "site_id": new_site.id})

@router.get(
    "/sites",
    response_model=PaginatedSitesResponse,
    summary="Get a paginated list of sites with optional search query"
)
async def get_sites(
    query: Optional[str] = Query(None, description="Search by site name (case-insensitive)"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Number of results per page"),
    session: AsyncSession = Depends(db_dependency),
):
    """
    Fetch a paginated list of sites from the database.

    - If a `query` is provided, returns sites with names containing the query (case-insensitive).
    - Pagination is controlled with `page` and `per_page`.
    """
    stmt = select(Site)
    if query:
        stmt = stmt.filter(Site.name.ilike(f"%{query}%"))

    total_result = await session.execute(stmt)
    total_sites = total_result.scalars().all()
    total = len(total_sites)

    # Pagination logic
    stmt = stmt.offset((page - 1) * per_page).limit(per_page)
    result = await session.execute(stmt)
    paginated_sites = result.scalars().all()

    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "sites": [
            {
                "id": site.id,
                "name": site.name,
                "slug": site.slug,
                "domain": site.domain,
                "sector": site.sector,
                "category": site.category,
                "description": site.description,
                "parent_company_id": site.parent_company_id,
                "meta_data": site.meta_data,
            }
            for site in paginated_sites
        ],
    }

@router.get("/get-site-by-slug/{slug}", response_model=SiteResponse)
async def get_site_by_slug(slug: str, session: AsyncSession = Depends(db_dependency)):
    """
    Fetch a site by its unique slug.
    """
    site = await session.execute(select(Site).filter_by(slug=slug))
    site = site.scalars().first()

    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    return site

@router.get("/get-site-by-id/{site_id}", response_model=SiteResponse)
async def get_site_by_id(site_id: str, session: AsyncSession = Depends(db_dependency)):
    """
    Fetch a site by its unique ID.
    """
    site = await session.execute(select(Site).filter_by(id=site_id))
    site = site.scalars().first()

    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    return site

@router.put("/edit-site/{site_id}", response_model=dict, status_code=200)
async def edit_site(
    site_id: str,
    site_update: SiteSchema,
    session: AsyncSession = Depends(db_dependency),
):
    """
    Edit an existing site and its metadata by ID.
    """
    site = await session.execute(select(Site).filter_by(id=site_id))
    site = site.scalars().first()

    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    if site_update.name and site_update.name != site.name:
        existing_site = await session.execute(select(Site).filter_by(name=site_update.name))
        if existing_site.scalars().first():
            raise HTTPException(status_code=400, detail="Site name already in use")

    # Update fields if provided
    if site_update.name:
        site.name = site_update.name
    if site_update.domain:
        site.domain = site_update.domain
    if site_update.sector:
        site.sector = site_update.sector
    if site_update.category:
        site.category = site_update.category
    if site_update.description:
        site.description = site_update.description
    if site_update.parent_company_id:
        site.parent_company_id = site_update.parent_company_id
    if site_update.meta_data:
        site.meta_data = {**(site.meta_data or {}), **site_update.meta_data}

    await session.commit()
    await session.refresh(site)

    return JSONResponse(status_code=200, content={"message": "Site updated successfully", "site_id": site.id})

# --- SITES --- #


# --- NEWS --- #
@router.get("/search-news")
async def search_news(
    query: Optional[str] = "porn",
):
    """
    Fetch news articles from NewsAPI based on a custom query.

    ## Query Parameters:
    - `query` (`str`, optional): Search term for news articles. Defaults to "porn".

    ## Responses:
    - **200 OK**: Returns news articles matching the query.
      ```json
      {
        "status": "ok",
        "totalResults": 100,
        "articles": [
          {
            "source": {"id": null, "name": "Example.com"},
            "author": "John Doe",
            "title": "Sample News Article",
            "description": "Description of the news article",
            "url": "https://example.com/article",
            "urlToImage": "https://example.com/image.jpg",
            "publishedAt": "2025-06-14T08:00:00Z",
            "content": "Content of the article"
          },
          ...
        ]
      }
      ```
    - **400 Bad Request**: If the query is empty or invalid.
    - **500 Internal Server Error**: If the NewsAPI request fails.
    """
    if not query or query.strip() == "":
        raise HTTPException(status_code=400, detail="Query parameter cannot be empty")

    api_key = config.NEWSAPI_KEY
    if not api_key:
        raise HTTPException(status_code=503, detail="NEWSAPI_KEY is not configured")
    url = f"https://newsapi.org/v2/everything?q={query}&apiKey={api_key}"

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            return JSONResponse(status_code=200, content={
                "status": data.get("status"),
                "totalResults": data.get("totalResults"),
                "articles": data.get("articles", [])
            })
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=500, detail=f"NewsAPI request failed: {str(e)}")
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Error connecting to NewsAPI: {str(e)}")
# --- NEWS --- #



# --- ANALYTICS --- #
@router.get("/analytics")
async def get_dashboard_analytics(
    session: AsyncSession = Depends(db_dependency),
):
    """
    Fetch total number of companies and sites for dashboard display.

    ## Responses:
    - **200 OK**: Returns total counts.
      ```json
      {
        "total_companies": 150,
        "total_sites": 400
      }
      ```
    - **404 Not Found**: If no data is available.
    """
    # Total companies
    total_companies = (await session.execute(select(func.count(Company.id)))).scalar_one()
    total_sites = (await session.execute(select(func.count(Site.id)))).scalar_one()

    if not (total_companies or total_sites):
        raise HTTPException(status_code=404, detail="No data available")

    return JSONResponse(status_code=200, content={
        "total_companies": total_companies,
        "total_sites": total_sites
    })
# --- ANALYTICS --- #