import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

def get_top_scores_by_combination(df, test_name, top_n=10):
    """
    Get the top N highest scoring episodes for each start_pos_id/target_pos_id combination
    
    Args:
        df (DataFrame): The accessibility metrics dataframe
        test_name (str): Name of the test for display
        top_n (int): Number of top episodes to keep per combination
    
    Returns:
        DataFrame: Top episodes for each combination
    """
    
    # Get top N episodes for each combination
    top_episodes = df.groupby(['start_pos_id', 'target_pos_id']).apply(
        lambda x: x.nlargest(top_n, 'overall_score')
    ).reset_index(drop=True)
    
    # Get summary statistics per combination
    combination_stats = top_episodes.groupby(['start_pos_id', 'target_pos_id']).agg({
        'overall_score': ['count', 'mean', 'max', 'min', 'std']
    }).round(2)
    
    # Flatten column names
    combination_stats.columns = ['episode_count', 'mean_score', 'max_score', 'min_score', 'std_score']
    combination_stats = combination_stats.reset_index()
    
    # Sort by max score descending
    combination_stats = combination_stats.sort_values('max_score', ascending=False)
    
    print(f"\n=== {test_name} - Top {top_n} Episodes per Combination ===")
    print(f"Total combinations analyzed: {len(combination_stats)}")
    print(f"Total episodes selected: {len(top_episodes)}")
    
    print(f"\nSummary by combination (sorted by max score):")
    print("Start ID | Target ID | Episodes | Max Score | Mean Score | Min Score | Std Dev")
    print("-" * 80)
    
    for _, row in combination_stats.iterrows():
        start_id = int(row['start_pos_id'])
        target_id = int(row['target_pos_id'])
        count = int(row['episode_count'])
        max_score = row['max_score']
        mean_score = row['mean_score']
        min_score = row['min_score']
        std_score = row['std_score'] if not pd.isna(row['std_score']) else 0.0
        
        print(f"{start_id:8d} | {target_id:9d} | {count:8d} | {max_score:9.2f} | {mean_score:10.2f} | {min_score:9.2f} | {std_score:7.2f}")
    
    return top_episodes, combination_stats

