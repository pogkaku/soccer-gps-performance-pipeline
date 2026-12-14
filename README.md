Football GPS Tracking and Match Performance Pipeline

1. Project Overview

This project implements a big data pipeline for processing football match-event data and player GPS tracking data.

The system combines distributed storage and processing technologies to process football performance data and generate analytical outputs at player and team levels.

2. Technology Stack

- Python
- MongoDB
- Apache Hadoop (HDFS)
- Hadoop MapReduce
- Apache Spark (PySpark)
- Parquet
- CSV

3. System Architecture

The project consists of two main processing branches.

Branch 1: Match Event Processing

1. Collect and ingest match-event data.
2. Prepare and validate event records.
3. Store processed event data in HDFS.
4. Apply Hadoop MapReduce to aggregate event counts by team and event type.

Branch 2: GPS Performance Processing

1. Generate and process player GPS tracking data.
2. Store player performance records in MongoDB.
3. Load GPS performance data using Apache Spark.
4. Aggregate player metrics at team level.
5. Export analytical results in CSV and Parquet formats.

4. Analytical Metrics

The GPS analytics component calculates:

- Number of players per team.
- Total distance covered.
- Average player speed.
- Maximum player speed.
- Average acceleration.
- Total GPS records.

The MapReduce component aggregates football match events by team and event type.

5. Project Structure

football-gps-performance-pipeline/
│
├── src/
│ ├── ingestion/
│ ├── loading/
│ ├── mapreduce/
│ │ ├── mapper.py
│ │ ├── reducer.py
│ │ └── prepare_events.py
│ ├── processing/
│ ├── processingsp/
│ │ └── team_aggregation.py
│ └── storage/
│
├── data/
│ ├── raw/
│ └── processed/
│
├── tests/
├── README.md
└── requirements.txt

6. Output

The pipeline generates:

- Aggregated match-event counts.
- Team-level GPS performance summaries.
- CSV analytical datasets.
- Parquet analytical datasets.

7. Project Objective

The objective is to demonstrate how big data technologies can be applied to football performance analysis through distributed storage, data processing and analytical aggregation.

8. Integrated GPS Analytics and Results

The integrated GPS dataset was analyzed using Python and Pandas to evaluate data quality, player performance, and team-level performance.

Dataset Overview

- Total records: 3,960,000
- Total features: 18
- Unique players: 167
- Unique teams: 13
- Unique sessions: 30

Data Quality Assessment

The analytical process included missing-value analysis, duplicate detection, and record-count reconciliation.

- Duplicate records: 0
- Missing values in "match_id": 1,980,000 (50%)
- Missing values in the remaining 17 columns: 0
- Integrated GPS records: 3,960,000
- Cleaned GPS records: 3,960,000
- Records missing from integration: 0

Performance Analytics

Player-level aggregation calculated average and maximum speed, average and maximum acceleration, and maximum recorded distance.

Team-level aggregation calculated average speed and average acceleration for the 13 teams.

Analytical Outputs

The pipeline generates the following reports:

- "missing_values_report.csv"
- "numerical_summary.csv"
- "player_performance_summary.csv"
- "team_performance_summary.csv"

All analytical reports are saved in:

"data/processed/analytics/"