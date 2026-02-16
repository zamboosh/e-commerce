# E-Commerce Data Engineering Pipeline

A comprehensive financial data processing pipeline for e-commerce platforms with fraud detection, analytics, and real-time reporting capabilities built with Python 3.13, uv package manager, and Streamlit dashboard.

## 🚀 Features

- **Data Processing Pipeline**: Robust ETL pipeline with validation, transformation, and enrichment
- **Fraud Detection**: Real-time fraud detection with machine learning-based risk scoring
- **Financial Analytics**: Comprehensive business metrics and financial reporting
- **Interactive Dashboard**: Streamlit-based dashboard with real-time visualizations
- **AWS Architecture**: Scalable cloud architecture designed for production deployment
- **Data Validation**: Pydantic models with comprehensive validation rules
- **Testing**: Full test coverage with unit and integration tests

## 📁 Project Structure

```
e-commerce-data-pipeline/
├── pyproject.toml                 # uv configuration & dependencies
├── README.md                      # This file
├── .python-version               # Python 3.13 specification
├── 
├── src/ecommerce_pipeline/       # Main pipeline package
│   ├── config/                   # Configuration management
│   ├── models/                   # Pydantic data models
│   ├── processors/               # Data processing modules
│   ├── analytics/                # Business analytics engines
│   ├── storage/                  # Database and storage utilities
│   └── utils/                    # Common utilities
├── 
├── streamlit_app/                # Interactive dashboard
│   ├── main.py                   # Main Streamlit application
│   ├── pages/                    # Dashboard pages
│   ├── components/               # Reusable UI components
│   └── utils/                    # Dashboard utilities
├── 
├── tests/                        # Comprehensive test suite
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   └── fixtures/                 # Test data and fixtures
├── 
├── data/                         # Data storage
│   ├── raw/                      # Raw input data
│   ├── processed/                # Processed data
│   └── sample/                   # Sample/test data
├── 
├── scripts/                      # Utility scripts
├── docs/                         # Documentation
└── infrastructure/               # Infrastructure as Code
```

## 🏗️ Architecture

The system is designed around a modular architecture with clear separation of concerns:

### Data Flow
1. **Ingestion**: JSON/CSV files and real-time streams
2. **Validation**: Pydantic models with business rule validation
3. **Transformation**: Data normalization and enrichment
4. **Analytics**: Metrics calculation and fraud detection
5. **Visualization**: Interactive Streamlit dashboard

### Key Components
- **Data Models**: Strongly typed Pydantic models for transactions, orders, and chargebacks
- **Processing Pipeline**: Modular processors for validation, transformation, and enrichment
- **Analytics Engine**: Business metrics calculator and fraud detection system
- **Dashboard**: Real-time Streamlit dashboard with multiple analysis pages

## 🛠️ Installation

### Prerequisites
- Python 3.13+
- uv package manager
- Git

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd e-commerce-data-pipeline
   ```

2. **Install uv (if not already installed)**
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Create virtual environment and install dependencies**
   ```bash
   uv sync
   ```

4. **Activate virtual environment**
   ```bash
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

5. **Generate sample data**
   ```bash
   python scripts/generate_sample_data.py --transactions 1000 --output-dir data/sample
   ```

6. **Run the dashboard**
   ```bash
   streamlit run streamlit_app/main.py
   ```

## 🧪 Running Tests

The project includes comprehensive test coverage:

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src --cov-report=html --cov-report=term-missing

# Run specific test categories
uv run pytest tests/unit/           # Unit tests only
uv run pytest tests/integration/   # Integration tests only
uv run pytest -m "not slow"        # Skip slow tests

# Run tests in parallel
uv run pytest -n auto
```

## 📊 Data Models

### Transaction Model
```python
{
    "transaction_id": "tx_20240115_000001",
    "order_id": "ord_20240115_000001", 
    "timestamp": "2024-01-15T14:30:00Z",
    "amount": 150.00,
    "currency": "USD",
    "status": "completed",  # completed, failed, pending
    "payment_method": {
        "type": "credit_card",  # credit_card, debit_card, wallet
        "provider": "visa"
    },
    "error_code": null
}
```

### Order Model
```python
{
    "order_id": "ord_20240115_000001",
    "customer_id": "cust_12345",
    "timestamp": "2024-01-15T14:30:00Z", 
    "total_amount": 150.00,
    "currency": "USD",
    "items": [
        {
            "product_id": "prod_001",
            "quantity": 2,
            "unit_price": 75.00
        }
    ],
    "payment_status": "paid"  # paid, failed, refunded
}
```

### Chargeback Model
```python
{
    "transaction_id": "tx_20240115_000001",
    "dispute_date": "2024-01-20",
    "amount": 150.00,
    "reason_code": "fraud",  # fraud, authorization, processing_error, etc.
    "status": "pending",     # pending, accepted, disputed, resolved, expired
    "resolution_date": null
}
```

## 📈 Analytics & Metrics

### Key Business Metrics
- **Transaction Metrics**: Volume, count, success rates, failure analysis
- **Payment Method Performance**: Success rates by payment type and provider
- **Chargeback Analysis**: Rates, reasons, resolution times, financial impact
- **Customer Insights**: Segmentation, lifetime value, behavior patterns
- **Risk Assessment**: Fraud detection, anomaly detection, risk scoring

### Fraud Detection Features
- **Real-time Risk Scoring**: ML-based risk assessment for each transaction
- **Anomaly Detection**: Statistical and rule-based anomaly detection
- **Velocity Checks**: Detection of rapid-fire transactions
- **Pattern Recognition**: Identification of suspicious transaction patterns
- **Behavioral Analysis**: Customer behavior deviation detection

## 🖥️ Dashboard Features

The Streamlit dashboard provides four main analysis views:

### 1. Dashboard Overview
- Key performance indicators (KPIs)
- Transaction volume trends
- Success rate monitoring
- Risk distribution analysis

### 2. Transaction Analysis
- Detailed transaction breakdown
- Payment method performance
- Temporal analysis (hourly, daily patterns)
- Amount distribution analysis

### 3. Chargeback Analysis
- Chargeback trend analysis
- Reason code breakdown
- Resolution time metrics
- Prevention recommendations

### 4. Financial Reports
- Executive summary reports
- Revenue analysis
- Performance metrics
- Risk assessment reports
- Export functionality (CSV, JSON)

## ⚙️ Configuration

### Environment Variables
Create a `.env` file in the project root:

```bash
# Application Settings
DEBUG=false
LOG_LEVEL=INFO