def plot_top_combinations_scores(stats1, stats2, test1_name="Test 1", test2_name="Test 2", top_n_combinations=10):
    """
    Plot the top combinations based on their maximum scores
    
    Args:
        stats1 (DataFrame): Statistics for test 1
        stats2 (DataFrame): Statistics for test 2
        test1_name (str): Name for test 1
        test2_name (str): Name for test 2
        top_n_combinations (int): Number of top combinations to plot
    """
    
    # Get top combinations from each test
    top_stats1 = stats1.head(top_n_combinations).copy()
    top_stats2 = stats2.head(top_n_combinations).copy()
    
    # Create combination labels
    top_stats1['combination'] = top_stats1['start_pos_id'].astype(int).astype(str) + ' → ' + top_stats1['target_pos_id'].astype(int).astype(str)
    top_stats2['combination'] = top_stats2['start_pos_id'].astype(int).astype(str) + ' → ' + top_stats2['target_pos_id'].astype(int).astype(str)
    
    # Create subplots
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(20, 12))
    
    # Colors for the bars
    colors1 = plt.cm.Set3(np.linspace(0, 1, len(top_stats1)))
    colors2 = plt.cm.Set2(np.linspace(0, 1, len(top_stats2)))
    
    # Plot 1: Test 1 Max Scores
    bars1 = ax1.bar(range(len(top_stats1)), top_stats1['max_score'], color=colors1, alpha=0.8, edgecolor='black', linewidth=0.5)
    ax1.set_xlabel('Start → Target Position Combination')
    ax1.set_ylabel('Maximum Overall Score')
    ax1.set_title(f'{test1_name}: Top {top_n_combinations} Combinations by Max Score')
    ax1.set_xticks(range(len(top_stats1)))
    ax1.set_xticklabels(top_stats1['combination'], rotation=45, ha='right')
    ax1.grid(True, alpha=0.3, axis='y')
    
    # Add value labels on bars
    for i, bar in enumerate(bars1):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=9)
    
    # Plot 2: Test 2 Max Scores
    bars2 = ax2.bar(range(len(top_stats2)), top_stats2['max_score'], color=colors2, alpha=0.8, edgecolor='black', linewidth=0.5)
    ax2.set_xlabel('Start → Target Position Combination')
    ax2.set_ylabel('Maximum Overall Score')
    ax2.set_title(f'{test2_name}: Top {top_n_combinations} Combinations by Max Score')
    ax2.set_xticks(range(len(top_stats2)))
    ax2.set_xticklabels(top_stats2['combination'], rotation=45, ha='right')
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Add value labels on bars
    for i, bar in enumerate(bars2):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=9)
    
    # Plot 3: Test 1 Mean Scores
    bars3 = ax3.bar(range(len(top_stats1)), top_stats1['mean_score'], color=colors1, alpha=0.8, edgecolor='black', linewidth=0.5)
    ax3.set_xlabel('Start → Target Position Combination')
    ax3.set_ylabel('Mean Overall Score')
    ax3.set_title(f'{test1_name}: Mean Score of Top 10 Episodes per Combination')
    ax3.set_xticks(range(len(top_stats1)))
    ax3.set_xticklabels(top_stats1['combination'], rotation=45, ha='right')
    ax3.grid(True, alpha=0.3, axis='y')
    
    # Add value labels on bars
    for i, bar in enumerate(bars3):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=9)
    
    # Plot 4: Test 2 Mean Scores
    bars4 = ax4.bar(range(len(top_stats2)), top_stats2['mean_score'], color=colors2, alpha=0.8, edgecolor='black', linewidth=0.5)
    ax4.set_xlabel('Start → Target Position Combination')
    ax4.set_ylabel('Mean Overall Score')
    ax4.set_title(f'{test2_name}: Mean Score of Top 10 Episodes per Combination')
    ax4.set_xticks(range(len(top_stats2)))
    ax4.set_xticklabels(top_stats2['combination'], rotation=45, ha='right')
    ax4.grid(True, alpha=0.3, axis='y')
    
    # Add value labels on bars
    for i, bar in enumerate(bars4):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=9)
    
    plt.tight_layout()
    plt.show()

