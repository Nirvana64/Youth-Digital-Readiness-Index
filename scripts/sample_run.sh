#!/bin/bash

# Youth Digital Readiness Index - Sample Pipeline Run
# This script demonstrates the complete ETL and analysis pipeline

echo "🌍 Youth Digital Readiness Index - Pipeline Demo"
echo "================================================"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# Install dependencies
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Create data directories
echo "📁 Setting up directories..."
mkdir -p data/raw data/processed data/sample

# Copy environment file
if [ ! -f ".env" ]; then
    echo "⚙️ Setting up environment..."
    cp .env.example .env
    echo "✏️ Please edit .env file with your database credentials if needed"
fi

# Run ETL Pipeline
echo ""
echo "🔄 Starting ETL Pipeline..."
echo "=========================="

# Step 1: Data Ingestion
echo "1️⃣ Data Ingestion..."
python etl/ingest.py --years 2015:2022
if [ $? -ne 0 ]; then
    echo "❌ Data ingestion failed"
    exit 1
fi

# Step 2: Data Transformation
echo "2️⃣ Data Transformation..."
python etl/transform.py --target-year 2020
if [ $? -ne 0 ]; then
    echo "❌ Data transformation failed"
    exit 1
fi

# Step 3: Database Loading (optional)
echo "3️⃣ Database Loading..."
python etl/load.py
if [ $? -ne 0 ]; then
    echo "⚠️ Database loading failed (continuing with CSV files)"
fi

# Step 4: Index Construction
echo "4️⃣ Index Construction..."
python models/index_builder.py --method both
if [ $? -ne 0 ]; then
    echo "❌ Index construction failed"
    exit 1
fi

# Pipeline Complete
echo ""
echo "✅ ETL Pipeline Complete!"
echo "========================"
echo "📊 Generated files:"
echo "   - data/processed/readiness_input.csv"
echo "   - data/processed/readiness_features.csv"
echo "   - data/processed/index_scores.csv"

# Launch Streamlit App
echo ""
echo "🚀 Launching Streamlit Dashboard..."
echo "=================================="
echo "📱 Dashboard will open at: http://localhost:8501"
echo "🛑 Press Ctrl+C to stop the dashboard"
echo ""

cd app
streamlit run app.py

echo ""
echo "👋 Pipeline demo complete!"