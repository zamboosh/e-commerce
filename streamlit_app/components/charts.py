"""Chart components for data visualization."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from typing import Dict, List, Optional, Any


def create_time_series_chart(df: pd.DataFrame, x_col: str, y_col: str, 
                           title: str, color_col: Optional[str] = None) -> go.Figure:
    """Create a time series line chart."""
    
    if color_col and color_col in df.columns:
        fig = px.line(df, x=x_col, y=y_col, color=color_col, title=title)
    else:
        fig = px.line(df, x=x_col, y=y_col, title=title)
    
    fig.update_layout(
        showlegend=True if color_col else False,
        hovermode='x unified'
    )
    
    return fig


def create_bar_chart(df: pd.DataFrame, x_col: str, y_col: str, 
                    title: str, orientation: str = 'v', color_col: Optional[str] = None) -> go.Figure:
    """Create a bar chart."""
    
    if orientation == 'h':
        if color_col and color_col in df.columns:
            fig = px.bar(df, x=y_col, y=x_col, orientation='h', color=color_col, title=title)
        else:
            fig = px.bar(df, x=y_col, y=x_col, orientation='h', title=title)
    else:
        if color_col and color_col in df.columns:
            fig = px.bar(df, x=x_col, y=y_col, color=color_col, title=title)
        else:
            fig = px.bar(df, x=x_col, y=y_col, title=title)
    
    return fig


def create_pie_chart(values: List[float], names: List[str], title: str, 
                    color_map: Optional[Dict[str, str]] = None) -> go.Figure:
    """Create a pie chart."""
    
    fig = px.pie(
        values=values,
        names=names,
        title=title,
        color=names if color_map else None,
        color_discrete_map=color_map
    )
    
    fig.update_traces(textposition='inside', textinfo='percent+label')
    
    return fig


def create_histogram(df: pd.DataFrame, col: str, title: str, 
                    bins: int = 30, show_mean: bool = True, 
                    show_median: bool = True) -> go.Figure:
    """Create a histogram with optional mean and median lines."""
    
    data = pd.to_numeric(df[col], errors='coerce').dropna()
    
    fig = px.histogram(data, nbins=bins, title=title, labels={'x': col, 'y': 'Count'})
    
    if show_mean and len(data) > 0:
        mean_val = data.mean()
        fig.add_vline(
            x=mean_val, 
            line_dash="dash", 
            line_color="red",
            annotation_text=f"Mean: {mean_val:.2f}"
        )
    
    if show_median and len(data) > 0:
        median_val = data.median()
        fig.add_vline(
            x=median_val, 
            line_dash="dash", 
            line_color="green",
            annotation_text=f"Median: {median_val:.2f}"
        )
    
    return fig


def create_box_plot(df: pd.DataFrame, y_col: str, title: str, 
                   x_col: Optional[str] = None) -> go.Figure:
    """Create a box plot."""
    
    if x_col and x_col in df.columns:
        fig = px.box(df, x=x_col, y=y_col, title=title)
    else:
        fig = px.box(df, y=y_col, title=title)
    
    return fig


def create_scatter_plot(df: pd.DataFrame, x_col: str, y_col: str, title: str,
                       color_col: Optional[str] = None, size_col: Optional[str] = None) -> go.Figure:
    """Create a scatter plot."""
    
    fig = px.scatter(
        df, 
        x=x_col, 
        y=y_col, 
        title=title,
        color=color_col if color_col and color_col in df.columns else None,
        size=size_col if size_col and size_col in df.columns else None
    )
    
    return fig


def create_correlation_heatmap(df: pd.DataFrame, title: str = "Correlation Heatmap") -> go.Figure:
    """Create a correlation heatmap for numeric columns."""
    
    # Select only numeric columns
    numeric_df = df.select_dtypes(include=[np.number])
    
    if numeric_df.empty:
        st.warning("No numeric columns available for correlation analysis.")
        return go.Figure()
    
    # Calculate correlation matrix
    corr_matrix = numeric_df.corr()
    
    fig = px.imshow(
        corr_matrix,
        title=title,
        labels=dict(color="Correlation"),
        color_continuous_scale='RdBu_r',
        aspect="auto"
    )
    
    # Add correlation values as text
    fig.update_traces(
        text=np.round(corr_matrix.values, 2),
        texttemplate="%{text}",
        textfont={"size": 10}
    )
    
    return fig


def create_funnel_chart(stages: List[str], values: List[int], title: str) -> go.Figure:
    """Create a funnel chart for conversion analysis."""
    
    fig = go.Figure(go.Funnel(
        y=stages,
        x=values,
        textinfo="value+percent initial",
        title=title
    ))
    
    return fig


def create_gauge_chart(value: float, title: str, min_val: float = 0, 
                      max_val: float = 100, threshold: float = 70) -> go.Figure:
    """Create a gauge chart for KPIs."""
    
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title},
        gauge={
            'axis': {'range': [None, max_val]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [min_val, threshold], 'color': "lightgray"},
                {'range': [threshold, max_val], 'color': "gray"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': threshold
            }
        }
    ))
    
    return fig


def create_multi_metric_chart(df: pd.DataFrame, date_col: str, metrics: Dict[str, str], 
                            title: str) -> go.Figure:
    """Create a multi-metric time series chart with subplots."""
    
    num_metrics = len(metrics)
    fig = make_subplots(
        rows=num_metrics, 
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.02,
        subplot_titles=list(metrics.keys())
    )
    
    for i, (metric_name, metric_col) in enumerate(metrics.items(), 1):
        if metric_col in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df[date_col], 
                    y=df[metric_col],
                    mode='lines',
                    name=metric_name,
                    showlegend=False
                ),
                row=i, col=1
            )
    
    fig.update_layout(
        height=200 * num_metrics,
        title_text=title,
        showlegend=False
    )
    
    return fig


def create_waterfall_chart(categories: List[str], values: List[float], title: str) -> go.Figure:
    """Create a waterfall chart for showing cumulative effects."""
    
    fig = go.Figure(go.Waterfall(
        name="", 
        orientation="v",
        measure=["relative"] * (len(categories) - 1) + ["total"],
        x=categories,
        textposition="outside",
        text=[f"+{v}" if v > 0 else f"{v}" for v in values[:-1]] + [f"{values[-1]}"],
        y=values,
        connector={"line": {"color": "rgb(63, 63, 63)"}},
        title=title
    ))
    
    return fig


def create_sunburst_chart(df: pd.DataFrame, path_cols: List[str], value_col: str, title: str) -> go.Figure:
    """Create a sunburst chart for hierarchical data."""
    
    fig = px.sunburst(
        df, 
        path=path_cols, 
        values=value_col,
        title=title
    )
    
    return fig


def create_treemap_chart(df: pd.DataFrame, path_cols: List[str], value_col: str, title: str) -> go.Figure:
    """Create a treemap chart for hierarchical data."""
    
    fig = px.treemap(
        df,
        path=path_cols,
        values=value_col,
        title=title
    )
    
    return fig


def create_violin_plot(df: pd.DataFrame, y_col: str, title: str, x_col: Optional[str] = None) -> go.Figure:
    """Create a violin plot to show distribution shape."""
    
    if x_col and x_col in df.columns:
        fig = px.violin(df, x=x_col, y=y_col, title=title, box=True)
    else:
        fig = px.violin(df, y=y_col, title=title, box=True)
    
    return fig


def create_candlestick_chart(df: pd.DataFrame, date_col: str, open_col: str, 
                           high_col: str, low_col: str, close_col: str, title: str) -> go.Figure:
    """Create a candlestick chart for OHLC data."""
    
    fig = go.Figure(data=go.Candlestick(
        x=df[date_col],
        open=df[open_col],
        high=df[high_col],
        low=df[low_col],
        close=df[close_col],
        name=title
    ))
    
    fig.update_layout(title=title, xaxis_rangeslider_visible=False)
    
    return fig


def create_sankey_diagram(source: List[int], target: List[int], value: List[float],
                         labels: List[str], title: str) -> go.Figure:
    """Create a Sankey diagram for flow visualization."""
    
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=labels
        ),
        link=dict(
            source=source,
            target=target,
            value=value
        )
    )])
    
    fig.update_layout(title_text=title, font_size=10)
    
    return fig


def render_chart_with_controls(chart_func, df: pd.DataFrame, **kwargs):
    """Render a chart with interactive controls."""
    
    with st.expander("Chart Controls", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            height = st.slider("Chart Height", 300, 800, 400, step=50)
            show_grid = st.checkbox("Show Grid", value=True)
        
        with col2:
            theme = st.selectbox("Color Theme", 
                                ["plotly", "plotly_white", "plotly_dark", "ggplot2", "seaborn", "simple_white"])
            show_legend = st.checkbox("Show Legend", value=True)
    
    # Create the chart
    fig = chart_func(df, **kwargs)
    
    # Apply controls
    fig.update_layout(
        height=height,
        showlegend=show_legend,
        template=theme,
        xaxis=dict(showgrid=show_grid),
        yaxis=dict(showgrid=show_grid)
    )
    
    st.plotly_chart(fig, use_container_width=True)


def create_animated_chart(df: pd.DataFrame, x_col: str, y_col: str, 
                         animation_frame: str, title: str, chart_type: str = "scatter") -> go.Figure:
    """Create an animated chart."""
    
    if chart_type == "scatter":
        fig = px.scatter(df, x=x_col, y=y_col, animation_frame=animation_frame, title=title)
    elif chart_type == "bar":
        fig = px.bar(df, x=x_col, y=y_col, animation_frame=animation_frame, title=title)
    elif chart_type == "line":
        fig = px.line(df, x=x_col, y=y_col, animation_frame=animation_frame, title=title)
    else:
        raise ValueError(f"Unsupported chart type: {chart_type}")
    
    fig.update_layout(
        updatemenus=[
            dict(
                type="buttons",
                buttons=[
                    dict(label="Play", method="animate", args=[None]),
                    dict(label="Pause", method="animate", args=[[None], 
                                                              {"frame": {"duration": 0, "redraw": False},
                                                               "mode": "immediate",
                                                               "transition": {"duration": 0}}])
                ],
                direction="left",
                pad={"r": 10, "t": 87},
                showactive=False,
                x=0.1,
                xanchor="right",
                y=0,
                yanchor="top"
            )
        ]
    )
    
    return fig