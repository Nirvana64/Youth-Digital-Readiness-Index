"""
Data Transformation Module - Youth Digital Readiness Index
Cleans, normalizes, and creates features for index calculation
"""

import logging
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.preprocessing import MinMaxScaler
from typing import Dict, Optional

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DataTransformer:
    """Handles data cleaning and feature engineering"""
    
    def __init__(self, base_dir: str = "data"):
        self.base_dir = Path(base_dir)
        self.processed_dir = self.base_dir / "processed"
        
        # Indicator mapping to feature names
        self.indicator_mapping = {
            'SE.SEC.ENRR': 'secondary_enrollment',
            'SE.ADT.LITR.ZS': 'youth_literacy',
            'IT.NET.USER.ZS': 'internet_users', 
            'IT.CEL.SETS.P2': 'mobile_subscriptions',
            'UNE_DEAP_SEX_AGE_RT': 'youth_unemployment',
            'EIP_NEET_SEX_AGE_RT': 'neet_rate',
            'ACCOUNT_YOUTH': 'account_ownership',
            'MOBILE_MONEY_YOUTH': 'mobile_money_usage'
        }
        
        # Indicators that need to be inverted (higher = worse for readiness)
        self.invert_indicators = ['youth_unemployment', 'neet_rate']

    def load_raw_data(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """Load raw merged data"""
        if file_path:
            input_path = Path(file_path)
        else:
            input_path = self.processed_dir / "readiness_input.csv"
        
        logger.info(f"Loading data from: {input_path}")
        df = pd.read_csv(input_path)
        return df

    def pivot_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Pivot indicators to wide format"""
        logger.info("Pivoting indicators to wide format...")
        
        # Map indicator codes to feature names
        df['feature_name'] = df['indicator_code'].map(self.indicator_mapping)
        df = df.dropna(subset=['feature_name'])
        
        # Pivot to wide format
        pivot_df = df.pivot_table(
            index=['iso3', 'country', 'year'],
            columns='feature_name',
            values='value',
            aggfunc='mean'  # Handle duplicates by averaging
        ).reset_index()
        
        # Flatten column names
        pivot_df.columns.name = None
        
        logger.info(f"Pivoted data shape: {pivot_df.shape}")
        return pivot_df

    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values using median imputation per indicator"""
        logger.info("Handling missing values...")
        
        feature_cols = [col for col in df.columns if col not in ['iso3', 'country', 'year']]
        
        # Log missing value statistics
        missing_stats = df[feature_cols].isnull().sum()
        logger.info(f"Missing values per feature:\n{missing_stats}")
        
        # Median imputation per feature
        for col in feature_cols:
            if df[col].isnull().any():
                median_val = df[col].median()
                df[col].fillna(median_val, inplace=True)
                logger.info(f"Imputed {col} with median: {median_val:.2f}")
        
        return df

    def normalize_indicators(self, df: pd.DataFrame, target_year: int = 2020) -> pd.DataFrame:
        """Normalize indicators to 0-1 scale using min-max normalization"""
        logger.info(f"Normalizing indicators using {target_year} as reference...")
        
        feature_cols = [col for col in df.columns if col not in ['iso3', 'country', 'year']]
        normalized_df = df.copy()
        
        # Use target year data for normalization bounds (or all years if target not available)
        reference_data = df[df['year'] == target_year] if target_year in df['year'].values else df
        
        scaler = MinMaxScaler()
        
        for col in feature_cols:
            # Invert indicators where higher values mean worse readiness
            if col in self.invert_indicators:
                normalized_df[col] = 100 - normalized_df[col]  # Invert percentage
                logger.info(f"Inverted {col} (higher unemployment/NEET = lower readiness)")
            
            # Normalize to 0-1 scale
            col_data = normalized_df[col].values.reshape(-1, 1)
            normalized_df[col] = scaler.fit_transform(col_data).flatten()
        
        logger.info("Normalization complete")
        return normalized_df

    def create_subindices(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create sub-indices for different dimensions"""
        logger.info("Creating sub-indices...")
        
        # Define sub-index components
        subindex_components = {
            'education_subindex': ['secondary_enrollment', 'youth_literacy'],
            'digital_subindex': ['internet_users', 'mobile_subscriptions'],
            'finance_subindex': ['account_ownership', 'mobile_money_usage'],
            'employment_subindex': ['youth_unemployment', 'neet_rate']  # Already inverted
        }
        
        result_df = df.copy()
        
        # Calculate sub-indices as simple averages
        for subindex_name, components in subindex_components.items():
            available_components = [col for col in components if col in df.columns]
            if available_components:
                result_df[subindex_name] = df[available_components].mean(axis=1)
                logger.info(f"Created {subindex_name} from: {available_components}")
            else:
                logger.warning(f"No components available for {subindex_name}")
                result_df[subindex_name] = 0.5  # Neutral score
        
        return result_df

    def save_processed_data(self, df: pd.DataFrame, filename: str = "readiness_features.csv") -> str:
        """Save processed data"""
        output_path = self.processed_dir / filename
        df.to_csv(output_path, index=False)
        logger.info(f"Saved processed data: {output_path}")
        return str(output_path)

    def transform_pipeline(self, input_file: Optional[str] = None, target_year: int = 2020) -> pd.DataFrame:
        """Run complete transformation pipeline"""
        logger.info("Starting transformation pipeline...")
        
        # Load raw data
        df = self.load_raw_data(input_file)
        
        # Transform data
        df = self.pivot_indicators(df)
        df = self.handle_missing_values(df)
        df = self.normalize_indicators(df, target_year)
        df = self.create_subindices(df)
        
        # Save processed data
        output_path = self.save_processed_data(df)
        
        logger.info(f"Transformation complete. Output: {output_path}")
        logger.info(f"Final data shape: {df.shape}")
        logger.info(f"Countries: {df['iso3'].nunique()}, Years: {sorted(df['year'].unique())}")
        
        return df

def main():
    """Main transformation function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Transform data for Youth Digital Readiness Index')
    parser.add_argument('--input', help='Input CSV file path')
    parser.add_argument('--target-year', type=int, default=2020, help='Reference year for normalization')
    
    args = parser.parse_args()
    
    transformer = DataTransformer()
    result_df = transformer.transform_pipeline(args.input, args.target_year)
    
    # Display summary statistics
    print("\nTransformation Summary:")
    print(f"Records processed: {len(result_df)}")
    print(f"Countries: {result_df['iso3'].nunique()}")
    print(f"Years: {result_df['year'].min()}-{result_df['year'].max()}")
    
    # Show sample of sub-indices
    subindex_cols = [col for col in result_df.columns if 'subindex' in col]
    if subindex_cols:
        print(f"\nSub-index ranges:")
        for col in subindex_cols:
            print(f"{col}: {result_df[col].min():.3f} - {result_df[col].max():.3f}")

if __name__ == "__main__":
    main()