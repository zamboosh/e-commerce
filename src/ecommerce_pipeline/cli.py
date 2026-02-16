"""CLI interface for the e-commerce data pipeline."""

from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
import pandas as pd

from ecommerce_pipeline.processors.data_loader import DataLoader
from ecommerce_pipeline.processors.validator import DataValidator
from ecommerce_pipeline.processors.transformer import DataTransformer
from ecommerce_pipeline.processors.enricher import DataEnricher
from ecommerce_pipeline.analytics.fraud_detection import FraudDetector
from ecommerce_pipeline.analytics.metrics import MetricsCalculator
from ecommerce_pipeline.analytics.financial_reports import FinancialReporter
from ecommerce_pipeline.models import Transaction
from ecommerce_pipeline.config.settings import get_settings

app = typer.Typer(help="E-commerce Data Pipeline CLI")
console = Console()


@app.command()
def process(
    input_file: str = typer.Option(
        ..., "--input", "-i", help="Input data file (CSV or JSON)"
    ),
    output_file: Optional[str] = typer.Option(
        None, "--output", "-o", help="Output file path"
    ),
    validate: bool = typer.Option(
        True, "--validate/--no-validate", help="Validate data"
    ),
    enrich: bool = typer.Option(True, "--enrich/--no-enrich", help="Enrich data"),
    detect_fraud: bool = typer.Option(
        True, "--fraud/--no-fraud", help="Run fraud detection"
    ),
) -> None:
    """Process e-commerce transaction data through the pipeline."""
    console.print(f"[bold blue]Processing data from:[/bold blue] {input_file}")

    # Load data
    loader = DataLoader(input_file)
    try:
        data = loader.process()
        df = pd.DataFrame(data)
        console.print(f"[green]Loaded {len(df)} records[/green]")
    except Exception as e:
        console.print(f"[red]Error loading data: {e}[/red]")
        raise typer.Exit(1)

    # Validate data
    if validate:
        console.print("[bold]Validating data...[/bold]")
        validator = DataValidator(Transaction, strict_mode=False)
        result = validator.process(data)
        console.print(
            f"[green]Validation: {result.success_rate:.1f}% success rate[/green]"
        )
        console.print(
            f"  Valid: {len(result.valid_records)}, Invalid: {len(result.invalid_records)}"
        )

    # Transform data
    console.print("[bold]Transforming data...[/bold]")
    transformer = DataTransformer()
    df = transformer.process(df)
    console.print(f"[green]Transformation complete: {len(df)} records[/green]")

    # Enrich data
    if enrich:
        console.print("[bold]Enriching data...[/bold]")
        enricher = DataEnricher()
        df = enricher.process(df)
        console.print("[green]Enrichment complete[/green]")

    # Fraud detection
    if detect_fraud:
        console.print("[bold]Running fraud detection...[/bold]")
        fraud_detector = FraudDetector()
        risk_assessments = fraud_detector.process(df)
        high_risk = sum(1 for a in risk_assessments if a.risk_category == "high")
        console.print(f"[yellow]Found {high_risk} high-risk transactions[/yellow]")

    # Save output
    if output_file:
        if output_file.endswith(".csv"):
            df.to_csv(output_file, index=False)
        elif output_file.endswith(".json"):
            df.to_json(output_file, orient="records", indent=2)
        console.print(f"[green]Output saved to: {output_file}[/green]")


@app.command()
def analyze(
    input_file: str = typer.Option(..., "--input", "-i", help="Input data file"),
    report_type: str = typer.Option(
        "summary", "--type", "-t", help="Report type: summary, fraud, financial"
    ),
) -> None:
    """Analyze transaction data and generate reports."""
    console.print(f"[bold blue]Analyzing:[/bold blue] {input_file}")

    # Load data
    loader = DataLoader(input_file)
    data = loader.process()
    df = pd.DataFrame(data)

    if report_type == "summary":
        calculator = MetricsCalculator()
        metrics = calculator.process({"transactions": df})

        table = Table(title="Transaction Summary")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        summary = metrics.get_summary()
        for key, value in summary.items():
            table.add_row(str(key), str(value))

        console.print(table)

    elif report_type == "fraud":
        fraud_detector = FraudDetector()
        assessments = fraud_detector.process(df)
        analysis = fraud_detector.analyze_fraud_patterns(assessments)

        console.print("[bold]Fraud Analysis Results[/bold]")
        console.print(
            f"Total transactions: {analysis.get('summary', {}).get('total_transactions', 0)}"
        )
        console.print(
            f"High risk: {analysis.get('summary', {}).get('high_risk_count', 0)}"
        )
        console.print(
            f"Medium risk: {analysis.get('summary', {}).get('medium_risk_count', 0)}"
        )
        console.print(
            f"Fraud rate: {analysis.get('summary', {}).get('fraud_rate', 0):.2f}%"
        )

    elif report_type == "financial":
        reporter = FinancialReporter()
        report = reporter.process(df)

        console.print("[bold]Financial Report[/bold]")
        console.print(f"Total Revenue: ${report.get('total_revenue', 0):,.2f}")
        console.print(f"Total Transactions: {report.get('total_transactions', 0)}")


@app.command()
def validate(
    input_file: str = typer.Option(..., "--input", "-i", help="Input data file"),
    strict: bool = typer.Option(False, "--strict", help="Use strict validation mode"),
) -> None:
    """Validate transaction data file."""
    loader = DataLoader(input_file)
    data = loader.process()

    validator = DataValidator(Transaction, strict_mode=strict)
    result = validator.process(data)

    console.print(f"[bold]Validation Results[/bold]")
    console.print(f"Total records: {result.total_records}")
    console.print(f"Valid: {len(result.valid_records)}")
    console.print(f"Invalid: {len(result.invalid_records)}")
    console.print(f"Success rate: {result.success_rate:.1f}%")

    if result.invalid_records:
        console.print(f"\n[yellow]Showing first 5 errors:[/yellow]")
        for i, error in enumerate(result.validation_errors[:5]):
            console.print(
                f"  {i + 1}. Record {error.get('record_index')}: {error.get('error_count')} errors"
            )


def main() -> None:
    """Main entry point for the CLI."""
    app()
