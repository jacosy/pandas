import pandas as pd
import numpy as np
import time

print("="*70)
print("CATEGORICAL DTYPE PERFORMANCE TEST")
print("="*70)

# Test with different cardinality scenarios
test_cases = [
    {
        'name': 'LOW CARDINALITY (Current mock data)',
        'description': 'Few unique values, many repeating (50 groups, 4 data types)',
        'n_groups': 50,
        'n_data_types': 4,
        'size': 18000
    },
    {
        'name': 'MEDIUM CARDINALITY',
        'description': 'Moderate unique values (500 groups, 10 data types)',
        'n_groups': 500,
        'n_data_types': 10,
        'size': 18000
    },
    {
        'name': 'HIGH CARDINALITY (User scenario)',
        'description': 'Mostly unique values (15000 groups, 50 data types)',
        'n_groups': 15000,
        'n_data_types': 50,
        'size': 18000
    }
]

for test_case in test_cases:
    print(f"\n{'='*70}")
    print(f"{test_case['name']}")
    print(f"{test_case['description']}")
    print(f"{'='*70}")

    # Generate data
    np.random.seed(42)
    group_names = [f'Group{i:05d}' for i in range(test_case['n_groups'])]
    data_types = [f'Type{i:03d}' for i in range(test_case['n_data_types'])]

    df_original = pd.DataFrame({
        'data_type': np.random.choice(data_types, size=test_case['size']),
        'group_name': np.random.choice(group_names, size=test_case['size'])
    })

    # Calculate cardinality ratio
    cardinality_ratio = test_case['size'] / (
        df_original['data_type'].nunique() * df_original['group_name'].nunique()
    )

    print(f"\nCardinality Analysis:")
    print(f"  Total records: {len(df_original):,}")
    print(f"  Unique group_name: {df_original['group_name'].nunique():,}")
    print(f"  Unique data_type: {df_original['data_type'].nunique():,}")
    print(f"  Repetition ratio: {cardinality_ratio:.2f}x")

    # Test 1: WITHOUT categorical conversion
    print(f"\n{'─'*70}")
    print("TEST 1: WITHOUT Categorical Conversion (object dtype)")
    print(f"{'─'*70}")

    df_no_cat = df_original.copy()

    start_time = time.time()
    mem_before = df_no_cat.memory_usage(deep=True).sum()

    # Simulate some operations
    _ = df_no_cat.sort_values(['data_type', 'group_name'])
    _ = df_no_cat.groupby(['data_type', 'group_name']).size()

    time_no_cat = time.time() - start_time

    print(f"  Memory usage: {mem_before / 1024 / 1024:.2f} MB")
    print(f"  Operation time: {time_no_cat:.4f} seconds")

    # Test 2: WITH categorical conversion
    print(f"\n{'─'*70}")
    print("TEST 2: WITH Categorical Conversion")
    print(f"{'─'*70}")

    df_with_cat = df_original.copy()

    start_time = time.time()
    df_with_cat['data_type'] = df_with_cat['data_type'].astype('category')
    df_with_cat['group_name'] = df_with_cat['group_name'].astype('category')
    conversion_time = time.time() - start_time

    mem_after = df_with_cat.memory_usage(deep=True).sum()

    start_time = time.time()
    # Simulate same operations
    _ = df_with_cat.sort_values(['data_type', 'group_name'])
    _ = df_with_cat.groupby(['data_type', 'group_name'], observed=True).size()

    time_with_cat = time.time() - start_time

    print(f"  Conversion time: {conversion_time:.4f} seconds")
    print(f"  Memory usage: {mem_after / 1024 / 1024:.2f} MB")
    print(f"  Operation time: {time_with_cat:.4f} seconds")

    # Comparison
    print(f"\n{'─'*70}")
    print("COMPARISON SUMMARY")
    print(f"{'─'*70}")

    mem_savings = ((mem_before - mem_after) / mem_before) * 100
    mem_savings_mb = (mem_before - mem_after) / 1024 / 1024
    total_time_with_cat = conversion_time + time_with_cat

    print(f"  Memory savings: {mem_savings:+.1f}% ({mem_savings_mb:+.2f} MB)")
    print(f"  Total time (no cat): {time_no_cat:.4f}s")
    print(f"  Total time (with cat): {total_time_with_cat:.4f}s")
    print(f"  Time difference: {total_time_with_cat - time_no_cat:+.4f}s")

    # Recommendation
    print(f"\n  RECOMMENDATION: ", end="")
    if mem_savings > 30 and total_time_with_cat <= time_no_cat * 1.2:
        print("✓ USE CATEGORICAL (good memory savings, acceptable speed)")
    elif mem_savings > 50:
        print("✓ USE CATEGORICAL (excellent memory savings)")
    elif mem_savings < 10 or total_time_with_cat > time_no_cat * 1.5:
        print("✗ AVOID CATEGORICAL (minimal benefit or slower)")
    else:
        print("~ OPTIONAL (modest benefits)")

print("\n" + "="*70)
print("CONCLUSION")
print("="*70)
print("""
Categorical dtype is beneficial when:
  1. Low cardinality: Few unique values with many repetitions
  2. Large datasets: More rows mean more repeated values
  3. Memory-constrained: When memory is a critical concern

Categorical dtype is NOT beneficial when:
  1. High cardinality: Most values are unique (>50% unique)
  2. Small datasets: Overhead not worth it for small data
  3. Frequent modifications: Categories rebuild on changes

For your use case (unlikely to have same group_name/data_type):
  → AVOID categorical conversion
  → Use regular object or string dtype
  → Focus on other optimizations (efficient merges, vectorization)
""")
print("="*70)
