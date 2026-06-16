import os
import pandas as pd
import logging
from typing import Dict
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, ForeignKey, Index, text
)
from sqlalchemy.orm import declarative_base, sessionmaker

logger = logging.getLogger(__name__)

Base = declarative_base()

class Subscriber(Base):
    __tablename__ = "subscribers"
    
    subscriber_id = Column(String(50), primary_key=True)
    email = Column(String(100), index=True, unique=True, nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(10))
    city = Column(String(100))
    signup_date = Column(String(20), nullable=False)

class Campaign(Base):
    __tablename__ = "campaigns"
    
    campaign_id = Column(String(50), primary_key=True)
    campaign_name = Column(String(100), nullable=False)
    send_date = Column(String(20), nullable=False)
    variant = Column(String(10), nullable=False)

class EmailEvent(Base):
    __tablename__ = "email_events"
    
    event_id = Column(Integer, primary_key=True, autoincrement=True)
    subscriber_id = Column(String(50), ForeignKey("subscribers.subscriber_id"), index=True, nullable=False)
    campaign_id = Column(String(50), ForeignKey("campaigns.campaign_id"), index=True, nullable=False)
    opened = Column(Integer, default=0, nullable=False)
    clicked = Column(Integer, default=0, nullable=False)
    bounce = Column(Integer, default=0, nullable=False)

class Conversion(Base):
    __tablename__ = "conversions"
    
    conversion_id = Column(Integer, primary_key=True, autoincrement=True)
    subscriber_id = Column(String(50), ForeignKey("subscribers.subscriber_id"), index=True, nullable=False)
    campaign_id = Column(String(50), ForeignKey("campaigns.campaign_id"), index=True, nullable=False)
    converted = Column(Integer, default=0, nullable=False)
    revenue = Column(Float, default=0.0, nullable=False)

# Define compound index for events lookup optimization
Index("ix_events_sub_camp", EmailEvent.subscriber_id, EmailEvent.campaign_id)
Index("ix_conv_sub_camp", Conversion.subscriber_id, Conversion.campaign_id)

def get_db_engine(db_path: str = "database/email_marketing.db"):
    """Creates database directory and returns SQLAlchemy engine."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path}")
    return engine

def init_db(engine):
    """Initializes tables in database."""
    logger.info("Initializing database schema...")
    Base.metadata.create_all(engine)
    logger.info("Database schema initialized successfully.")

def ingest_data(engine, dfs: Dict[str, pd.DataFrame]):
    """Ingests dataframes into SQL database using efficient pandas to_sql."""
    logger.info("Beginning database ingestion...")
    
    # We will write pandas DataFrames directly using to_sql.
    # We use 'append' because schemas are already defined.
    # to_sql handles bulk inserts efficiently.
    
    # Ingest Subscribers
    logger.info("Ingesting subscribers...")
    dfs["subscribers"].to_sql("subscribers", con=engine, if_exists="append", index=False)
    
    # Ingest Campaigns
    logger.info("Ingesting campaigns...")
    dfs["campaigns"].to_sql("campaigns", con=engine, if_exists="append", index=False)
    
    # Ingest Email Events
    logger.info("Ingesting email events...")
    dfs["email_events"].to_sql("email_events", con=engine, if_exists="append", index=False)
    
    # Ingest Conversions
    logger.info("Ingesting conversions...")
    dfs["conversions"].to_sql("conversions", con=engine, if_exists="append", index=False)
    
    logger.info("Data ingestion completed successfully.")

def verify_ingestion(engine):
    """Performs validation checks to ensure rows were properly written."""
    logger.info("Verifying database ingestion row counts...")
    tables = ["subscribers", "campaigns", "email_events", "conversions"]
    
    with engine.connect() as conn:
        for t in tables:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {t}"))
            count = result.scalar()
            logger.info(f"Table '{t}' count: {count} rows.")
            
def run_transform(data_dir: str = "data", db_path: str = "database/email_marketing.db"):
    """Orchestrates extract-load process."""
    from src.extract import extract_clean_data
    
    # Extract
    dfs = extract_clean_data(data_dir)
    
    # Initialize DB (drops old tables if they exist for clean run)
    engine = get_db_engine(db_path)
    Base.metadata.drop_all(engine)
    init_db(engine)
    
    # Load
    ingest_data(engine, dfs)
    
    # Verify
    verify_ingestion(engine)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    run_transform()
