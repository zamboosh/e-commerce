"""Generate sample data for testing the e-commerce data pipeline."""

import json
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker
import argparse
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ecommerce_pipeline.models import Transaction, Order, Chargeback
from ecommerce_pipeline.utils.currency import CurrencyConverter


def generate_sample_data(num_transactions: int = 1000, output_dir: str = "data/sample"):
    """Generate sample data files for the e-commerce pipeline."""
    
    fake = Faker()
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    print(f"Generating {num_transactions} sample transactions...")
    
    # Generate base transaction data
    transactions = []
    orders = []
    customers = generate_customers(fake, num_customers=200)
    products = generate_products(fake, num_products=500)
    
    start_date = datetime.now() - timedelta(days=90)
    
    for i in range(num_transactions):
        transaction_data = generate_transaction(
            fake, customers, products, start_date, i
        )
        
        transactions.append(transaction_data['transaction'])
        orders.append(transaction_data['order'])
    
    # Generate chargebacks (about 3% of successful transactions)
    successful_transactions = [tx for tx in transactions if tx['status'] == 'completed']
    chargebacks = generate_chargebacks(
        fake, successful_transactions, chargeback_rate=0.03
    )
    
    # Save to files
    save_transactions(transactions, output_path / "transactions.json")
    save_orders(orders, output_path / "orders.json") 
    save_chargebacks(chargebacks, output_path / "chargebacks.csv")
    
    print(f"Sample data generated successfully!")
    print(f"- Transactions: {len(transactions)}")
    print(f"- Orders: {len(orders)}")
    print(f"- Chargebacks: {len(chargebacks)}")
    print(f"- Output directory: {output_path.absolute()}")


def generate_customers(fake: Faker, num_customers: int) -> list:
    """Generate customer data."""
    
    customers = []
    
    for i in range(num_customers):
        customer = {
            'customer_id': f"cust_{fake.uuid4()[:8]}",
            'email': fake.email(),
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'country': fake.country_code(),
            'registration_date': fake.date_between(start_date='-2y', end_date='-1m'),
            'segment': random.choices(['bronze', 'silver', 'gold', 'platinum'], 
                                    weights=[0.5, 0.3, 0.15, 0.05])[0]
        }
        customers.append(customer)
    
    return customers


def generate_products(fake: Faker, num_products: int) -> list:
    """Generate product data."""
    
    categories = ['Electronics', 'Clothing', 'Books', 'Home & Garden', 'Sports', 'Automotive']
    products = []
    
    for i in range(num_products):
        product = {
            'product_id': f"prod_{fake.uuid4()[:8]}",
            'name': fake.catch_phrase(),
            'category': random.choice(categories),
            'price': round(random.lognormvariate(3, 1), 2),
            'created_date': fake.date_between(start_date='-1y', end_date='-1d')
        }
        products.append(product)
    
    return products


