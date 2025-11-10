"""
Unit tests for data ingestion module
"""

import pytest
import pandas as pd
from pathlib import Path
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from etl.ingest import DataIngester

class TestDataIngester:
    """Test cases for DataIngester class"""
    
    @pytest.fixture
    def ingester(self, tmp_path):
        """Create DataIngester instance with temporary directory"""
        return DataIngester(base_dir=str(tmp_path))
    
    def test_init(self, ingester, tmp_path):
        """Test DataIngester initialization"""
        assert ingester.base_dir == tmp_path
        assert (tmp_path / "raw").exists()
        assert (tmp_path / "processed").exists()
        assert len(ingester.wb_indicators) == 4
        assert len(ingester.african_countries) >= 10
    
    def test_load_ilo_data_sample(self, ingester):
        """Test ILO data loading with sample data"""
        df = ingester.load_ilo_data()
        
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        assert 'iso3' in df.columns
        assert 'year' in df.columns
        assert 'value' in df.columns
        assert 'source' in df.columns
        assert df['source'].iloc[0] == 'ILO'
    
    def test_load_findex_data_sample(self, ingester):
        """Test Findex data loading with sample data"""
        df = ingester.load_findex_data()
        
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        assert 'iso3' in df.columns
        assert 'year' in df.columns
        assert 'value' in df.columns
        assert 'source' in df.columns
        assert df['source'].iloc[0] == 'Global Findex'
    
    def test_merge_all_sources(self, ingester):
        """Test merging data from all sources"""
        df = ingester.merge_all_sources()
        
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        assert 'iso3' in df.columns
        assert 'country' in df.columns
        assert 'year' in df.columns
        assert 'indicator_code' in df.columns
        assert 'value' in df.columns
        assert 'source' in df.columns
        
        # Check that all sources are represented
        sources = df['source'].unique()
        expected_sources = ['World Bank', 'ILO', 'Global Findex']
        for source in expected_sources:
            assert source in sources
    
    def test_data_quality(self, ingester):
        """Test data quality after ingestion"""
        df = ingester.merge_all_sources()
        
        # No null values in key columns
        assert df['iso3'].notna().all()
        assert df['year'].notna().all()
        assert df['value'].notna().all()
        
        # Valid year range
        assert df['year'].min() >= 2000
        assert df['year'].max() <= 2030
        
        # Valid ISO3 codes (3 characters)
        assert df['iso3'].str.len().eq(3).all()
        
        # Numeric values
        assert pd.api.types.is_numeric_dtype(df['value'])

if __name__ == "__main__":
    pytest.main([__file__])