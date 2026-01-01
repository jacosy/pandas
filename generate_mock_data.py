import pandas as pd
import numpy as np

def generate_mock_data(spc_size=18000, batch_size=22000, seed=42,
                       categorical_data_type=True, categorical_group_name=False):
    """
    Generate mock data for testing merge and job_id assignment.

    Parameters:
    - spc_size: Number of records for spc_info (default: 18000)
    - batch_size: Number of records for batch_info (default: 22000)
    - seed: Random seed for reproducibility
    - categorical_data_type: Convert data_type to categorical (default: True - RECOMMENDED)
    - categorical_group_name: Convert group_name to categorical (default: False)

    Returns:
    - spc_info: DataFrame with (data_type, group_name)
    - batch_info: DataFrame with (data_type, group_name, group_batch)
    """
    np.random.seed(seed)

    # Realistic configuration matching user's actual data
    n_groups = 7000  # 6,000-8,000 unique group names
    data_types = ['M', 'P', 'S']  # Only 3 data types

    print(f"  Realistic mode: {n_groups} groups, {len(data_types)} data types")

    group_names = [f'Group{i:05d}' for i in range(n_groups)]

    # Generate spc_info - only data_type and group_name
    spc_info = pd.DataFrame({
        'data_type': np.random.choice(data_types, size=spc_size),
        'group_name': np.random.choice(group_names, size=spc_size)
    })

    # Generate batch_info - data_type, group_name, and group_batch
    batch_info = pd.DataFrame({
        'data_type': np.random.choice(data_types, size=batch_size),
        'group_name': np.random.choice(group_names, size=batch_size),
        'group_batch': np.random.randint(1000, 7000, size=batch_size)
    })

    # Apply categorical conversion based on parameters
    conversion_msg = []

    if categorical_data_type:
        spc_info['data_type'] = spc_info['data_type'].astype('category')
        batch_info['data_type'] = batch_info['data_type'].astype('category')
        conversion_msg.append("data_type")

    if categorical_group_name:
        spc_info['group_name'] = spc_info['group_name'].astype('category')
        batch_info['group_name'] = batch_info['group_name'].astype('category')
        conversion_msg.append("group_name")

    if conversion_msg:
        print(f"  Categorical: {', '.join(conversion_msg)}")
    else:
        print(f"  Using object dtype (no categorical conversion)")

    return spc_info, batch_info


if __name__ == '__main__':
    # Test the function
    spc_info, batch_info = generate_mock_data()

    print("Mock Data Generated")
    print("="*60)
    print(f"spc_info: {len(spc_info):,} records")
    print(f"  Columns: {list(spc_info.columns)}")
    print(f"  Memory: {spc_info.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
    print(f"\nbatch_info: {len(batch_info):,} records")
    print(f"  Columns: {list(batch_info.columns)}")
    print(f"  Memory: {batch_info.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")

    print(f"\nspc_info sample:")
    print(spc_info.head())
    print(f"\nbatch_info sample:")
    print(batch_info.head())