def generate_transaction(fake: Faker, customers: list, products: list, 
                        start_date: datetime, index: int) -> dict:
    """Generate a single transaction and corresponding order."""
    
    # Select random customer
    customer = random.choice(customers)
    
    # Generate transaction timing
    # More transactions during business hours and weekdays
    if random.random() < 0.7:  # 70% during business hours
        hour = random.randint(9, 17)
        weekday = random.randint(0, 4)  # Monday-Friday
    else:
        hour = random.choice(list(range(0, 9)) + list(range(18, 24)))
        weekday = random.randint(0, 6)  # Any day
    
    # Random date in the past 90 days
    days_back = random.randint(0, 89)
    base_date = start_date + timedelta(days=days_back)
    
    # Adjust to the specific day of week and hour
    days_to_add = (weekday - base_date.weekday()) % 7
    timestamp = base_date + timedelta(days=days_to_add)
    timestamp = timestamp.replace(hour=hour, minute=random.randint(0, 59), second=random.randint(0, 59))
    
    # Generate order items
    num_items = random.choices([1, 2, 3, 4, 5], weights=[0.5, 0.25, 0.15, 0.08, 0.02])[0]
    order_items = []
    total_amount = 0
    
    for _ in range(num_items):
        product = random.choice(products)
        quantity = random.choices([1, 2, 3], weights=[0.8, 0.15, 0.05])[0]
        unit_price = product['price'] * random.uniform(0.8, 1.2)  # Price variation
        
        order_items.append({
            'product_id': product['product_id'],
            'quantity': quantity,
            'unit_price': round(unit_price, 2)
        })
        
        total_amount += quantity * unit_price
    
    # Add tax and shipping
    tax_rate = 0.08  # 8% tax
    shipping_cost = random.uniform(5, 25) if total_amount < 100 else 0  # Free shipping over $100
    
    tax_amount = total_amount * tax_rate
    final_amount = total_amount + tax_amount + shipping_cost
    
    # Payment method selection (influenced by amount and customer segment)
    if customer['segment'] in ['gold', 'platinum'] and final_amount > 500:
        pm_type = random.choices(['credit_card', 'debit_card'], weights=[0.8, 0.2])[0]
    elif final_amount > 1000:
        pm_type = random.choices(['credit_card', 'debit_card', 'wallet'], weights=[0.7, 0.25, 0.05])[0]
    else:
        pm_type = random.choices(['credit_card', 'debit_card', 'wallet'], weights=[0.5, 0.3, 0.2])[0]
    
    # Payment provider
    if pm_type == 'credit_card':
        pm_provider = random.choices(['visa', 'mastercard', 'amex'], weights=[0.5, 0.35, 0.15])[0]
    elif pm_type == 'debit_card':
        pm_provider = random.choices(['visa', 'mastercard'], weights=[0.6, 0.4])[0]
    else:  # wallet
        pm_provider = random.choices(['paypal', 'apple_pay', 'google_pay'], weights=[0.6, 0.2, 0.2])[0]
    
    # Transaction status (influenced by various factors)
    risk_factors = 0
    
    # Higher risk for large amounts
    if final_amount > 2000:
        risk_factors += 0.1
    
    # Higher risk for unusual hours
    if hour < 6 or hour > 22:
        risk_factors += 0.05
    
    # Higher risk for certain countries
    high_risk_countries = ['XX', 'YY', 'ZZ']  # Placeholder codes
    if customer.get('country') in high_risk_countries:
        risk_factors += 0.15
    
    # Higher risk for wallet payments
    if pm_type == 'wallet':
        risk_factors += 0.03
    
    # Determine success probability
    base_success_rate = 0.92
    success_probability = base_success_rate - risk_factors
    
    if random.random() < success_probability:
        status = 'completed'
        error_code = None
    else:
        status = 'failed'
        error_code = random.choices([
            'insufficient_funds', 'expired_card', 'invalid_cvv', 'declined',
            'fraud_suspected', 'issuer_unavailable'
        ], weights=[0.3, 0.2, 0.2, 0.15, 0.1, 0.05])[0]
        
        # Failed transactions don't complete the order
        final_amount = 0
    
    # Small chance of pending status
    if status == 'completed' and random.random() < 0.02:
        status = 'pending'
    
    # Currency (mostly USD)
    currency = random.choices(['USD', 'EUR', 'GBP', 'CAD'], weights=[0.75, 0.15, 0.07, 0.03])[0]
    
    # Generate IDs
    transaction_id = f"tx_{timestamp.strftime('%Y%m%d')}_{index:06d}"
    order_id = f"ord_{timestamp.strftime('%Y%m%d')}_{index:06d}"
    
    # Create transaction record
    transaction = {
        'transaction_id': transaction_id,
        'order_id': order_id,
        'timestamp': timestamp.isoformat(),
        'amount': round(final_amount, 2),
        'currency': currency,
        'status': status,
        'payment_method': {
            'type': pm_type,
            'provider': pm_provider
        },
        'error_code': error_code
    }
    
    # Create order record
    order = {
        'order_id': order_id,
        'customer_id': customer['customer_id'],
        'timestamp': timestamp.isoformat(),
        'total_amount': round(final_amount, 2),
        'currency': currency,
        'items': order_items,
        'payment_status': 'paid' if status == 'completed' else 'failed' if status == 'failed' else 'pending'
    }
    
    return {
        'transaction': transaction,
        'order': order
    }