# Database Configuration
DATABASE_URL=postgresql://user:pass@localhost:5432/ecommerce
DB_POOL_SIZE=5

# AWS Configuration (for cloud deployment)
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET=your-data-bucket

# Business Rules
MAX_TRANSACTION_AMOUNT=100000.0
CHARGEBACK_THRESHOLD_DAYS=180
SUPPORTED_CURRENCIES=USD,EUR,GBP,JPY,CAD,AUD

# Fraud Detection
FRAUD_DETECTION_ENABLED=true
HIGH_RISK_THRESHOLD=0.7
VELOCITY_CHECK_MINUTES=60
```

## 🌩️ AWS Deployment

The system is designed for production deployment on AWS with the following architecture:

### Core Services
- **API Gateway**: RESTful endpoints with rate limiting
- **Lambda Functions**: Serverless data processing
- **Kinesis**: Real-time data streaming
- **S3**: Data lake storage with intelligent tiering
- **RDS PostgreSQL**: Transactional data storage
- **Redshift**: Data warehousing and analytics
- **ECS/Fargate**: Containerized Streamlit application
- **CloudWatch**: Monitoring and alerting

### Estimated Monthly Costs
- **Total Infrastructure**: ~$1,309/month for production workload
- **Development Environment**: ~$200/month
- **Cost optimization strategies included in architecture documentation**

See [docs/architecture.md](docs/architecture.md) for detailed deployment guide.

## 📊 Business Metrics Documentation

### Financial KPIs
- **Gross Revenue**: Total transaction value processed
- **Net Revenue**: Revenue after processing fees and chargebacks
- **Transaction Success Rate**: Percentage of completed transactions
- **Average Transaction Value**: Mean transaction amount
- **Chargeback Rate**: Percentage of transactions disputed
- **Customer Acquisition Cost**: Cost to acquire new customers
- **Customer Lifetime Value**: Average revenue per customer

### Operational Metrics
- **Processing Latency**: Time to process transactions
- **System Availability**: Uptime percentage
- **Error Rates**: Failed transaction rates by error type
- **Throughput**: Transactions processed per second
- **Data Quality Score**: Percentage of valid data records

### Risk Metrics
- **Fraud Detection Rate**: Percentage of fraudulent transactions detected
- **False Positive Rate**: Legitimate transactions flagged as fraud
- **Risk Score Distribution**: Distribution of calculated risk scores
- **Anomaly Detection Rate**: Percentage of transactions with anomalies

## 🔧 Technical Decisions

### Technology Choices
- **Python 3.13**: Latest Python version with performance improvements
- **uv Package Manager**: Fast, reliable dependency management
- **Pydantic V2**: Type-safe data validation with excellent performance
- **Streamlit**: Rapid dashboard development with Python
- **Pandas**: Efficient data manipulation and analysis
- **Plotly**: Interactive visualizations
- **Pytest**: Comprehensive testing framework

### Architecture Decisions
- **Modular Design**: Clear separation of concerns for maintainability
- **Event-Driven Processing**: Scalable data processing pipeline
- **Schema-First Approach**: Pydantic models define data contracts
- **Configuration-Driven**: Environment-based configuration management
- **Test-First Development**: High test coverage for reliability

### Scaling Considerations
- **Horizontal Scaling**: Stateless components for easy scaling
- **Caching Strategy**: Redis for frequently accessed data
- **Database Optimization**: Read replicas and connection pooling
- **Asynchronous Processing**: Background jobs for heavy computations
- **Monitoring**: Comprehensive observability and alerting

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes
4. Add tests for new functionality
5. Run the test suite: `uv run pytest`
6. Commit your changes: `git commit -am 'Add feature'`
7. Push to the branch: `git push origin feature-name`
8. Submit a pull request

### Code Standards
- Follow PEP 8 style guidelines
- Use type hints for all functions
- Add docstrings for public functions
- Maintain >90% test coverage
- Use meaningful variable and function names

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For questions, issues, or contributions:

1. Check the [documentation](docs/) folder
2. Review existing [issues](issues) 
3. Create a new issue with detailed information
4. Contact the development team

## 🔄 Version History

- **v1.0.0** (Current): Initial release with full pipeline functionality
  - Data processing pipeline
  - Fraud detection engine
  - Streamlit dashboard
  - AWS deployment architecture
  - Comprehensive test suite

## 🎯 Roadmap

- **v1.1.0**: Machine learning model improvements
- **v1.2.0**: Real-time streaming enhancements
- **v1.3.0**: Advanced visualization features
- **v2.0.0**: Multi-tenant architecture support

---

Built with ❤️ using Python 3.13, uv, and modern data engineering practices.