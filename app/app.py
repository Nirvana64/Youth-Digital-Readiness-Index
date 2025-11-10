"""
Streamlit Dashboard - Youth Digital Readiness Index
Interactive visualization of digital readiness scores across African countries
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pycountry
from pathlib import Path
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Youth Digital Readiness Index",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data
def load_data_from_db():
    """Load data from PostgreSQL database"""
    try:
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            return None
        
        engine = create_engine(database_url)
        
        # Load index scores with country info
        query = """
        SELECT 
            s.iso3, c.country_name as country, s.year, s.composite_score,
            s.education_subindex, s.digital_subindex, 
            s.finance_subindex, s.employment_subindex,
            c.region, c.income_group
        FROM index_scores s
        JOIN countries c ON s.iso3 = c.iso3
        ORDER BY s.year DESC, s.composite_score DESC
        """
        
        df = pd.read_sql(query, engine)
        return df
        
    except Exception as e:
        st.error(f"Database connection failed: {e}")
        return None

@st.cache_data
def load_data_from_csv():
    """Load data from local CSV files"""
    try:
        # Try to load index scores
        data_dir = Path("../data/processed")  # Relative to app directory
        
        # Check for index scores file
        index_files = ["index_scores.csv", "index_scores_weighted.csv"]
        df = None
        
        for filename in index_files:
            file_path = data_dir / filename
            if file_path.exists():
                df = pd.read_csv(file_path)
                break
        
        if df is None:
            # Create sample data for demo
            sample_data = create_sample_data()
            return sample_data
        
        # Add region info if missing
        if 'region' not in df.columns:
            df['region'] = 'Sub-Saharan Africa'
        
        return df
        
    except Exception as e:
        st.error(f"Error loading CSV data: {e}")
        return create_sample_data()

def create_sample_data():
    """Create sample data for demonstration"""
    import numpy as np
    countries = {
        'NGA': 'Nigeria', 'KEN': 'Kenya', 'GHA': 'Ghana', 'ZAF': 'South Africa',
        'ETH': 'Ethiopia', 'UGA': 'Uganda', 'TZA': 'Tanzania', 'RWA': 'Rwanda'
    }
    
    sample_data = []
    for iso3, country in countries.items():
        base_score = 0.3 + (hash(iso3) % 40) / 100
        
        for i, year in enumerate([2018, 2019, 2020, 2021, 2022]):
            # Add realistic variations and trends
            trend = 0.01 * i  # Gradual improvement
            noise = np.random.normal(0, 0.02)  # Random variation
            
            composite = max(0.1, min(0.9, base_score + trend + noise))
            
            sample_data.append({
                'iso3': iso3,
                'country': country,
                'year': year,
                'composite_score': composite,
                'education_subindex': max(0.1, min(0.9, base_score + 0.1 + trend + np.random.normal(0, 0.03))),
                'digital_subindex': max(0.1, min(0.9, base_score - 0.05 + trend*1.5 + np.random.normal(0, 0.04))),
                'finance_subindex': max(0.1, min(0.9, base_score + 0.05 + trend*0.8 + np.random.normal(0, 0.03))),
                'employment_subindex': max(0.1, min(0.9, base_score - 0.1 + trend*0.5 + np.random.normal(0, 0.02))),
                'region': 'Sub-Saharan Africa'
            })
    
    return pd.DataFrame(sample_data)

def create_choropleth_map(df, year, score_col='composite_score'):
    """Create choropleth map of readiness scores"""
    year_data = df[df['year'] == year].copy()
    
    # Add ISO3 country codes for mapping
    fig = px.choropleth(
        year_data,
        locations='iso3',
        color=score_col,
        hover_name='country',
        hover_data={'composite_score': ':.3f'},
        color_continuous_scale='RdYlGn',
        range_color=[0, 1],
        title=f'Youth Digital Readiness Index - {year}',
        labels={score_col: 'Readiness Score'}
    )
    
    fig.update_layout(
        geo=dict(
            showframe=False,
            showcoastlines=True,
            projection_type='natural earth'
        ),
        height=500
    )
    
    return fig

def create_ranking_chart(df, year, top_n=10):
    """Create horizontal bar chart of country rankings"""
    year_data = df[df['year'] == year].sort_values('composite_score', ascending=True).tail(top_n)
    
    fig = px.bar(
        year_data,
        x='composite_score',
        y='country',
        orientation='h',
        color='composite_score',
        color_continuous_scale='RdYlGn',
        title=f'Top {top_n} Countries - Digital Readiness ({year})',
        labels={'composite_score': 'Readiness Score', 'country': 'Country'}
    )
    
    fig.update_layout(height=400, showlegend=False)
    return fig

def create_radar_chart(df, country_iso, year):
    """Create radar chart for country sub-indices"""
    country_data = df[(df['iso3'] == country_iso) & (df['year'] == year)]
    
    if country_data.empty:
        return None
    
    row = country_data.iloc[0]
    
    # Sub-index columns
    subindices = ['education_subindex', 'digital_subindex', 'finance_subindex', 'employment_subindex']
    available_subindices = [col for col in subindices if col in df.columns and pd.notna(row[col])]
    
    if not available_subindices:
        return None
    
    # Prepare data for radar chart
    categories = [col.replace('_subindex', '').title() for col in available_subindices]
    values = [row[col] for col in available_subindices]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill='toself',
        name=row['country'],
        line_color='rgb(32, 201, 151)'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1]
            )),
        showlegend=True,
        title=f"{row['country']} - Sub-Index Breakdown ({year})",
        height=400
    )
    
    return fig

def create_trend_chart(df, countries=None):
    """Create time series chart of readiness trends"""
    if countries:
        trend_data = df[df['iso3'].isin(countries)]
    else:
        # Show top 5 countries from latest year
        latest_year = df['year'].max()
        top_countries = df[df['year'] == latest_year].nlargest(5, 'composite_score')['iso3'].tolist()
        trend_data = df[df['iso3'].isin(top_countries)]
    
    fig = px.line(
        trend_data,
        x='year',
        y='composite_score',
        color='country',
        title='Digital Readiness Trends Over Time',
        labels={'composite_score': 'Readiness Score', 'year': 'Year'},
        markers=True
    )
    
    # Add trend lines and improve styling
    fig.update_traces(line=dict(width=3), marker=dict(size=6))
    fig.update_layout(
        height=400,
        hovermode='x unified',
        xaxis=dict(showgrid=True),
        yaxis=dict(showgrid=True, range=[0, 1])
    )
    
    return fig

def main():
    """Main Streamlit app"""
    
    # Header
    st.title("🌍 Youth Digital Readiness Index")
    st.markdown("**Mapping Africa's Path to the Future of Work**")
    st.markdown("---")
    
    # Load data
    with st.spinner("Loading data..."):
        df = load_data_from_db()
        if df is None:
            df = load_data_from_csv()
        else:
            st.success("📊 Connected to database")
    
    if df is None or df.empty:
        st.error("❌ No data available")
        return
    
    # Sidebar filters
    st.sidebar.header("🔧 Global Filters")
    
    # Year selection
    available_years = sorted(df['year'].unique(), reverse=True)
    selected_year = st.sidebar.selectbox("Select Year", available_years)
    
    # Region filter (if available)
    if 'region' in df.columns:
        regions = ['All'] + list(df['region'].unique())
        selected_region = st.sidebar.selectbox("Select Region", regions)
        
        if selected_region != 'All':
            df = df[df['region'] == selected_region]
    
    # Country selection for detailed view
    countries = sorted(df['country'].unique())
    selected_country = st.sidebar.selectbox("Select Country for Details", countries)
    selected_country_iso = df[df['country'] == selected_country]['iso3'].iloc[0]
    
    # Main dashboard
    col1, col2, col3, col4 = st.columns(4)
    
    # KPI metrics
    year_data = df[df['year'] == selected_year]
    
    with col1:
        avg_score = year_data['composite_score'].mean()
        st.metric("Average Readiness", f"{avg_score:.3f}")
    
    with col2:
        top_country = year_data.loc[year_data['composite_score'].idxmax(), 'country']
        top_score = year_data['composite_score'].max()
        st.metric("Top Performer", f"{top_country}", f"{top_score:.3f}")
    
    with col3:
        countries_count = year_data['country'].nunique()
        st.metric("Countries Analyzed", countries_count)
    
    with col4:
        if len(available_years) > 1:
            prev_year = available_years[1] if len(available_years) > 1 else selected_year
            prev_avg = df[df['year'] == prev_year]['composite_score'].mean()
            change = avg_score - prev_avg
            st.metric("Year-over-Year Change", f"{change:+.3f}")
        else:
            st.metric("Data Years", f"{len(available_years)}")
    
    st.markdown("---")
    
    # Main visualizations
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🗺️ Geographic Distribution")
        # Interactive year filter for map
        map_year = st.selectbox("Year for Map:", available_years, key="map_year", index=0)
        map_fig = create_choropleth_map(df, map_year)
        st.plotly_chart(map_fig, use_container_width=True)
    
    with col2:
        st.subheader("🏆 Country Rankings")
        # Interactive filters for rankings
        rank_year = st.selectbox("Year for Rankings:", available_years, key="rank_year", index=0)
        top_n = st.slider("Number of countries:", 5, 15, 10, key="top_n")
        ranking_fig = create_ranking_chart(df, rank_year, top_n)
        st.plotly_chart(ranking_fig, use_container_width=True)
    
    # Detailed analysis
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader(f"📊 Sub-Index Breakdown")
        # Interactive filters for radar chart
        radar_country = st.selectbox("Country:", countries, key="radar_country", index=countries.index(selected_country))
        radar_year = st.selectbox("Year:", available_years, key="radar_year", index=0)
        radar_country_iso = df[df['country'] == radar_country]['iso3'].iloc[0]
        radar_fig = create_radar_chart(df, radar_country_iso, radar_year)
        if radar_fig:
            st.plotly_chart(radar_fig, use_container_width=True)
        else:
            st.warning("No sub-index data available for selected country/year")
    
    with col2:
        st.subheader("📈 Readiness Trends")
        # Interactive filters for trends
        trend_countries = st.multiselect(
            "Select countries for trends:", 
            countries, 
            default=countries[:5],
            key="trend_countries"
        )
        if trend_countries:
            trend_country_isos = df[df['country'].isin(trend_countries)]['iso3'].unique().tolist()
            trend_fig = create_trend_chart(df, trend_country_isos)
            st.plotly_chart(trend_fig, use_container_width=True)
        else:
            st.info("Select countries to view trends")
    
    # Data table
    st.markdown("---")
    st.subheader("📋 Detailed Data")
    
    # Display data for selected year
    display_cols = ['country', 'composite_score']
    subindex_cols = [col for col in df.columns if 'subindex' in col]
    display_cols.extend(subindex_cols)
    
    display_data = year_data[display_cols].sort_values('composite_score', ascending=False)
    st.dataframe(display_data, use_container_width=True)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    **About this Index**: The Youth Digital Readiness Index measures how prepared African youth (15-24) 
    are for the digital economy across four dimensions: Education, Digital Access, Financial Inclusion, and Employment.
    
    **Data Sources**: World Bank, ILO, Global Findex | **Methodology**: Weighted composite index
    """)

if __name__ == "__main__":
    main()