from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy import (
    Column, 
    String, 
    MetaData, 
    DateTime,
    Date,
    JSON, 
    ForeignKey, 
    Numeric, 
    UniqueConstraint,
    Integer
)

import datetime as dt
from sqlalchemy.orm import relationship


metadata = MetaData()
Base = declarative_base(metadata=metadata)

class Log(Base):
    __tablename__ = 'service_log'
    id = Column(String, primary_key=True, unique=True)
    levelname = Column(String(50))
    message = Column(String(50))
    datetime  = Column(DateTime)
    meta_data = Column(JSON)


class Cache(Base):
    __tablename__ = 'service_cache'
    id = Column(String, primary_key=True, unique=True)
    last_edited = Column(DateTime, default=dt.datetime.utcnow)
    meta_data = Column(JSON)
    
class Pornstar(Base):
    __tablename__ = 'pornstars'

    id = Column(String, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, onupdate=dt.datetime.utcnow, default=dt.datetime.utcnow)
    meta_data = Column(JSON)

class HistoricalRevenue(Base):
    __tablename__ = 'historical_revenue'

    id = Column(Integer, primary_key=True, index=True)
    pornstar_id = Column(Integer, ForeignKey('pornstars.id', ondelete='CASCADE'), nullable=False)
    revenue_date = Column(Date, nullable=False)
    revenue_amount = Column(Numeric(10, 2), nullable=False)

    __table_args__ = (UniqueConstraint('pornstar_id', 'revenue_date', name='unique_pornstar_date'),)


class APIData(Base):
    __tablename__ = 'api_data'

    id = Column(Integer, primary_key=True, index=True)
    pornstar_id = Column(Integer, ForeignKey('pornstars.id', ondelete='CASCADE'), nullable=False)
    fetched_at = Column(DateTime, default=dt.datetime.utcnow)
    raw_data = Column(JSON, nullable=False)

class Task(Base):
    __tablename__ = 'service_tasks'
    id = Column(String, primary_key=True, unique=True, index=True)
    user_id = Column(String, nullable=True, index=True)
    datetime = Column(DateTime, default=dt.datetime.utcnow)
    status = Column(String(100), nullable=False)
    meta_data = Column(MutableDict.as_mutable(JSON), default={})

class ScrapingProject(Base):
    __tablename__ = "scraping_projects"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    datetime = Column(DateTime, default=dt.datetime.utcnow)
    project_name = Column(String, unique=True, index=True)
    meta_data = Column(MutableDict.as_mutable(JSON), default={})
    current_task_id = Column(String, nullable=True) 

class Company(Base):
    __tablename__ = 'companies'
    
    id = Column(String, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)
    slug = Column(String(255), unique=True, nullable=False)
    sector = Column(String(100))
    category = Column(String(100))
    description = Column(String)
    location = Column(String)
    date_gathered = Column(DateTime, default=dt.datetime.utcnow)
    meta_data = Column(MutableDict.as_mutable(JSON), default={}) # Stores company overview, contact, legal, personnel, social media, urls
    
    affiliated_sites = relationship("Site", back_populates="parent_company")
    affiliated_companies = relationship("Site", back_populates="parent_company", overlaps="affiliated_sites")

class Site(Base):
    __tablename__ = 'sites'
    
    id = Column(String, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)
    slug = Column(String(255), unique=True, nullable=False)
    domain = Column(String(255), unique=True)
    sector = Column(String(100))
    category = Column(String(100))
    description = Column(String)
    date_gathered = Column(DateTime, default=dt.datetime.utcnow)
    meta_data = Column(MutableDict.as_mutable(JSON), default={})  # Stores company overview, contact, legal, personnel, social media, urls

    parent_company_id = Column(String, ForeignKey('companies.id'))
    parent_company = relationship("Company", back_populates="affiliated_sites")


class UserInteraction(Base):
    __tablename__ = 'user_interactions'

    id = Column(String, primary_key=True, index=True)
    type = Column(String(255), nullable=False)
    value = Column(String(255), nullable=False)
    meta_data = Column(MutableDict.as_mutable(JSON), default={})
    datetime = Column(DateTime, default=dt.datetime.utcnow)
    

class Keyword(Base):
    __tablename__ = 'keywords'

    id = Column(String, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, onupdate=dt.datetime.utcnow, default=dt.datetime.utcnow)
    meta_data = Column(JSON)


class KeywordHistoricalRevenue(Base):
    __tablename__ = 'keyword_historical_revenue'

    id = Column(Integer, primary_key=True, index=True)
    keyword_id = Column(Integer, ForeignKey('keywords.id', ondelete='CASCADE'), nullable=False)
    revenue_date = Column(Date, nullable=False)
    revenue_amount = Column(Numeric(10, 2), nullable=False)

    __table_args__ = (UniqueConstraint('keyword_id', 'revenue_date', name='unique_keyword_data'),)
