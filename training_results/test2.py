import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

def get_invalid_episodes_from_summaries(summary_csv_path):
    """
    Clean the summary file by removing duplicate episodes, keeping only the first occurrence,
    then sort by overall_score in descending order
    
    Args:
        summary_csv_path (str): Path to the successful_episode_summaries.csv file
        
    Returns:
        tuple: (cleaned_summary_df, episodes_with_duplicates)
    """
    
    try:
        df_summary = pd.read_csv(summary_csv_path)
        
        print("=== Summary-Based Episode Cleaning ===")
        
        # Find episodes that appear more than once (non-unique episodes)
        episode_counts = df_summary['episode'].value_counts()
        episodes_with_duplicates = episode_counts[episode_counts > 1].index.tolist()
        
        if episodes_with_duplicates:
            print(f"Found {len(episodes_with_duplicates)} episodes with multiple entries:")
            for episode in sorted(episodes_with_duplicates):
                count = episode_counts[episode]
                print(f"  Episode {episode}: {count} entries (will keep first, remove {count-1})")
        else:
            print("All episodes in summary file are unique - no cleaning needed.")
        
        # Remove duplicates, keeping the first occurrence
        cleaned_summary = df_summary.drop_duplicates(subset=['episode'], keep='first')
        
        # Sort by accessibility_score in descending order (best scores first)
        if 'accessibility_score' in cleaned_summary.columns:
            cleaned_summary = cleaned_summary.sort_values('accessibility_score', ascending=False).reset_index(drop=True)
            print(f"  Episodes sorted by accessibility_score (descending)")
            print(f"  Best score: {cleaned_summary['accessibility_score'].iloc[0]:.3f}")
            print(f"  Worst score: {cleaned_summary['accessibility_score'].iloc[-1]:.3f}")
        else:
            print(f"  Warning: 'accessibility_score' column not found - no sorting applied")
        
        print(f"\nSummary file statistics:")
        print(f"  Original total rows: {len(df_summary)}")
        print(f"  Unique episodes: {df_summary['episode'].nunique()}")
        print(f"  Episodes with duplicates: {len(episodes_with_duplicates)}")
        print(f"  Duplicate rows removed: {len(df_summary) - len(cleaned_summary)}")
        print(f"  Final rows after cleaning: {len(cleaned_summary)}")
        
        return cleaned_summary, episodes_with_duplicates
        
    except FileNotFoundError:
        print(f"Summary file not found: {summary_csv_path}")
        print("Proceeding without summary-based cleaning")
        return None, []
    except Exception as e:
        print(f"Error reading summary file: {e}")
        return None, []

def filter_episodes_by_summary(df_paths, cleaned_summary):
    """
    Keep only episodes that exist in the cleaned summary (no longer removing episodes entirely)
    
    Args:
        df_paths (DataFrame): Path data dataframe
        cleaned_summary (DataFrame): Cleaned summary dataframe with unique episodes
        
    Returns:
        DataFrame: Filtered dataframe containing only episodes present in cleaned summary
    """
    
    if cleaned_summary is None:
        print("No summary data available - returning original path data")
        return df_paths
    
    # Get valid episodes from cleaned summary
    valid_episodes = set(cleaned_summary['episode'].unique())
    
    # Keep only episodes that are in the cleaned summary
    clean_df = df_paths[df_paths['episode'].isin(valid_episodes)]
    
    print(f"\n=== Path Data Filtering Results ===")
    print(f"  Original episodes in paths: {df_paths['episode'].nunique()}")
    print(f"  Valid episodes from cleaned summary: {len(valid_episodes)}")
    print(f"  Episodes kept in paths: {clean_df['episode'].nunique()}")
    print(f"  Original path points: {len(df_paths)}")
    print(f"  Remaining path points: {len(clean_df)}")
    
    # Show which episodes from paths were removed (if any)
    original_episodes = set(df_paths['episode'].unique())
    removed_episodes = original_episodes - valid_episodes
    if removed_episodes:
        print(f"  Episodes removed from paths (not in cleaned summary): {sorted(removed_episodes)}")
    
    return clean_df

