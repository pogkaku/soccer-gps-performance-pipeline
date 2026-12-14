from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    avg,
    sum,
    max,
    countDistinct,
    round,
    col
)

# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

MONGO_URI = "mongodb://127.0.0.1:27017"
DATABASE_NAME = "football_performance_db"
COLLECTION_NAME = "player_performance"


# ==========================================
# 2. INITIALIZE SPARK SESSION
# ==========================================

spark = (
    SparkSession.builder
    .appName("FootballGPSTeamAggregation")
    .master("local[*]")
    .config(
        "spark.jars.packages",
        "org.mongodb.spark:mongo-spark-connector_2.13:11.2.0"
    )
    .config(
        "spark.mongodb.read.connection.uri",
        f"{MONGO_URI}/{DATABASE_NAME}.{COLLECTION_NAME}"
    )
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")


# ==========================================
# 3. LOAD PLAYER PERFORMANCE FROM MONGODB
# ==========================================

print("\nLoading player performance data from MongoDB...")

player_df = (
    spark.read
    .format("mongodb")
    .load()
)

print("Player records loaded:", player_df.count())


# ==========================================
# 4. SELECT REQUIRED FIELDS
# ==========================================

players = player_df.select(
    col("_id.player_id").alias("player_id"),
    col("_id.player_name").alias("player_name"),
    col("_id.team_name").alias("team_name"),
    col("total_distance_m"),
    col("average_speed_kmh"),
    col("maximum_speed_kmh"),
    col("average_acceleration"),
    col("gps_records")
)

print("\nPlayer performance data:")
players.show(5, truncate=False)


# ==========================================
# 5. TEAM-LEVEL AGGREGATION
# ==========================================

print("\nPerforming team-level aggregation...")

team_performance = (
    players
    .groupBy("team_name")
    .agg(
        countDistinct("player_id").alias("player_count"),

        round(
            sum("total_distance_m"), 2
        ).alias("total_distance_m"),

        round(
            avg("average_speed_kmh"), 2
        ).alias("avg_player_speed_kmh"),

        round(
            max("maximum_speed_kmh"), 2
        ).alias("max_speed_kmh"),

        round(
            avg("average_acceleration"), 4
        ).alias("avg_acceleration"),

        sum("gps_records").alias("total_gps_records")
    )
    .orderBy("team_name")
)


# ==========================================
# 6. DISPLAY TEAM PERFORMANCE
# ==========================================

print("\n===================================")
print("TEAM-LEVEL PERFORMANCE RESULTS")
print("===================================")

team_performance.show(truncate=False)

print("\nNumber of teams:", team_performance.count())


# ==========================================
# 7. SAVE ANALYTICAL OUTPUT
# ==========================================

print("\nSaving analytical output...")

# Save in Parquet format
parquet_path = OUTPUT_DIR / "team_performance_parquet"

team_performance.write \
    .mode("overwrite") \
    .parquet(str(parquet_path))

# Save in CSV format
csv_path = OUTPUT_DIR / "team_performance_csv"

team_performance.write \
    .mode("overwrite") \
    .option("header", "true") \
    .csv(str(csv_path))

print("\nAnalytical output saved successfully!")

print("Parquet:", parquet_path)
print("CSV:", csv_path)


# ==========================================
# 8. STOP SPARK SESSION
# ==========================================

spark.stop()

print("\nSpark session stopped successfully.")
print("Team aggregation pipeline completed.")