"""
Index Construction Module - Youth Digital Readiness Index
Builds composite readiness index using PCA and weighted average methods
"""

import logging
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from typing import Dict, Tuple, Optional

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ReadinessIndexBuilder:
    """Builds composite digital readiness index"""
    
    def __init__(self, base_dir: str = "data"):
        self.base_dir = Path(base_dir)
        self.processed_dir = self.base_dir / "processed"
        
        # Default weights for weighted average method
        self.default_weights = {
            'education_subindex': 0.25,
            'digital_subindex': 0.30,
            'finance_subindex': 0.25,
            'employment_subindex': 0.20
        }

    def load_features(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """Load processed features data"""
        if file_path:
            input_path = Path(file_path)
        else:
            input_path = self.processed_dir / "readiness_features.csv"
        
        logger.info(f"Loading features from: {input_path}")
        df = pd.read_csv(input_path)
        return df

    def build_weighted_index(self, df: pd.DataFrame, weights: Optional[Dict] = None) -> pd.DataFrame:
        """Build composite index using weighted average of sub-indices"""
        logger.info("Building weighted composite index...")
        
        weights = weights or self.default_weights
        subindex_cols = list(weights.keys())
        
        # Check available sub-indices
        available_subindices = [col for col in subindex_cols if col in df.columns]
        if not available_subindices:
            logger.error("No sub-indices found in data")
            return df
        
        logger.info(f"Using sub-indices: {available_subindices}")
        
        # Normalize weights for available sub-indices
        total_weight = sum(weights[col] for col in available_subindices)
        normalized_weights = {col: weights[col]/total_weight for col in available_subindices}
        
        # Calculate weighted composite score
        df['composite_score'] = 0
        for col, weight in normalized_weights.items():
            df['composite_score'] += df[col] * weight
            logger.info(f"  {col}: weight = {weight:.3f}")
        
        # Add methodology indicator
        df['methodology'] = 'weighted'
        
        logger.info(f"Weighted index range: {df['composite_score'].min():.3f} - {df['composite_score'].max():.3f}")
        return df

    def build_pca_index(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Build composite index using PCA"""
        logger.info("Building PCA composite index...")
        
        # Get sub-index columns
        subindex_cols = [col for col in df.columns if 'subindex' in col]
        if len(subindex_cols) < 2:
            logger.error("Need at least 2 sub-indices for PCA")
            return df, {}
        
        logger.info(f"Using sub-indices for PCA: {subindex_cols}")
        
        # Prepare data for PCA
        feature_data = df[subindex_cols].dropna()
        if len(feature_data) == 0:
            logger.error("No complete cases for PCA")
            return df, {}
        
        # Standardize features
        scaler = StandardScaler()
        scaled_features = scaler.fit_transform(feature_data)
        
        # Apply PCA
        pca = PCA(n_components=1)
        pca_scores = pca.fit_transform(scaled_features)
        
        # Normalize PCA scores to 0-1 range
        pca_min, pca_max = pca_scores.min(), pca_scores.max()
        normalized_scores = (pca_scores - pca_min) / (pca_max - pca_min)
        
        # Add PCA scores back to dataframe
        df_pca = df.copy()
        df_pca.loc[feature_data.index, 'composite_score'] = normalized_scores.flatten()
        df_pca['methodology'] = 'pca'
        
        # Calculate explained variance and component loadings
        explained_variance = pca.explained_variance_ratio_[0]
        component_loadings = dict(zip(subindex_cols, pca.components_[0]))
        
        pca_info = {
            'explained_variance': explained_variance,
            'component_loadings': component_loadings,
            'feature_importance': {col: abs(loading) for col, loading in component_loadings.items()}
        }
        
        logger.info(f"PCA explained variance: {explained_variance:.3f}")
        logger.info("Component loadings:")
        for col, loading in component_loadings.items():
            logger.info(f"  {col}: {loading:.3f}")
        
        return df_pca, pca_info

    def validate_index(self, df: pd.DataFrame) -> Dict:
        """Validate index construction and provide diagnostics"""
        logger.info("Validating index construction...")
        
        validation_results = {}
        
        # Basic statistics
        validation_results['n_countries'] = df['iso3'].nunique()
        validation_results['n_years'] = df['year'].nunique()
        validation_results['n_records'] = len(df)
        
        # Index score statistics
        if 'composite_score' in df.columns:
            scores = df['composite_score'].dropna()
            validation_results['score_stats'] = {
                'mean': scores.mean(),
                'std': scores.std(),
                'min': scores.min(),
                'max': scores.max(),
                'missing_pct': (df['composite_score'].isnull().sum() / len(df)) * 100
            }
        
        # Sub-index correlations
        subindex_cols = [col for col in df.columns if 'subindex' in col]
        if len(subindex_cols) > 1:
            corr_matrix = df[subindex_cols].corr()
            validation_results['subindex_correlations'] = corr_matrix.to_dict()
        
        # Top and bottom performers
        if 'composite_score' in df.columns:
            latest_year = df['year'].max()
            latest_data = df[df['year'] == latest_year].sort_values('composite_score', ascending=False)
            
            validation_results['top_performers'] = latest_data.head(5)[['iso3', 'country', 'composite_score']].to_dict('records')
            validation_results['bottom_performers'] = latest_data.tail(5)[['iso3', 'country', 'composite_score']].to_dict('records')
        
        return validation_results

    def save_index_scores(self, df: pd.DataFrame, filename: str = "index_scores.csv") -> str:
        """Save final index scores"""
        # Select relevant columns for output
        output_cols = ['iso3', 'country', 'year', 'composite_score', 'methodology']
        
        # Add sub-indices if available
        subindex_cols = [col for col in df.columns if 'subindex' in col]
        output_cols.extend(subindex_cols)
        
        # Filter to available columns
        available_cols = [col for col in output_cols if col in df.columns]
        output_df = df[available_cols].copy()
        
        # Save to file
        output_path = self.processed_dir / filename
        output_df.to_csv(output_path, index=False)
        logger.info(f"Saved index scores: {output_path}")
        
        return str(output_path)

    def build_complete_index(self, input_file: Optional[str] = None, 
                           method: str = 'both', weights: Optional[Dict] = None) -> Dict:
        """Build complete readiness index using specified method(s)"""
        logger.info(f"Building readiness index using method: {method}")
        
        # Load features
        df = self.load_features(input_file)
        
        results = {}
        
        # Build weighted index
        if method in ['weighted', 'both']:
            weighted_df = self.build_weighted_index(df.copy(), weights)
            weighted_path = self.save_index_scores(weighted_df, "index_scores_weighted.csv")
            results['weighted'] = {
                'data': weighted_df,
                'file_path': weighted_path,
                'validation': self.validate_index(weighted_df)
            }
        
        # Build PCA index
        if method in ['pca', 'both']:
            pca_df, pca_info = self.build_pca_index(df.copy())
            pca_path = self.save_index_scores(pca_df, "index_scores_pca.csv")
            results['pca'] = {
                'data': pca_df,
                'file_path': pca_path,
                'pca_info': pca_info,
                'validation': self.validate_index(pca_df)
            }
        
        # Save combined results (default to weighted)
        if 'weighted' in results:
            main_path = self.save_index_scores(results['weighted']['data'], "index_scores.csv")
            results['main_file'] = main_path
        
        logger.info("Index construction complete")
        return results

def main():
    """Main index building function"""
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description='Build Youth Digital Readiness Index')
    parser.add_argument('--input', help='Input features CSV file')
    parser.add_argument('--method', choices=['weighted', 'pca', 'both'], default='both',
                       help='Index construction method')
    parser.add_argument('--weights', help='JSON string of custom weights for weighted method')
    
    args = parser.parse_args()
    
    # Parse custom weights if provided
    weights = None
    if args.weights:
        try:
            weights = json.loads(args.weights)
        except json.JSONDecodeError:
            logger.error("Invalid JSON format for weights")
            return
    
    # Build index
    builder = ReadinessIndexBuilder()
    results = builder.build_complete_index(args.input, args.method, weights)
    
    # Display results summary
    print("\n" + "="*50)
    print("YOUTH DIGITAL READINESS INDEX - RESULTS SUMMARY")
    print("="*50)
    
    for method_name, method_results in results.items():
        if method_name == 'main_file':
            continue
            
        print(f"\n{method_name.upper()} METHOD:")
        validation = method_results['validation']
        
        print(f"  Countries: {validation['n_countries']}")
        print(f"  Years: {validation['n_years']}")
        print(f"  Records: {validation['n_records']}")
        
        if 'score_stats' in validation:
            stats = validation['score_stats']
            print(f"  Score range: {stats['min']:.3f} - {stats['max']:.3f}")
            print(f"  Mean score: {stats['mean']:.3f} (±{stats['std']:.3f})")
        
        if 'top_performers' in validation:
            print("  Top performers:")
            for country in validation['top_performers'][:3]:
                print(f"    {country['iso3']}: {country['composite_score']:.3f}")
    
    print(f"\nMain output file: {results.get('main_file', 'N/A')}")

if __name__ == "__main__":
    main()