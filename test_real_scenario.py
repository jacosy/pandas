import pandas as pd
import numpy as np
import time

print("="*70)
print("REAL SCENARIO TEST")
print("="*70)
print("\nYour actual data characteristics:")
print("  - data_type: 3 unique values ('M', 'P', 'S')")
print("  - group_name: 6,000-8,000 unique values")
print("  - spc_info: ~18,000 records")
print("  - batch_info: ~22,000 records")
print("="*70)

# Test configurations
configs = [
    {
        'name': 'OPTION 1: No Categorical',
        'data_type_cat': False,
        'group_name_cat': False
    },
    {
        'name': 'OPTION 2: Categorical for data_type ONLY',
        'data_type_cat': True,
        'group_name_cat': False
    },
    {
        'name': 'OPTION 3: Categorical for BOTH',
        'data_type_cat': True,
        'group_name_cat': True
    }
]

results = []

for config in configs:
    print(f"\n{'='*70}")
    print(f"{config['name']}")
    print(f"{'='*70}")

    # Generate realistic data
    np.random.seed(42)

    # Realistic configuration
    n_groups = 7000  # Middle of 6000-8000 range
    data_types = ['M', 'P', 'S']
    group_names = [f'Group{i:05d}' for i in range(n_groups)]

    spc_size = 18000
    batch_size = 22000

    # Generate data
    spc_info = pd.DataFrame({
        'data_type': np.random.choice(data_types, size=spc_size),
        'group_name': np.random.choice(group_names, size=spc_size)
    })

    batch_info = pd.DataFrame({
        'data_type': np.random.choice(data_types, size=batch_size),
        'group_name': np.random.choice(group_names, size=batch_size),
        'group_batch': np.random.randint(1000, 7000, size=batch_size)
    })

    # Apply categorical conversion based on config
    start_convert = time.time()

    if config['data_type_cat']:
        spc_info['data_type'] = spc_info['data_type'].astype('category')
        batch_info['data_type'] = batch_info['data_type'].astype('category')

    if config['group_name_cat']:
        spc_info['group_name'] = spc_info['group_name'].astype('category')
        batch_info['group_name'] = batch_info['group_name'].astype('category')

    convert_time = time.time() - start_convert

    # Measure memory
    spc_mem = spc_info.memory_usage(deep=True).sum()
    batch_mem = batch_info.memory_usage(deep=True).sum()
    total_input_mem = spc_mem + batch_mem

    print(f"\nInput Memory:")
    print(f"  spc_info: {spc_mem / 1024 / 1024:.2f} MB")
    print(f"  batch_info: {batch_mem / 1024 / 1024:.2f} MB")
    print(f"  Total: {total_input_mem / 1024 / 1024:.2f} MB")

    # Perform merge and operations
    start_merge = time.time()
    result = pd.merge(spc_info, batch_info, on=['data_type', 'group_name'], how='inner')
    merge_time = time.time() - start_merge

    start_sort = time.time()
    result.sort_values(['data_type', 'group_name', 'group_batch'], inplace=True)
    sort_time = time.time() - start_sort

    start_group = time.time()
    _ = result.groupby(['data_type', 'group_name'], observed=True).size()
    group_time = time.time() - start_group

    total_time = convert_time + merge_time + sort_time + group_time
    result_mem = result.memory_usage(deep=True).sum()

    print(f"\nOutput Memory:")
    print(f"  Merged result: {result_mem / 1024 / 1024:.2f} MB")
    print(f"  Merged records: {len(result):,}")

    print(f"\nTiming Breakdown:")
    print(f"  Conversion: {convert_time:.4f}s")
    print(f"  Merge: {merge_time:.4f}s")
    print(f"  Sort: {sort_time:.4f}s")
    print(f"  Groupby: {group_time:.4f}s")
    print(f"  TOTAL: {total_time:.4f}s")

    # Store results
    results.append({
        'name': config['name'],
        'input_mem_mb': total_input_mem / 1024 / 1024,
        'output_mem_mb': result_mem / 1024 / 1024,
        'total_time': total_time,
        'merge_time': merge_time
    })

# Comparison
print(f"\n{'='*70}")
print("COMPARISON SUMMARY")
print(f"{'='*70}")

baseline = results[0]

print(f"\n{'Option':<40} {'Input MB':<12} {'Output MB':<12} {'Time (s)':<10}")
print("-" * 70)

for r in results:
    mem_diff = r['input_mem_mb'] - baseline['input_mem_mb']
    time_diff = r['total_time'] - baseline['total_time']

    mem_str = f"{r['input_mem_mb']:.2f} ({mem_diff:+.2f})" if r != baseline else f"{r['input_mem_mb']:.2f}"
    time_str = f"{r['total_time']:.4f} ({time_diff:+.4f})" if r != baseline else f"{r['total_time']:.4f}"

    print(f"{r['name']:<40} {mem_str:<12} {r['output_mem_mb']:.2f}{'':6} {time_str:<10}")

# Recommendation
print(f"\n{'='*70}")
print("RECOMMENDATION FOR YOUR USE CASE")
print(f"{'='*70}")

best_option = results[2]  # Categorical for both
mem_savings = ((baseline['input_mem_mb'] - best_option['input_mem_mb']) / baseline['input_mem_mb']) * 100
time_overhead = ((best_option['total_time'] - baseline['total_time']) / baseline['total_time']) * 100

print(f"""
Scenario Analysis:
  - data_type: 3 values → EXCELLENT candidate for categorical
  - group_name: 7,000 values → GOOD candidate for categorical

Memory Impact:
  - Savings: {mem_savings:.1f}%
  - Absolute: {baseline['input_mem_mb'] - best_option['input_mem_mb']:.2f} MB saved

Performance Impact:
  - Time overhead: {time_overhead:+.1f}%
  - Absolute: {best_option['total_time'] - baseline['total_time']:+.4f}s

RECOMMENDATION: {'✓ USE CATEGORICAL FOR BOTH' if mem_savings > 50 and time_overhead < 20 else '✓ USE CATEGORICAL FOR data_type ONLY' if mem_savings > 30 else '✗ AVOID CATEGORICAL'}

Reasoning:
  1. data_type (3 values): DEFINITELY use categorical
     - Massive memory savings with 18,000+ records
     - No performance penalty, often faster

  2. group_name (7,000 values): {'YES, use categorical' if mem_savings > 50 else 'MAYBE, test with real data'}
     - {'Good' if mem_savings > 50 else 'Modest'} memory savings
     - {'Negligible' if time_overhead < 10 else 'Small'} performance impact
     - Worth it for datasets > 10k records

Best Practice:
  {'Use categorical for BOTH columns' if mem_savings > 50 else 'Use categorical for data_type only'}
""")

print("="*70)