def plot_comparison_scores(stats1, stats2, test1_name="Test 1", test2_name="Test 2", top_n_combinations=10):
    """
    Create a comparison plot showing both tests side by side for top combinations
    """
    
    # Get all unique combinations from both tests' top N
    all_combinations = pd.concat([
        stats1[['start_pos_id', 'target_pos_id']].head(top_n_combinations),
        stats2[['start_pos_id', 'target_pos_id']].head(top_n_combinations)
    ]).drop_duplicates()
    
    # Merge with both test results
    comparison = all_combinations.merge(stats1, on=['start_pos_id', 'target_pos_id'], how='left')
    comparison = comparison.merge(stats2, on=['start_pos_id', 'target_pos_id'], 
                                 how='left', suffixes=('_test1', '_test2'))
    comparison = comparison.fillna(0)
    
    # Sort by best max score across both tests
    comparison['best_max'] = np.maximum(comparison['max_score_test1'], comparison['max_score_test2'])
    comparison = comparison.sort_values('best_max', ascending=False).head(top_n_combinations)
    
    # Create combination labels
    comparison['combination'] = (comparison['start_pos_id'].astype(int).astype(str) + 
                               ' → ' + comparison['target_pos_id'].astype(int).astype(str))
    
    # Create comparison plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 8))
    
    x = np.arange(len(comparison))
    width = 0.35
    
    # Max score comparison
    bars1 = ax1.bar(x - width/2, comparison['max_score_test1'], width, 
                   label=test1_name, color='skyblue', alpha=0.8, edgecolor='black', linewidth=0.5)
    bars2 = ax1.bar(x + width/2, comparison['max_score_test2'], width,
                   label=test2_name, color='lightcoral', alpha=0.8, edgecolor='black', linewidth=0.5)
    
    ax1.set_xlabel('Start → Target Position Combination')
    ax1.set_ylabel('Maximum Overall Score')
    ax1.set_title(f'Comparison: Maximum Scores for Top {top_n_combinations} Combinations')
    ax1.set_xticks(x)
    ax1.set_xticklabels(comparison['combination'], rotation=45, ha='right')
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis='y')
    
    # Add value labels
    for bar in bars1:
        height = bar.get_height()
        if height > 0:
            ax1.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                    f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=8)
    
    for bar in bars2:
        height = bar.get_height()
        if height > 0:
            ax1.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                    f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=8)
    
    # Mean score comparison
    bars3 = ax2.bar(x - width/2, comparison['mean_score_test1'], width, 
                   label=test1_name, color='skyblue', alpha=0.8, edgecolor='black', linewidth=0.5)
    bars4 = ax2.bar(x + width/2, comparison['mean_score_test2'], width,
                   label=test2_name, color='lightcoral', alpha=0.8, edgecolor='black', linewidth=0.5)
    
    ax2.set_xlabel('Start → Target Position Combination')
    ax2.set_ylabel('Mean Overall Score (Top 10)')
    ax2.set_title(f'Comparison: Mean Scores for Top {top_n_combinations} Combinations')
    ax2.set_xticks(x)
    ax2.set_xticklabels(comparison['combination'], rotation=45, ha='right')
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Add value labels
    for bar in bars3:
        height = bar.get_height()
        if height > 0:
            ax2.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                    f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=8)
    
    for bar in bars4:
        height = bar.get_height()
        if height > 0:
            ax2.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                    f'{height:.1f}', ha='center', va='bottom', fontweight='bold', fontsize=8)
    
    plt.tight_layout()
    plt.show()

# Load the data
df1 = pd.read_csv("test_1/accessibility_metrics.csv")
df2 = pd.read_csv("test_2/accessibility_metrics.csv")

# Get top 10 episodes for each combination
top_episodes_1, stats_1 = get_top_scores_by_combination(df1, "Test 1", top_n=10)
top_episodes_2, stats_2 = get_top_scores_by_combination(df2, "Test 2", top_n=10)

# Create the plots
plot_top_combinations_scores(stats_1, stats_2, "Test 1", "Test 2", top_n_combinations=10)
plot_comparison_scores(stats_1, stats_2, "Test 1", "Test 2", top_n_combinations=10)

print("\n" + "="*80)
print("DETAILED COMPARISON")
print("="*80)

# Show detailed comparison of top combinations
comparison = stats_1.merge(stats_2, on=['start_pos_id', 'target_pos_id'], 
                          how='outer', suffixes=('_test1', '_test2'))
comparison = comparison.fillna(0)
comparison['best_max'] = np.maximum(comparison['max_score_test1'], comparison['max_score_test2'])
comparison = comparison.sort_values('best_max', ascending=False)

print("Start | Target | Test 1 Max | Test 1 Mean | Test 2 Max | Test 2 Mean | Best Max")
print("-" * 85)
for _, row in comparison.head(15).iterrows():
    start_id = int(row['start_pos_id'])
    target_id = int(row['target_pos_id'])
    max1 = row['max_score_test1'] if row['max_score_test1'] > 0 else 0
    mean1 = row['mean_score_test1'] if row['mean_score_test1'] > 0 else 0
    max2 = row['max_score_test2'] if row['max_score_test2'] > 0 else 0
    mean2 = row['mean_score_test2'] if row['mean_score_test2'] > 0 else 0
    best = row['best_max']
    
    print(f"{start_id:5d} | {target_id:6d} | {max1:10.2f} | {mean1:11.2f} | {max2:10.2f} | {mean2:11.2f} | {best:8.2f}")