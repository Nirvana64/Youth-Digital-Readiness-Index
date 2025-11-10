"""
Unit tests for data transformation module
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from etl.transform import DataTransformer

class TestDataTransformer:
    """Test cases for DataTransformer class"""
    
    @pytest.fixture
    def transformer(self, tmp_path):
        """Create DataTransformer instance with temporary directory"""
        return DataTransformer(base_dir=str(tmp_path))
    
    @pytest.fixture
    def sample_raw_data(self):
        """Create sample raw data for testing"""
        data = []
        countries = ['NGA', 'KEN', 'GHA']
        indicators = ['SE.SEC.ENRR', 'IT.NET.USER.ZS', 'UNE_DEAP_SEX_AGE_RT']
        
        for country in countries:
            for year in [2020, 2021]:
                for indicator in indicators:
                    data.append({
                        'iso3': country,
                        'country': f'Country_{country}',
                        'year': year,
                        'indicator_code': indicator,
                        'indicator_name': f'indicator_{indicator}',
                        'value': np.random.uniform(10, 90),
                        'source': 'Test'
                    })
        
        return pd.DataFrame(data)
    
    def test_init(self, transformer, tmp_path):
        """Test DataTransformer initialization"""
        assert transformer.base_dir == tmp_path
        assert len(transformer.indicator_mapping) >= 8
        assert 'youth_unemployment' in transformer.invert_indicators
        assert 'neet_rate' in transformer.invert_indicators
    
    def test_pivot_indicators(self, transformer, sample_raw_data):
        """Test indicator pivoting"""
        pivoted_df = transformer.pivot_indicators(sample_raw_data)
        
        assert isinstance(pivoted_df, pd.DataFrame)
        assert 'iso3' in pivoted_df.columns
        assert 'country' in pivoted_df.columns
        assert 'year' in pivoted_df.columns
        
        # Check that indicators became columns
        expected_features = ['secondary_enrollment', 'internet_users', 'youth_unemployment']
        for feature in expected_features:
            assert feature in pivoted_df.columns
    
    def test_handle_missing_values(self, transformer):
        """Test missing value handling"""
        # Create data with missing values
        df = pd.DataFrame({
            'iso3': ['NGA', 'KEN', 'GHA'],
            'country': ['Nigeria', 'Kenya', 'Ghana'],
            'year': [2020, 2020, 2020],
            'feature1': [0.5, np.nan, 0.7],
            'feature2': [0.3, 0.4, np.nan]
        })
        
        cleaned_df = transformer.handle_missing_values(df)
        
        # No missing values should remain
        assert not cleaned_df.isnull().any().any()
        
        # Original non-null values should be preserved
        assert cleaned_df.loc[0, 'feature1'] == 0.5
        assert cleaned_df.loc[1, 'feature2'] == 0.4
    
    def test_normalize_indicators(self, transformer):
        """Test indicator normalization"""
        df = pd.DataFrame({
            'iso3': ['NGA', 'KEN', 'GHA'],
            'country': ['Nigeria', 'Kenya', 'Ghana'],
            'year': [2020, 2020, 2020],
            'secondary_enrollment': [60, 80, 70],
            'youth_unemployment': [30, 20, 25]  # Should be inverted
        })
        
        normalized_df = transformer.normalize_indicators(df)
        
        # Check normalization range (0-1)
        feature_cols = ['secondary_enrollment', 'youth_unemployment']
        for col in feature_cols:
            assert normalized_df[col].min() >= 0
            assert normalized_df[col].max() <= 1
        
        # Check that unemployment was inverted (lower unemployment = higher readiness)
        # Original: NGA=30, KEN=20, GHA=25 -> After inversion: NGA=70, KEN=80, GHA=75
        # After normalization, KEN should have highest score
        ken_idx = normalized_df[normalized_df['iso3'] == 'KEN'].index[0]
        nga_idx = normalized_df[normalized_df['iso3'] == 'NGA'].index[0]
        assert normalized_df.loc[ken_idx, 'youth_unemployment'] > normalized_df.loc[nga_idx, 'youth_unemployment']
    
    def test_create_subindices(self, transformer):
        """Test sub-index creation"""
        df = pd.DataFrame({
            'iso3': ['NGA', 'KEN'],
            'country': ['Nigeria', 'Kenya'],
            'year': [2020, 2020],
            'secondary_enrollment': [0.6, 0.8],
            'youth_literacy': [0.7, 0.9],
            'internet_users': [0.4, 0.6],
            'mobile_subscriptions': [0.5, 0.7]
        })
        
        result_df = transformer.create_subindices(df)
        
        # Check that sub-indices were created
        subindex_cols = ['education_subindex', 'digital_subindex', 'finance_subindex', 'employment_subindex']
        for col in subindex_cols:
            assert col in result_df.columns
        
        # Check education sub-index calculation
        expected_education = (df['secondary_enrollment'] + df['youth_literacy']) / 2
        pd.testing.assert_series_equal(result_df['education_subindex'], expected_education, check_names=False)
    
    def test_transform_pipeline_integration(self, transformer, tmp_path, sample_raw_data):
        """Test complete transformation pipeline"""
        # Save sample data to file
        input_file = tmp_path / "processed" / "test_input.csv"
        input_file.parent.mkdir(exist_ok=True)
        sample_raw_data.to_csv(input_file, index=False)
        
        # Run transformation pipeline
        result_df = transformer.transform_pipeline(str(input_file))
        
        assert isinstance(result_df, pd.DataFrame)
        assert not result_df.empty
        
        # Check required columns
        required_cols = ['iso3', 'country', 'year']
        for col in required_cols:
            assert col in result_df.columns
        
        # Check that sub-indices were created
        subindex_cols = [col for col in result_df.columns if 'subindex' in col]
        assert len(subindex_cols) > 0
        
        # Check data quality
        assert result_df['iso3'].notna().all()
        assert result_df['year'].notna().all()

if __name__ == "__main__":
    pytest.main([__file__])