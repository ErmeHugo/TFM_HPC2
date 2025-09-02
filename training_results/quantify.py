import pandas as pd

def count_high_scores_by_combination(df, test_name, threshold=55):
    """
    Count episodes with overall_score > threshold for each start_pos_id/target_pos_id combination
    
    Args:
        df (DataFrame): The accessibility metrics dataframe
        test_name (str): Name of the test for display
        threshold (int): Score threshold (default 60)
    
    Returns:
        DataFrame: Summary of counts by combination
    """
    
    # Filter episodes with score > threshold
    high_score_episodes = df[df['overall_score'] > threshold]
    
    # Count by start_pos_id and target_pos_id combination
    combination_counts = high_score_episodes.groupby(['start_pos_id', 'target_pos_id']).size().reset_index(name='count')
    
    # Sort by count descending, then by start_pos_id, then by target_pos_id for consistent ordering
    combination_counts = combination_counts.sort_values(['count', 'start_pos_id', 'target_pos_id'], 
                                                       ascending=[False, True, True])
    
    print(f"\n=== {test_name} - Episodes with overall_score > {threshold} ===")
    print(f"Total episodes with score > {threshold}: {len(high_score_episodes)}")
    print(f"Total unique start/target combinations: {len(combination_counts)}")
    print("\nBreakdown by start_pos_id / target_pos_id combination:")
    print("Start ID | Target ID | Count")
    print("-" * 30)
    
    total_count = 0
    for _, row in combination_counts.iterrows():
        start_id = int(row['start_pos_id'])
        target_id = int(row['target_pos_id'])
        count = int(row['count'])
        total_count += count
        print(f"{start_id:8d} | {target_id:9d} | {count:5d}")
    
    print(f"\nTotal episodes counted: {total_count}")
    
    return combination_counts

# Load the data
df1 = pd.read_csv("sb3/accessibility_metrics.csv")
df2 = pd.read_csv("rllib/accessibility_metrics.csv")

# Get counts for both tests
test1_counts = count_high_scores_by_combination(df1, "Test 1")
test2_counts = count_high_scores_by_combination(df2, "Test 2")

# Optional: Compare the two tests
print("\n" + "="*60)
print("COMPARISON SUMMARY")
print("="*60)

# Merge the results for comparison
comparison = test1_counts.merge(test2_counts, on=['start_pos_id', 'target_pos_id'], 
                               how='outer', suffixes=('_test1', '_test2'))
comparison = comparison.fillna(0)  # Fill missing combinations with 0
comparison['total_episodes'] = comparison['count_test1'] + comparison['count_test2']
comparison['difference'] = comparison['count_test2'] - comparison['count_test1']

# Sort by total episodes descending
comparison = comparison.sort_values('total_episodes', ascending=False)

print("Start ID | Target ID | Test 1 | Test 2 | Total | Difference (T2-T1)")
print("-" * 70)
for _, row in comparison.iterrows():
    start_id = int(row['start_pos_id'])
    target_id = int(row['target_pos_id'])
    count1 = int(row['count_test1'])
    count2 = int(row['count_test2'])
    total = int(row['total_episodes'])
    diff = int(row['difference'])
    
    # Add indicator for significant differences (using ASCII characters)
    indicator = ""
    if diff > 0:
        indicator = " UP"
    elif diff < 0:
        indicator = " DOWN"
    
    print(f"{start_id:8d} | {target_id:9d} | {count1:6d} | {count2:6d} | {total:5d} | {diff:10d}{indicator}")

print(f"\nOverall Summary:")
print(f"Test 1 total: {test1_counts['count'].sum()}")
print(f"Test 2 total: {test2_counts['count'].sum()}")
print(f"Difference: {test2_counts['count'].sum() - test1_counts['count'].sum()}")

# Show combinations that appear in only one test
only_test1 = comparison[(comparison['count_test1'] > 0) & (comparison['count_test2'] == 0)]
only_test2 = comparison[(comparison['count_test1'] == 0) & (comparison['count_test2'] > 0)]

if len(only_test1) > 0:
    print(f"\nCombinations only in Test 1: {len(only_test1)}")
    for _, row in only_test1.iterrows():
        print(f"  Start {int(row['start_pos_id'])} -> Target {int(row['target_pos_id'])}: {int(row['count_test1'])} episodes")

if len(only_test2) > 0:
    print(f"\nCombinations only in Test 2: {len(only_test2)}")
    for _, row in only_test2.iterrows():
        print(f"  Start {int(row['start_pos_id'])} -> Target {int(row['target_pos_id'])}: {int(row['count_test2'])} episodes")