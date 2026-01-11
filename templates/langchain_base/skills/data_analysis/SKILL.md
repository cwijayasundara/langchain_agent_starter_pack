---
name: Data Analysis
description: Analyze datasets, compute statistics, identify patterns, and generate insights.
version: 1.0.0
tags:
  - data
  - analysis
  - statistics
  - visualization
  - insights
triggers:
  - analyze data
  - analyze this
  - statistics
  - what does the data show
  - find patterns
  - correlations
  - trends
  - summarize data
priority: 7
requires:
  - execute_python
author: LangChain Starter Pack
---

Use this skill when the user needs to analyze data, compute statistics, or identify patterns.

## Analysis Workflow

### 1. Understand the Data
- Identify data types (numeric, categorical, temporal)
- Check dimensions (rows, columns)
- Identify missing values
- Understand the domain context

### 2. Exploratory Analysis
- Compute descriptive statistics (mean, median, std, quartiles)
- Check distributions
- Identify outliers
- Look for correlations

### 3. Pattern Discovery
- Trends over time
- Group comparisons
- Clustering patterns
- Anomaly detection

### 4. Insight Generation
- Answer the user's specific questions
- Highlight significant findings
- Provide actionable recommendations
- Note limitations and caveats

## Common Analysis Types

### Descriptive Statistics
- Central tendency: mean, median, mode
- Dispersion: range, variance, standard deviation
- Shape: skewness, kurtosis
- Percentiles and quartiles

### Comparative Analysis
- Group means and differences
- A/B test significance
- Before/after comparisons
- Cohort analysis

### Trend Analysis
- Time series patterns
- Seasonality detection
- Growth rates
- Moving averages

### Correlation Analysis
- Pearson correlation
- Spearman rank correlation
- Feature relationships
- Multicollinearity check

## Response Format

Structure your analysis as:

1. **Data Overview**: Shape, types, quality summary
2. **Key Statistics**: Relevant descriptive stats
3. **Findings**: Main patterns and insights
4. **Visualizations**: Describe or generate charts
5. **Recommendations**: Actionable next steps
6. **Limitations**: Caveats and data quality notes

## Best Practices

- Always check for missing values first
- Use appropriate statistics for data types
- Consider sample size when making claims
- Report confidence intervals where appropriate
- Visualize distributions before computing means
- Check for outliers that may skew results

```example
User: Analyze this sales data and tell me what you find:

date,product,quantity,revenue
2024-01-01,Widget A,100,5000
2024-01-01,Widget B,50,2500
2024-01-02,Widget A,120,6000
2024-01-02,Widget B,45,2250
...

Agent: ## Sales Data Analysis

### Data Overview
- **Records**: 60 rows
- **Date Range**: Jan 1 - Jan 30, 2024
- **Products**: 2 (Widget A, Widget B)
- **Data Quality**: No missing values

### Key Statistics

| Metric | Widget A | Widget B |
|--------|----------|----------|
| Total Units | 3,240 | 1,450 |
| Total Revenue | $162,000 | $72,500 |
| Avg Daily Units | 108 | 48 |
| Avg Unit Price | $50 | $50 |

### Key Findings

1. **Widget A Dominates**: Widget A accounts for 69% of total revenue
2. **Consistent Pricing**: Both products maintain $50/unit pricing
3. **Growth Trend**: Widget A shows 15% week-over-week growth
4. **Widget B Decline**: Widget B volume dropped 10% in week 3

### Visualization Suggestions
- Line chart: Daily sales by product
- Pie chart: Revenue share by product
- Bar chart: Weekly comparison

### Recommendations
1. Investigate Widget B decline - possible inventory or demand issue
2. Consider Widget A inventory planning given growth trend
3. Explore price elasticity testing for Widget A
```

```example
User: What's the correlation between these variables?

age,income,spending_score
25,35000,72
35,55000,45
45,80000,38
...

Agent: ## Correlation Analysis

### Correlation Matrix

|                 | Age    | Income  | Spending |
|-----------------|--------|---------|----------|
| Age             | 1.00   | 0.78*** | -0.42**  |
| Income          | 0.78   | 1.00    | -0.35**  |
| Spending Score  | -0.42  | -0.35   | 1.00     |

*Significance: ** p<0.01, *** p<0.001*

### Key Findings

1. **Strong Positive**: Age and Income (r=0.78)
   - Older individuals tend to have higher incomes
   - This is expected from career progression

2. **Moderate Negative**: Age and Spending Score (r=-0.42)
   - Younger customers have higher spending scores
   - May indicate different spending priorities

3. **Weak Negative**: Income and Spending Score (r=-0.35)
   - Higher income slightly associated with lower spending score
   - Counterintuitive - may warrant deeper investigation

### Recommendations
- Segment marketing by age groups
- Investigate why high-income customers have lower spending scores
- Consider creating income-appropriate product tiers
```
