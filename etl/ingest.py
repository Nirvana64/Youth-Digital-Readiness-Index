"""
Data Ingestion Module - Youth Digital Readiness Index
Fetches data from World Bank API, ILO, and Global Findex sources
"""

import os
import time
import logging
import requests
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DataIngester:
    """Handles data ingestion from multiple sources"""
    
    def __init__(self, base_dir: str = "data"):
        self.base_dir = Path(base_dir)
        self.raw_dir = self.base_dir / "raw"
        self.processed_dir = self.base_dir / "processed"
        
        # Create directories
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        
        # World Bank API indicators
        self.wb_indicators = {
            'SE.SEC.ENRR': 'secondary_enrollment',
            'SE.ADT.LITR.ZS': 'youth_literacy', 
            'IT.NET.USER.ZS': 'internet_users',
            'IT.CEL.SETS.P2': 'mobile_subscriptions'
        }
        
        # African country codes (sample)
        self.african_countries = [
            'NGA', 'KEN', 'GHA', 'ZAF', 'ETH', 'UGA', 
            'TZA', 'RWA', 'SEN', 'CMR', 'CIV', 'BFA'
        ]

    def fetch_worldbank_data(self, years: str = "2015:2022") -> pd.DataFrame:
        """Fetch data from World Bank API"""
        logger.info("Fetching World Bank data...")
        
        all_data = []
        base_url = "http://api.worldbank.org/v2/country/all/indicator"
        
        for indicator_code, indicator_name in self.wb_indicators.items():
            logger.info(f"Fetching {indicator_name} ({indicator_code})")
            
            url = f"{base_url}/{indicator_code}"
            params = {
                'format': 'json',
                'per_page': 20000,
                'date': years
            }
            
            try:
                response = requests.get(url, params=params, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                if len(data) > 1 and data[1]:  # API returns [metadata, data]
                    for record in data[1]:
                        if record['countryiso3code'] in self.african_countries:
                            all_data.append({
                                'iso3': record['countryiso3code'],
                                'country': record['country']['value'],
                                'year': int(record['date']),
                                'indicator_code': indicator_code,
                                'indicator_name': indicator_name,
                                'value': record['value'],
                                'source': 'World Bank'
                            })
                
                time.sleep(0.5)  # Be polite to API
                
            except Exception as e:
                logger.error(f"Error fetching {indicator_code}: {e}")
        
        df = pd.DataFrame(all_data)
        
        # Save raw data
        output_path = self.raw_dir / "worldbank_raw.csv"
        df.to_csv(output_path, index=False)
        logger.info(f"Saved World Bank data: {output_path}")
        
        return df

    def load_ilo_data(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """Load ILO data from CSV"""
        logger.info("Loading ILO data...")
        
        if file_path and os.path.exists(file_path):
            # Load actual ILO file if provided
            df = pd.read_csv(file_path)
            # Process according to ILO format (implementation depends on actual file structure)
        else:
            # Create sample ILO data
            logger.warning("No ILO file provided, creating sample data")
            sample_data = []
            for country in self.african_countries:
                for year in range(2015, 2023):
                    sample_data.extend([
                        {
                            'iso3': country,
                            'country': f'Country_{country}',
                            'year': year,
                            'indicator_code': 'UNE_DEAP_SEX_AGE_RT',
                            'indicator_name': 'youth_unemployment',
                            'value': 15.0 + (hash(f"{country}{year}") % 20),  # Sample values
                            'source': 'ILO'
                        },
                        {
                            'iso3': country,
                            'country': f'Country_{country}',
                            'year': year,
                            'indicator_code': 'EIP_NEET_SEX_AGE_RT',
                            'indicator_name': 'neet_rate',
                            'value': 20.0 + (hash(f"{country}{year}neet") % 15),
                            'source': 'ILO'
                        }
                    ])
            df = pd.DataFrame(sample_data)
        
        # Save processed ILO data
        output_path = self.raw_dir / "ilo_raw.csv"
        df.to_csv(output_path, index=False)
        logger.info(f"Saved ILO data: {output_path}")
        
        return df

    def load_findex_data(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """Load Global Findex data from CSV"""
        logger.info("Loading Global Findex data...")
        
        if file_path and os.path.exists(file_path):
            # Load actual Findex file if provided
            df = pd.read_csv(file_path)
            # Process according to Findex format
        else:
            # Create sample Findex data
            logger.warning("No Findex file provided, creating sample data")
            sample_data = []
            for country in self.african_countries:
                for year in [2017, 2021]:  # Findex survey years
                    sample_data.extend([
                        {
                            'iso3': country,
                            'country': f'Country_{country}',
                            'year': year,
                            'indicator_code': 'ACCOUNT_YOUTH',
                            'indicator_name': 'account_ownership',
                            'value': 30.0 + (hash(f"{country}{year}acc") % 40),
                            'source': 'Global Findex'
                        },
                        {
                            'iso3': country,
                            'country': f'Country_{country}',
                            'year': year,
                            'indicator_code': 'MOBILE_MONEY_YOUTH',
                            'indicator_name': 'mobile_money_usage',
                            'value': 10.0 + (hash(f"{country}{year}mob") % 30),
                            'source': 'Global Findex'
                        }
                    ])
            df = pd.DataFrame(sample_data)
        
        # Save processed Findex data
        output_path = self.raw_dir / "findex_raw.csv"
        df.to_csv(output_path, index=False)
        logger.info(f"Saved Findex data: {output_path}")
        
        return df

    def merge_all_sources(self) -> pd.DataFrame:
        """Merge data from all sources"""
        logger.info("Merging all data sources...")
        
        # Load all raw data
        wb_df = self.fetch_worldbank_data()
        ilo_df = self.load_ilo_data()
        findex_df = self.load_findex_data()
        
        # Combine all dataframes
        combined_df = pd.concat([wb_df, ilo_df, findex_df], ignore_index=True)
        
        # Clean and standardize
        combined_df = combined_df.dropna(subset=['value'])
        combined_df['value'] = pd.to_numeric(combined_df['value'], errors='coerce')
        combined_df = combined_df.dropna(subset=['value'])
        
        # Save merged data
        output_path = self.processed_dir / "readiness_input.csv"
        combined_df.to_csv(output_path, index=False)
        logger.info(f"Saved merged data: {output_path} ({len(combined_df)} records)")
        
        return combined_df

def main():
    """Main ingestion function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Ingest data for Youth Digital Readiness Index')
    parser.add_argument('--years', default='2015:2022', help='Year range (e.g., 2015:2022)')
    parser.add_argument('--ilo-file', help='Path to ILO CSV file')
    parser.add_argument('--findex-file', help='Path to Global Findex CSV file')
    
    args = parser.parse_args()
    
    ingester = DataIngester()
    merged_df = ingester.merge_all_sources()
    
    logger.info(f"Ingestion complete. {len(merged_df)} records processed.")
    print(f"Data saved to: {ingester.processed_dir / 'readiness_input.csv'}")

if __name__ == "__main__":
    main()