def visualize_episode_trajectory(paths_csv_path, episode_number, summary_csv_path):
    """
    Visualize the trajectory of a specific successful episode
    Cleaning is done by removing duplicate summary entries, not entire episodes
    
    Args:
        paths_csv_path (str): Path to the successful_episode_paths.csv file
        episode_number (int): Episode number to visualize
        summary_csv_path (str): Path to the successful_episode_summaries.csv file
    """
    
    try:
        # Get cleaned summary (removes duplicate entries, keeps episodes)
        cleaned_summary, episodes_with_duplicates = get_invalid_episodes_from_summaries(summary_csv_path)
        
        # Read the paths CSV file
        df = pd.read_csv(paths_csv_path, nrows=250000)
        
        # Filter based on cleaned summary
        df = filter_episodes_by_summary(df, cleaned_summary)
        
        # Filter data for the specific episode
        episode_data = df[df['episode'] == episode_number]
        
        if episode_data.empty:
            print(f"Episode {episode_number} not found in the cleaned data")
            if cleaned_summary is not None:
                available_episodes = sorted(cleaned_summary['episode'].unique())
                print(f"Available episodes: {available_episodes[:10]}{'...' if len(available_episodes) > 10 else ''}")
            return
        
        # Get episode summary information including accessibility_score
        episode_summary = None
        accessibility_score = None
        episode_rank = None
        if cleaned_summary is not None:
            episode_summary = cleaned_summary[cleaned_summary['episode'] == episode_number]
            if not episode_summary.empty:
                accessibility_score = episode_summary['accessibility_score'].iloc[0]
                # Find the rank of this episode (1-based)
                episode_rank = cleaned_summary.index[cleaned_summary['episode'] == episode_number].tolist()[0] + 1
        
        # Check if this episode had duplicates in the summary
        if episode_number in episodes_with_duplicates:
            print(f"Note: Episode {episode_number} had duplicate entries in summary - using highest accessibility_score")
        
        # Extract trajectory data
        x_path = episode_data['path_x'].values
        z_path = episode_data['path_z'].values
        speeds = episode_data['speed'].values
        times = episode_data['time_step'].values
        
        # Get start and target positions (same for all rows in this episode)
        start_x = episode_data['start_x'].iloc[0]
        start_z = episode_data['start_z'].iloc[0]
        target_x = episode_data['target_x'].iloc[0]
        target_z = episode_data['target_z'].iloc[0]
        
        # Get position IDs for title
        start_id = episode_data['start_pos_id'].iloc[0]
        target_id = episode_data['target_pos_id'].iloc[0]
        
        # Create the plot
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # Plot 1: Trajectory with speed color coding
        scatter = ax1.scatter(x_path, z_path, c=speeds, cmap='viridis', 
                            s=30, alpha=0.7, edgecolors='black', linewidth=0.5)
        
        # Plot the path as a line
        ax1.plot(x_path, z_path, 'gray', alpha=0.5, linewidth=1, linestyle='--')
        
        # Mark start and target positions
        ax1.scatter(start_x, start_z, c='green', s=200, marker='o', 
                   edgecolors='black', linewidth=2, label='Start', zorder=5)
        ax1.scatter(target_x, target_z, c='red', s=200, marker='*', 
                   edgecolors='black', linewidth=2, label='Target', zorder=5)
        
        # Mark actual start and end of trajectory
        ax1.scatter(x_path[0], z_path[0], c='lightgreen', s=100, marker='o', 
                   edgecolors='darkgreen', linewidth=2, label='Actual Start', zorder=4)
        ax1.scatter(x_path[-1], z_path[-1], c='orange', s=100, marker='*', 
                   edgecolors='darkorange', linewidth=2, label='Actual End', zorder=4)
        
        # Add colorbar for speed
        cbar = plt.colorbar(scatter, ax=ax1)
        cbar.set_label('Speed (m/s)', rotation=270, labelpad=15)
        
        # Enhanced title with accessibility score and rank
        title_parts = [f'Episode {episode_number} Trajectory']
        if accessibility_score is not None and episode_rank is not None:
            title_parts.append(f'Accessibility Score: {accessibility_score:.3f} (Rank #{episode_rank})')
        title_parts.append(f'Start ID: {start_id}, Target ID: {target_id}')
        
        # Formatting
        ax1.set_xlabel('X Position (m)')
        ax1.set_ylabel('Z Position (m)')
        ax1.set_title('\n'.join(title_parts))
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        ax1.set_aspect('equal', adjustable='box')
        
        # Plot 2: Speed over time
        ax2.plot(times, speeds, 'b-', linewidth=2, alpha=0.7)
        ax2.fill_between(times, speeds, alpha=0.3)
        ax2.set_xlabel('Time (seconds)')
        ax2.set_ylabel('Speed (m/s)')
        
        # Enhanced speed plot title
        speed_title = f'Speed Profile - Episode {episode_number}'
        if accessibility_score is not None:
            speed_title += f' (Score: {accessibility_score:.3f})'
        ax2.set_title(speed_title)
        ax2.grid(True, alpha=0.3)
        
        # Add some statistics to the speed plot
        avg_speed = np.mean(speeds)
        max_speed = np.max(speeds)
        ax2.axhline(y=avg_speed, color='red', linestyle='--', alpha=0.7, 
                   label=f'Avg Speed: {avg_speed:.2f} m/s')
        ax2.legend()
        
        plt.tight_layout()
        
        # Print episode statistics
        total_time = times[-1] - times[0]
        total_distance = np.sum(np.sqrt(np.diff(x_path)**2 + np.diff(z_path)**2))
        straight_distance = np.sqrt((target_x - start_x)**2 + (target_z - start_z)**2)
        efficiency = straight_distance / total_distance * 100
        
        print(f"\n=== Episode {episode_number} Statistics ===")
        
        # Add accessibility score and ranking information
        if accessibility_score is not None and episode_rank is not None:
            print(f"Accessibility Score: {accessibility_score:.3f} (Rank #{episode_rank})")
        elif accessibility_score is not None:
            print(f"Accessibility Score: {accessibility_score:.3f}")
        else:
            print("Accessibility Score: Not available")
        
        print(f"Start Position: ({start_x:.1f}, {start_z:.1f}) [ID: {start_id}]")
        print(f"Target Position: ({target_x:.1f}, {target_z:.1f}) [ID: {target_id}]")
        print(f"Total Time: {total_time:.2f} seconds")
        print(f"Total Distance: {total_distance:.2f} meters")
        print(f"Straight Distance: {straight_distance:.2f} meters")
        print(f"Path Efficiency: {efficiency:.1f}%")
        print(f"Average Speed: {avg_speed:.2f} m/s")
        print(f"Max Speed: {max_speed:.2f} m/s")
        print(f"Path Points: {len(x_path)}")
        
        # Add additional summary metrics if available
        if episode_summary is not None and not episode_summary.empty:
            print(f"\n=== Additional Summary Metrics ===")
            # Display other columns from the summary (excluding episode and accessibility_score which we already showed)
            summary_cols = [col for col in episode_summary.columns if col not in ['episode', 'accessibility_score']]
            for col in summary_cols:
                value = episode_summary[col].iloc[0]
                if isinstance(value, (int, float)):
                    if isinstance(value, float):
                        print(f"{col.replace('_', ' ').title()}: {value:.3f}")
                    else:
                        print(f"{col.replace('_', ' ').title()}: {value}")
                else:
                    print(f"{col.replace('_', ' ').title()}: {value}")
        
        plt.show()
        
    except FileNotFoundError:
        print(f"File not found: {paths_csv_path}")
    except Exception as e:
        print(f"Error: {e}")

