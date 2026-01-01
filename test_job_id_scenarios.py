import pandas as pd
import uuid

print("="*70)
print("TESTING JOB_ID ASSIGNMENT SCENARIOS")
print("="*70)

# Create test data that matches all scenarios
test_data = pd.DataFrame({
    'data_type': ['M', 'M', 'M', 'M', 'M',  # Combo1: 2 records
                  'M', 'M', 'M',             # Combo1: 3 more records (total 5)
                  'P', 'P', 'P',             # Combo2: 3 records
                  'P', 'P',                  # Combo2: 2 more records (total 5)
                  'M', 'M', 'M', 'M',        # Combo3: 4 records
                  'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S'],  # Combo4: 10 records
    'group_name': ['GroupA'] * 5 + ['GroupA'] * 3 +  # Combo1
                  ['GroupB'] * 3 + ['GroupB'] * 2 +   # Combo2
                  ['GroupC'] * 4 +                     # Combo3
                  ['GroupD'] * 10,                     # Combo4
    'group_batch': [100, 100, 101, 102, 103,  # Combo1 - different batches
                    104, 105, 106,             # Combo1 continued
                    200, 200, 201,             # Combo2
                    202, 203,                  # Combo2 continued
                    300, 301, 302, 303,        # Combo3
                    400, 401, 402, 403, 404, 405, 406, 407, 408, 409]  # Combo4
})

print("\nTest Data:")
print(test_data.to_string(index=False))

# Assign job_id using the new logic
combination_counts = (
    test_data.groupby(['data_type', 'group_name'], observed=False)
    .size()
    .reset_index(name='record_count')
    .sort_values(['data_type', 'group_name'])
    .reset_index(drop=True)
)

print("\n" + "="*70)
print("COMBINATION SUMMARY")
print("="*70)
print(combination_counts.to_string(index=False))

print("\n" + "="*70)
print("JOB_ID ASSIGNMENT TRACE")
print("="*70)

current_job_id = None
current_count = 0
job_ids = []
trace = []

for idx, row in combination_counts.iterrows():
    records_for_this_combo = row['record_count']

    # Start new job_id if we've reached threshold
    if current_count >= 5:
        trace.append(f"  → NEW job_id (previous total: {current_count} >= 5)")
        current_job_id = str(uuid.uuid4())
        current_count = 0

    # Initialize first job_id if needed
    if current_job_id is None:
        current_job_id = str(uuid.uuid4())
        trace.append(f"  → FIRST job_id created")

    # Assign this combination to current job_id
    job_ids.append(current_job_id)
    trace.append(f"Combo {idx+1}: {row['data_type']} - {row['group_name']:8} | {records_for_this_combo:2} records | job_id: ...{current_job_id[-8:]} | Total: {current_count} + {records_for_this_combo} = {current_count + records_for_this_combo}")
    current_count += records_for_this_combo

for line in trace:
    print(line)

combination_counts['job_id'] = job_ids
combination_counts = combination_counts.drop(columns=['record_count'])

# Merge back
result = test_data.merge(combination_counts, on=['data_type', 'group_name'], how='left')

print("\n" + "="*70)
print("FINAL RESULT")
print("="*70)
print(result.to_string(index=False))

print("\n" + "="*70)
print("VERIFICATION")
print("="*70)

# Group by job_id and show summary
for job_id, group in result.groupby('job_id'):
    unique_combos = group[['data_type', 'group_name']].drop_duplicates()
    print(f"\njob_id: ...{job_id[-8:]}")
    print(f"  Total records: {len(group)}")
    print(f"  Combinations:")
    for _, combo in unique_combos.iterrows():
        combo_data = group[(group['data_type'] == combo['data_type']) &
                           (group['group_name'] == combo['group_name'])]
        batches = combo_data['group_batch'].unique()
        print(f"    {combo['data_type']} - {combo['group_name']}: {len(combo_data)} records, group_batch: {sorted(batches)}")

print("\n" + "="*70)
print("SCENARIO VERIFICATION")
print("="*70)

# Verify scenarios
job_ids_list = result['job_id'].unique()

print("\n✓ Scenario 1: Combo1 (M-GroupA, 8 records) + Combo2 (P-GroupB, 5 records)")
print(f"  Expected: Different job_ids (8 >= 5, so new job_id started)")
combo1_job = result[(result['data_type']=='M') & (result['group_name']=='GroupA')]['job_id'].iloc[0]
combo2_job = result[(result['data_type']=='P') & (result['group_name']=='GroupB')]['job_id'].iloc[0]
print(f"  Result: {'✓ PASS' if combo1_job != combo2_job else '✗ FAIL'} (Combo1: ...{combo1_job[-8:]}, Combo2: ...{combo2_job[-8:]})")

print("\n✓ Scenario 2: All records from M-GroupA have same job_id")
combo1_jobs = result[(result['data_type']=='M') & (result['group_name']=='GroupA')]['job_id'].nunique()
print(f"  Result: {'✓ PASS' if combo1_jobs == 1 else '✗ FAIL'} ({combo1_jobs} unique job_id(s))")

print("\n✓ Scenario 3: Combo3 (4 records) + Combo4 (10 records) = 14 records in same job_id")
combo3_job = result[(result['data_type']=='M') & (result['group_name']=='GroupC')]['job_id'].iloc[0]
combo4_job = result[(result['data_type']=='S') & (result['group_name']=='GroupD')]['job_id'].iloc[0]
print(f"  Result: {'✓ PASS' if combo3_job == combo4_job else '✗ FAIL'} (Same job_id: {combo3_job == combo4_job})")
if combo3_job == combo4_job:
    total_records = len(result[result['job_id'] == combo3_job])
    print(f"  Total records in job_id: {total_records}")

print("\n" + "="*70)
