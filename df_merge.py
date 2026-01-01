import pandas as pd
import uuid
import time
from generate_mock_data import generate_mock_data

print("="*60)
print("DataFrame Merge with Optimized job_id Assignment")
print("="*60)

# ============================================================
# STEP 1: Load/Generate Data
# ============================================================
print("\nSTEP 1: Generating mock data...")

# OPTIMAL CONFIGURATION for your use case:
# - data_type: 3 values (M, P, S) → Use categorical (massive benefit)
# - group_name: 6,000-8,000 values → Don't use categorical (modest benefit, slower)

start_time = time.time()
spc_info, batch_info = generate_mock_data(
    spc_size=18000,
    batch_size=22000,
    categorical_data_type=True,   # ✓ RECOMMENDED: data_type has only 3 values
    categorical_group_name=False  # ✓ OPTIMAL: 7k values, skip for performance
)
data_gen_time = time.time() - start_time

print(f"  spc_info: {len(spc_info):,} records, {spc_info.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
print(f"  batch_info: {len(batch_info):,} records, {batch_info.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
print(f"  Time: {data_gen_time:.4f} seconds")

# ============================================================
# STEP 2: Merge DataFrames
# ============================================================
print("\nSTEP 2: Merging dataframes...")
start_time = time.time()

result = pd.merge(
    spc_info,
    batch_info,
    on=['data_type', 'group_name'],
    how='inner'  # or 'left' depending on your needs
)

merge_time = time.time() - start_time
print(f"  Merged records: {len(result):,}")
print(f"  Time: {merge_time:.4f} seconds")

# ============================================================
# STEP 3: Sort by data_type, group_name, group_batch
# ============================================================
print("\nSTEP 3: Sorting results...")
start_time = time.time()

result.sort_values(['data_type', 'group_name', 'group_batch'], inplace=True, ignore_index=True)

sort_time = time.time() - start_time
print(f"  Time: {sort_time:.4f} seconds")

# ============================================================
# STEP 4: Assign job_id
# ============================================================
print("\nSTEP 4: Assigning job_id...")
print("\nJob ID Assignment Rules:")
print("  1. Goal: ~5 RECORDS per job_id (not combinations)")
print("  2. Same (data_type, group_name) ALWAYS share the same job_id")
print("  3. Start new job_id when current_count >= 5")
print("  4. OK to exceed 5 if a single combination has many records")

start_time = time.time()

# Get unique (data_type, group_name) combinations and count records for each
combination_counts = (
    result.groupby(['data_type', 'group_name'], observed=True)
    .size()
    .reset_index(name='record_count')
    .sort_values(['data_type', 'group_name'])
    .reset_index(drop=True)
)

print(f"\n  Unique (data_type, group_name) combinations: {len(combination_counts)}")

# Assign job_id based on record count (goal: ~5 records per job_id)
# Initialize first job_id if needed
current_job_id = str(uuid.uuid4())
current_count = 0
job_ids = []

for idx, row in combination_counts.iterrows():
    records_for_this_combo = row['record_count']

    # Start new job_id if we've reached threshold
    if current_count >= 5:
        current_job_id = str(uuid.uuid4())
        current_count = 0

    # Assign this combination to current job_id
    job_ids.append(current_job_id)
    current_count += records_for_this_combo

combination_counts['job_id'] = job_ids

# Count unique job_ids
n_job_ids = combination_counts['job_id'].nunique()
print(f"  Number of job_ids created: {n_job_ids}")

# Show distribution
records_per_job = combination_counts.groupby('job_id')['record_count'].sum()
print(f"  Records per job_id - Min: {records_per_job.min()}, Max: {records_per_job.max()}, Mean: {records_per_job.mean():.1f}")

# Drop record_count as we don't need it in the final merge
combination_counts = combination_counts.drop(columns=['record_count'])

# Merge job_id back to the main result
result = result.merge(combination_counts, on=['data_type', 'group_name'], how='left')

job_id_time = time.time() - start_time
print(f"  Time: {job_id_time:.4f} seconds")

# ============================================================
# STEP 5: Keep only required columns
# ============================================================
print("\nSTEP 5: Selecting final columns...")
result = result[['data_type', 'group_name', 'group_batch', 'job_id']]

print(f"  Final columns: {list(result.columns)}")
print(f"  Final memory: {result.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")

# ============================================================
# VERIFICATION
# ============================================================
print("\n" + "="*60)
print("VERIFICATION")
print("="*60)

# Check that each (data_type, group_name) has exactly one job_id
verification = result.groupby(['data_type', 'group_name'], observed=True)['job_id'].nunique()
all_correct = (verification == 1).all()

print(f"\n✓ All (data_type, group_name) have exactly 1 job_id: {'YES' if all_correct else 'NO'}")

# Show records per job_id distribution
records_per_job = result.groupby('job_id', observed=False).size()
print(f"\nRecords per job_id (Goal: ~5):")
print(f"  Min: {records_per_job.min()}")
print(f"  Max: {records_per_job.max()}")
print(f"  Mean: {records_per_job.mean():.1f}")
print(f"  Median: {records_per_job.median():.1f}")

# Count how many (data_type, group_name) combinations share each job_id
job_id_counts = result.groupby('job_id', observed=False)[['data_type', 'group_name']].apply(
    lambda x: x.drop_duplicates().shape[0]
)

print(f"\nCombinations per job_id:")
print(f"  Min: {job_id_counts.min()}")
print(f"  Max: {job_id_counts.max()}")
print(f"  Mean: {job_id_counts.mean():.2f}")

# Show examples
print("\n" + "="*60)
print("EXAMPLES: First 3 job_ids")
print("="*60)

for i, job_id in enumerate(result['job_id'].unique()[:3]):
    job_data = result[result['job_id'] == job_id]
    unique_combos = job_data[['data_type', 'group_name']].drop_duplicates()

    print(f"\njob_id: {job_id[:16]}...")
    print(f"  Total records: {len(job_data):,}")
    print(f"  Unique (data_type, group_name) combinations: {len(unique_combos)}")
    print(f"  Combinations:")

    for idx, (_, row) in enumerate(unique_combos.iterrows(), 1):
        combo_data = job_data[
            (job_data['data_type'] == row['data_type']) &
            (job_data['group_name'] == row['group_name'])
        ]
        n_batches = combo_data['group_batch'].nunique()
        print(f"    {idx}. {row['data_type']} - {row['group_name']}: {len(combo_data)} records, {n_batches} group_batch values")

# ============================================================
# PERFORMANCE SUMMARY
# ============================================================
print("\n" + "="*60)
print("PERFORMANCE SUMMARY")
print("="*60)

total_time = data_gen_time + merge_time + sort_time + job_id_time

print(f"\nTiming breakdown:")
print(f"  Data generation: {data_gen_time:.4f}s")
print(f"  Merge operation: {merge_time:.4f}s")
print(f"  Sort operation: {sort_time:.4f}s")
print(f"  job_id assignment: {job_id_time:.4f}s")
print(f"  TOTAL: {total_time:.4f}s")

print(f"\nMemory efficiency:")
print(f"  Input: {(spc_info.memory_usage(deep=True).sum() + batch_info.memory_usage(deep=True).sum()) / 1024 / 1024:.2f} MB")
print(f"  Output: {result.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")

print("\n" + "="*60)
print("Sample output (first 20 records):")
print("="*60)
print(result.head(20).to_string())

# ============================================================
# FULL RESULT GROUPED BY JOB_ID
# ============================================================
print("\n" + "="*60)
print("FULL MERGED RESULT GROUPED BY JOB_ID")
print("="*60)

# Group by job_id and display all records
for job_idx, (job_id, job_group) in enumerate(result.groupby('job_id', sort=False), 1):
    print(f"\n{'='*60}")
    print(f"JOB_ID #{job_idx}: {job_id}")
    print(f"{'='*60}")

    # Get unique (data_type, group_name) combinations for this job_id
    unique_combos = job_group[['data_type', 'group_name']].drop_duplicates()

    print(f"Total records: {len(job_group):,}")
    print(f"Unique (data_type, group_name) combinations: {len(unique_combos)}")

    # Show details for each combination
    for combo_idx, (_, combo_row) in enumerate(unique_combos.iterrows(), 1):
        dt = combo_row['data_type']
        gn = combo_row['group_name']

        combo_data = job_group[
            (job_group['data_type'] == dt) &
            (job_group['group_name'] == gn)
        ].sort_values('group_batch')

        n_batches = combo_data['group_batch'].nunique()

        print(f"\n  [{combo_idx}] {dt} - {gn}:")
        print(f"      Records: {len(combo_data):,}")
        print(f"      Unique group_batch values: {n_batches}")
        print(f"      group_batch range: {combo_data['group_batch'].min()} - {combo_data['group_batch'].max()}")

        # Show first 10 records for this combination
        print(f"\n      First 10 records:")
        print(combo_data.head(10).to_string(index=False, max_colwidth=40))

        if len(combo_data) > 10:
            print(f"      ... ({len(combo_data) - 10} more records)")

print("\n" + "="*60)
print("DONE!")
print("="*60)