def list_available_episodes(paths_csv_path, summary_csv_path, max_episodes=10):
    """
    List available episodes after cleaning duplicates from summary file, sorted by overall_score
    
    Args:
        paths_csv_path (str): Path to the successful_episode_paths.csv file
        summary_csv_path (str): Path to the successful_episode_summaries.csv file
        max_episodes (int): Maximum number of episodes to display
    """
    
    try:
        # Get cleaned summary (removes duplicate entries, keeps episodes, sorted by score)
        cleaned_summary, episodes_with_duplicates = get_invalid_episodes_from_summaries(summary_csv_path)
        
        # Read and filter the paths data
        df = pd.read_csv(paths_csv_path, nrows=250000)
        df = filter_episodes_by_summary(df, cleaned_summary)
        
        # Get episodes in the same order as the cleaned summary (sorted by accessibility_score)
        if cleaned_summary is not None and 'accessibility_score' in cleaned_summary.columns:
            episodes_ordered = cleaned_summary['episode'].tolist()
            print(f"\nAvailable episodes (sorted by accessibility_score, showing top {max_episodes}):")
            print("Rank | Episode | Accessibility Score | Start ID | Target ID | Path Points | Status")
            print("-" * 85)
            
            for i, episode in enumerate(episodes_ordered[:max_episodes]):
                if episode in df['episode'].values:
                    episode_data = df[df['episode'] == episode]
                    start_id = episode_data['start_pos_id'].iloc[0]
                    target_id = episode_data['target_pos_id'].iloc[0]
                    path_points = len(episode_data)
                    
                    # Get accessibility_score from summary
                    score = cleaned_summary[cleaned_summary['episode'] == episode]['accessibility_score'].iloc[0]
                    
                    # Check if this episode had duplicates
                    status = "Had duplicates" if episode in episodes_with_duplicates else "Unique"
                    
                    print(f"{i+1:4d} | {episode:7d} | {score:18.3f} | {start_id:8d} | {target_id:9d} | {path_points:11d} | {status}")
            
            if len(episodes_ordered) > max_episodes:
                print(f"... and {len(episodes_ordered) - max_episodes} more episodes")
                
        else:
            # Fallback to original method if no accessibility_score column
            episodes = sorted(df['episode'].unique())
            print(f"\nAvailable episodes (showing first {max_episodes}):")
            print("Episode | Start ID | Target ID | Path Points | Status")
            print("-" * 60)
            
            for i, episode in enumerate(episodes[:max_episodes]):
                episode_data = df[df['episode'] == episode]
                start_id = episode_data['start_pos_id'].iloc[0]
                target_id = episode_data['target_pos_id'].iloc[0]
                path_points = len(episode_data)
                
                # Check if this episode had duplicates
                status = "Had duplicates" if episode in episodes_with_duplicates else "Unique"
                
                print(f"{episode:7d} | {start_id:8d} | {target_id:9d} | {path_points:11d} | {status}")
            
            episodes_ordered = episodes
            
            if len(episodes) > max_episodes:
                print(f"... and {len(episodes) - max_episodes} more episodes")
        
        if episodes_with_duplicates:
            print(f"\nNote: {len(episodes_with_duplicates)} episodes had duplicate summary entries (kept highest accessibility_score)")
            
        return episodes_ordered
        
    except FileNotFoundError:
        print(f"Paths file not found: {paths_csv_path}")
        return []
    except Exception as e:
        print(f"Error: {e}")
        return []

# Example usage
if __name__ == "__main__":
    # Update these paths to your actual CSV file locations
    paths_csv = "test_1/successful_episode_paths.csv"
    summaries_csv = "test_1/successful_episode_summaries.csv"
    
    # Simple workflow: clean duplicates from summary, then visualize
    print("Cleaning duplicate entries from summary file (keeping episodes)...")
    episodes = list_available_episodes(paths_csv, summaries_csv)
    print("\n=== Episode Cleaning Complete ===")
    print(f"Total valid episodes found: {len(episodes)}")
    if episodes:
        # Visualize a specific episode (change this number)
        print("ICI")
        for i in range(len(episodes)):
            episode_to_plot = episodes[i]  # Plot the first available episode
            if episode_to_plot == 2184:
                print(f"\nVisualizing episode {episode_to_plot}...")
                visualize_episode_trajectory(paths_csv, episode_to_plot, summaries_csv)
    else:
        print("No valid episodes found after cleaning.")
        print("Make sure to run your Godot simulation first to generate the CSV files.")