def generate_chargebacks(fake: Faker, successful_transactions: list, chargeback_rate: float = 0.03) -> list:
    """Generate chargeback data for successful transactions."""
    
    num_chargebacks = int(len(successful_transactions) * chargeback_rate)
    chargeback_transactions = random.sample(successful_transactions, num_chargebacks)
    
    chargebacks = []
    
    for i, transaction in enumerate(chargeback_transactions):
        # Dispute date is 1-120 days after transaction
        transaction_date = datetime.fromisoformat(transaction['timestamp'])
        days_after = random.randint(1, 120)
        dispute_date = transaction_date + timedelta(days=days_after)
        
        # Reason codes with realistic distribution
        reason_code = random.choices([
            'fraud', 'authorization', 'processing_error', 'consumer_dispute',
            'non_receipt', 'duplicate_processing', 'credit_not_processed',
            'cancelled_recurring', 'product_not_received', 'product_unacceptable'
        ], weights=[0.25, 0.15, 0.12, 0.12, 0.1, 0.08, 0.06, 0.05, 0.04, 0.03])[0]
        
        # Status distribution
        status = random.choices([
            'pending', 'accepted', 'disputed', 'resolved', 'expired'
        ], weights=[0.3, 0.25, 0.2, 0.2, 0.05])[0]
        
        # Resolution date for resolved/expired cases
        resolution_date = None
        if status in ['resolved', 'expired']:
            resolution_days = random.randint(1, 90)
            resolution_date = dispute_date + timedelta(days=resolution_days)
        
        # Chargeback amount (usually full transaction amount, sometimes partial)
        chargeback_amount = transaction['amount']
        if random.random() < 0.1:  # 10% partial chargebacks
            chargeback_amount = round(transaction['amount'] * random.uniform(0.3, 0.9), 2)
        
        chargeback_id = f"cb_{dispute_date.strftime('%Y%m%d')}_{i:06d}"
        
        chargeback = {
            'transaction_id': transaction['transaction_id'],
            'dispute_date': dispute_date.strftime('%Y-%m-%d'),
            'amount': chargeback_amount,
            'reason_code': reason_code,
            'status': status,
            'resolution_date': resolution_date.strftime('%Y-%m-%d') if resolution_date else None
        }
        
        chargebacks.append(chargeback)
    
    return chargebacks


def save_transactions(transactions: list, file_path: Path):
    """Save transactions to JSON file."""
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(transactions, f, indent=2, default=str)


def save_orders(orders: list, file_path: Path):
    """Save orders to JSON file."""
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(orders, f, indent=2, default=str)


def save_chargebacks(chargebacks: list, file_path: Path):
    """Save chargebacks to CSV file."""
    
    if not chargebacks:
        return
    
    fieldnames = ['transaction_id', 'dispute_date', 'amount', 'reason_code', 'status', 'resolution_date']
    
    with open(file_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(chargebacks)


def main():
    """Main function with command line argument parsing."""
    
    parser = argparse.ArgumentParser(description='Generate sample e-commerce data')
    parser.add_argument('--transactions', type=int, default=1000,
                       help='Number of transactions to generate (default: 1000)')
    parser.add_argument('--output-dir', type=str, default='data/sample',
                       help='Output directory for generated files (default: data/sample)')
    
    args = parser.parse_args()
    
    try:
        generate_sample_data(
            num_transactions=args.transactions,
            output_dir=args.output_dir
        )
    except Exception as e:
        print(f"Error generating sample data: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()