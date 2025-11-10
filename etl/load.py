"""
Database Loading Module - Youth Digital Readiness Index
Loads processed data into PostgreSQL database
"""

import os
import logging
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatabaseLoader:
    """Handles loading data into PostgreSQL database"""
    
    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or os.getenv('DATABASE_URL', 
            'postgresql://postgres:password@localhost:5432/youth_readiness')
        
        try:
            self.engine = create_engine(self.database_url)
            logger.info("Database connection established")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            self.engine = None

    def create_tables(self, schema_file: str = "db/schema.sql"):
        """Create database tables from schema file"""
        if not self.engine:
            logger.error("No database connection available")
            return False
        
        try:
            schema_path = Path(schema_file)
            if not schema_path.exists():
                logger.error(f"Schema file not found: {schema_file}")
                return False
            
            with open(schema_path, 'r') as f:
                schema_sql = f.read()
            
            with self.engine.connect() as conn:
                # Execute schema in transaction
                conn.execute(text(schema_sql))
                conn.commit()
            
            logger.info("Database tables created successfully")
            return True
            
        except SQLAlchemyError as e:
            logger.error(f"Error creating tables: {e}")
            return False

    def load_countries(self, df: pd.DataFrame):
        """Load country reference data"""
        if not self.engine:
            return False
        
        try:
            # Extract unique countries from data
            countries_df = df[['iso3', 'country']].drop_duplicates()
            countries_df.columns = ['iso3', 'country_name']
            
            # Add region info (simplified)
            countries_df['region'] = 'Sub-Saharan Africa'
            countries_df['income_group'] = 'Mixed'
            
            # Load to database
            countries_df.to_sql('countries', self.engine, if_exists='append', 
                              index=False, method='multi')
            
            logger.info(f"Loaded {len(countries_df)} countries")
            return True
            
        except SQLAlchemyError as e:
            logger.error(f"Error loading countries: {e}")
            return False

    def load_raw_indicators(self, file_path: str = "data/processed/readiness_input.csv"):
        """Load raw indicators data"""
        if not self.engine:
            return False
        
        try:
            df = pd.read_csv(file_path)
            
            # Prepare for database
            indicators_df = df[['iso3', 'year', 'indicator_code', 'indicator_name', 'value', 'source']].copy()
            
            # Load to database
            indicators_df.to_sql('indicators_raw', self.engine, if_exists='append', 
                                index=False, method='multi')
            
            logger.info(f"Loaded {len(indicators_df)} raw indicator records")
            return True
            
        except Exception as e:
            logger.error(f"Error loading raw indicators: {e}")
            return False

    def load_readiness_features(self, file_path: str = "data/processed/readiness_features.csv"):
        """Load processed readiness features"""
        if not self.engine:
            return False
        
        try:
            df = pd.read_csv(file_path)
            
            # Select feature columns for database
            feature_cols = [
                'iso3', 'year', 'secondary_enrollment', 'youth_literacy',
                'internet_users', 'mobile_subscriptions', 'account_ownership',
                'mobile_money_usage', 'youth_unemployment', 'neet_rate'
            ]
            
            # Only include columns that exist in the dataframe
            available_cols = [col for col in feature_cols if col in df.columns]
            features_df = df[available_cols].copy()
            
            # Load to database
            features_df.to_sql('readiness_features', self.engine, if_exists='replace', 
                              index=False, method='multi')
            
            logger.info(f"Loaded {len(features_df)} readiness feature records")
            return True
            
        except Exception as e:
            logger.error(f"Error loading readiness features: {e}")
            return False

    def load_index_scores(self, file_path: str = "data/processed/index_scores.csv"):
        """Load final index scores"""
        if not self.engine:
            return False
        
        try:
            if not Path(file_path).exists():
                logger.warning(f"Index scores file not found: {file_path}")
                return False
            
            df = pd.read_csv(file_path)
            
            # Load to database
            df.to_sql('index_scores', self.engine, if_exists='replace', 
                     index=False, method='multi')
            
            logger.info(f"Loaded {len(df)} index score records")
            return True
            
        except Exception as e:
            logger.error(f"Error loading index scores: {e}")
            return False

    def verify_data_load(self):
        """Verify data was loaded correctly"""
        if not self.engine:
            return False
        
        try:
            with self.engine.connect() as conn:
                # Check record counts
                tables = ['countries', 'indicators_raw', 'readiness_features', 'index_scores']
                
                for table in tables:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    logger.info(f"{table}: {count} records")
                
                # Sample data check
                result = conn.execute(text("""
                    SELECT iso3, country_name, COUNT(*) as years 
                    FROM countries c 
                    LEFT JOIN readiness_features rf ON c.iso3 = rf.iso3 
                    GROUP BY iso3, country_name 
                    ORDER BY years DESC 
                    LIMIT 5
                """))
                
                logger.info("Sample data verification:")
                for row in result:
                    logger.info(f"  {row.iso3} ({row.country_name}): {row.years} years")
            
            return True
            
        except SQLAlchemyError as e:
            logger.error(f"Error verifying data: {e}")
            return False

    def full_load_pipeline(self):
        """Run complete data loading pipeline"""
        logger.info("Starting database loading pipeline...")
        
        # Create tables
        if not self.create_tables():
            return False
        
        # Load raw indicators first
        if not self.load_raw_indicators():
            logger.warning("Failed to load raw indicators, continuing...")
        
        # Load processed features
        features_path = "data/processed/readiness_features.csv"
        if Path(features_path).exists():
            # Load countries from features data
            df = pd.read_csv(features_path)
            self.load_countries(df)
            
            # Load features
            if not self.load_readiness_features(features_path):
                return False
        else:
            logger.error(f"Features file not found: {features_path}")
            return False
        
        # Load index scores if available
        self.load_index_scores()
        
        # Verify loading
        self.verify_data_load()
        
        logger.info("Database loading pipeline complete")
        return True

def main():
    """Main loading function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Load data into PostgreSQL database')
    parser.add_argument('--database-url', help='PostgreSQL connection URL')
    parser.add_argument('--schema-file', default='db/schema.sql', help='Schema file path')
    parser.add_argument('--features-file', default='data/processed/readiness_features.csv', 
                       help='Features file path')
    
    args = parser.parse_args()
    
    loader = DatabaseLoader(args.database_url)
    
    if loader.engine:
        success = loader.full_load_pipeline()
        if success:
            print("✅ Data loading completed successfully")
        else:
            print("❌ Data loading failed")
    else:
        print("❌ Could not connect to database")
        print("💡 Make sure PostgreSQL is running and DATABASE_URL is set")
        print("   Example: DATABASE_URL=postgresql://user:pass@localhost:5432/youth_readiness")

if __name__ == "__main__":
    main()