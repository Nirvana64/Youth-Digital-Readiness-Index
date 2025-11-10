# Deployment Guide - Youth Digital Readiness Index

## Local Development Setup

### Prerequisites
- Python 3.10 or higher
- Git
- Docker (optional, for PostgreSQL)

### Quick Start

1. **Clone and Setup**
```bash
git clone <repository-url>
cd "Youth Digital Readiness Index"
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Environment Configuration**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Run Sample Pipeline**
```bash
# Linux/Mac
bash scripts/sample_run.sh

# Windows
scripts\setup_env.bat
```

## Database Setup

### Option 1: Docker PostgreSQL (Recommended)

```bash
# Start PostgreSQL container
docker-compose up -d postgres

# Verify connection
docker-compose logs postgres

# Create tables
python etl/load.py
```

### Option 2: Local PostgreSQL Installation

1. **Install PostgreSQL**
   - Windows: Download from postgresql.org
   - Mac: `brew install postgresql`
   - Ubuntu: `sudo apt-get install postgresql`

2. **Create Database**
```sql
CREATE DATABASE youth_readiness;
CREATE USER readiness_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE youth_readiness TO readiness_user;
```

3. **Update Environment**
```bash
DATABASE_URL=postgresql://readiness_user:your_password@localhost:5432/youth_readiness
```

## Production Deployment

### Streamlit Cloud Deployment

1. **Prepare Repository**
```bash
# Ensure all files are committed
git add .
git commit -m "Prepare for deployment"
git push origin main
```

2. **Deploy to Streamlit Cloud**
   - Visit https://share.streamlit.io/
   - Connect your GitHub repository
   - Select `app/app.py` as the main file
   - Add environment variables in Streamlit Cloud settings

3. **Environment Variables for Streamlit Cloud**
```
DATABASE_URL=postgresql://user:pass@host:5432/dbname
WORLD_BANK_API_BASE=http://api.worldbank.org/v2
```

### Heroku Deployment

1. **Prepare Heroku Files**
```bash
# Create Procfile
echo "web: streamlit run app/app.py --server.port=$PORT --server.address=0.0.0.0" > Procfile

# Create runtime.txt
echo "python-3.10.8" > runtime.txt
```

2. **Deploy to Heroku**
```bash
heroku create youth-digital-readiness
heroku addons:create heroku-postgresql:hobby-dev
heroku config:set STREAMLIT_SERVER_PORT=$PORT
git push heroku main
```

### AWS Deployment

#### Option 1: EC2 + RDS

1. **Launch EC2 Instance**
   - Ubuntu 20.04 LTS
   - t3.medium or larger
   - Security groups: HTTP (80), HTTPS (443), SSH (22)

2. **Setup Application**
```bash
# Connect to EC2
ssh -i your-key.pem ubuntu@your-ec2-ip

# Install dependencies
sudo apt update
sudo apt install python3-pip nginx
pip3 install -r requirements.txt

# Setup systemd service
sudo nano /etc/systemd/system/youth-readiness.service
```

3. **Systemd Service File**
```ini
[Unit]
Description=Youth Digital Readiness Index
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/youth-readiness
Environment=PATH=/home/ubuntu/.local/bin
ExecStart=/home/ubuntu/.local/bin/streamlit run app/app.py --server.port=8501
Restart=always

[Install]
WantedBy=multi-user.target
```

4. **Setup RDS PostgreSQL**
   - Create RDS PostgreSQL instance
   - Update DATABASE_URL in environment
   - Run schema creation: `python etl/load.py`

#### Option 2: ECS Fargate

1. **Create Dockerfile**
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8501

CMD ["streamlit", "run", "app/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

2. **Deploy with ECS**
```bash
# Build and push to ECR
aws ecr create-repository --repository-name youth-readiness
docker build -t youth-readiness .
docker tag youth-readiness:latest <account>.dkr.ecr.<region>.amazonaws.com/youth-readiness:latest
docker push <account>.dkr.ecr.<region>.amazonaws.com/youth-readiness:latest

# Create ECS service (use AWS Console or CLI)
```

## Data Pipeline Automation

### GitHub Actions CI/CD

Create `.github/workflows/etl-pipeline.yml`:

```yaml
name: ETL Pipeline

on:
  schedule:
    - cron: '0 2 * * 1'  # Weekly on Monday 2 AM
  workflow_dispatch:

jobs:
  etl:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    
    - name: Run ETL Pipeline
      env:
        DATABASE_URL: ${{ secrets.DATABASE_URL }}
      run: |
        python etl/ingest.py
        python etl/transform.py
        python etl/load.py
        python models/index_builder.py
    
    - name: Deploy to Streamlit
      run: |
        # Trigger Streamlit Cloud redeploy
        curl -X POST ${{ secrets.STREAMLIT_WEBHOOK_URL }}
```

### Cron Job Setup (Linux)

```bash
# Edit crontab
crontab -e

# Add weekly ETL run (Sundays at 2 AM)
0 2 * * 0 cd /path/to/project && /path/to/venv/bin/python etl/ingest.py && /path/to/venv/bin/python etl/transform.py && /path/to/venv/bin/python models/index_builder.py
```

## Monitoring and Maintenance

### Health Checks

1. **Application Health**
```python
# Add to app.py
@st.cache_data
def health_check():
    try:
        # Check database connection
        # Check data freshness
        # Return status
        return {"status": "healthy", "last_update": "2023-XX-XX"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
```

2. **Data Quality Monitoring**
```python
# Add validation checks
def validate_data_quality(df):
    checks = {
        "completeness": df.isnull().sum().sum() / df.size < 0.1,
        "freshness": (datetime.now() - df['updated_at'].max()).days < 30,
        "consistency": df['composite_score'].between(0, 1).all()
    }
    return checks
```

### Logging and Alerts

1. **Application Logging**
```python
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
```

2. **Error Alerts** (using AWS SNS or email)
```python
def send_alert(message, severity="ERROR"):
    # Send email or SNS notification
    pass
```

## Security Considerations

### Environment Variables
- Never commit secrets to version control
- Use environment-specific .env files
- Rotate database passwords regularly

### Database Security
- Use connection pooling
- Implement read-only database users for dashboard
- Enable SSL connections
- Regular backups

### Application Security
- Input validation for user inputs
- Rate limiting for API calls
- HTTPS in production
- Regular dependency updates

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
```bash
# Check connection
python -c "from sqlalchemy import create_engine; engine = create_engine('$DATABASE_URL'); print(engine.execute('SELECT 1').scalar())"
```

2. **Memory Issues with Large Datasets**
```python
# Use chunking for large datasets
chunk_size = 10000
for chunk in pd.read_csv('large_file.csv', chunksize=chunk_size):
    process_chunk(chunk)
```

3. **API Rate Limiting**
```python
# Add delays between API calls
import time
time.sleep(1)  # 1 second delay
```

### Performance Optimization

1. **Database Indexing**
```sql
CREATE INDEX idx_country_year ON readiness_features(iso3, year);
CREATE INDEX idx_scores_year ON index_scores(year);
```

2. **Streamlit Caching**
```python
@st.cache_data(ttl=3600)  # Cache for 1 hour
def load_data():
    return pd.read_sql(query, engine)
```

3. **Data Preprocessing**
```python
# Pre-aggregate data for dashboard
summary_stats = df.groupby(['year', 'region']).agg({
    'composite_score': ['mean', 'std', 'count']
}).round(3)
```