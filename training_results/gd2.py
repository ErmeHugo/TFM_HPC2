import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

def get_invalid_episodes_from_summaries(summary_csv_path):
    """Get list of invalid episodes from summary file"""
    try:
        df_summary = pd.read_csv(summary_csv_path)
        episode_counts = df_summary['episode'].value_counts()
        invalid_episodes = episode_counts[episode_counts > 1].index.tolist()
        print(f"Found {len(invalid_episodes)} invalid episodes")
        return invalid_episodes
    except:
        return []

def filter_episodes_by_summary(df_paths, invalid_episodes):
    """Remove invalid episodes from path data"""
    if not invalid_episodes:
        return df_paths
    return df_paths[~df_paths['episode'].isin(invalid_episodes)]

def detect_struggling_zones(episode_data, speed_threshold_percentile=25, min_duration=2.0):
    """
    Simple struggling zones detection based on low speed areas
    
    Args:
        episode_data: Episode DataFrame with speed and position data
        speed_threshold_percentile: Speed percentile below which is considered struggling (default: 25)
        min_duration: Minimum duration in seconds to count as struggle zone
    
    Returns:
        dict: Struggle zones information
    """
    if episode_data.empty:
        return {"zones": [], "total_struggle_time": 0, "struggle_percentage": 0}
    
    speeds = episode_data['speed'].values
    times = episode_data['time_step'].values
    
    # Find speed threshold (25th percentile by default)
    speed_threshold = np.percentile(speeds, speed_threshold_percentile)
    
    # Find periods of low speed
    low_speed_mask = speeds <= speed_threshold
    struggle_zones = []
    
    # Group consecutive low-speed points
    in_struggle = False
    start_idx = 0
    
    for i, is_slow in enumerate(low_speed_mask):
        if is_slow and not in_struggle:
            in_struggle = True
            start_idx = i
        elif not is_slow and in_struggle:
            duration = times[i-1] - times[start_idx]
            if duration >= min_duration:
                struggle_zones.append({
                    'start_time': times[start_idx],
                    'end_time': times[i-1],
                    'duration': duration,
                    'center_x': np.mean(episode_data.iloc[start_idx:i]['path_x']),
                    'center_z': np.mean(episode_data.iloc[start_idx:i]['path_z']),
                    'avg_speed': np.mean(speeds[start_idx:i]),
                    'start_idx': start_idx,
                    'end_idx': i-1
                })
            in_struggle = False
    
    # Handle case where episode ends in struggle
    if in_struggle:
        duration = times[-1] - times[start_idx]
        if duration >= min_duration:
            struggle_zones.append({
                'start_time': times[start_idx],
                'end_time': times[-1],
                'duration': duration,
                'center_x': np.mean(episode_data.iloc[start_idx:]['path_x']),
                'center_z': np.mean(episode_data.iloc[start_idx:]['path_z']),
                'avg_speed': np.mean(speeds[start_idx:]),
                'start_idx': start_idx,
                'end_idx': len(speeds)-1
            })
    
    total_struggle_time = sum(zone['duration'] for zone in struggle_zones)
    total_time = times[-1] - times[0]
    struggle_percentage = (total_struggle_time / total_time * 100) if total_time > 0 else 0
    
    return {
        'speed_threshold': speed_threshold,
        'zones': struggle_zones,
        'total_struggle_time': total_struggle_time,
        'struggle_percentage': struggle_percentage
    }

def visualize_episode_with_struggles(paths_csv_path, episode_number, summary_csv_path):
    """
    Visualize wheelchair trajectory with struggling zones highlighted
    """
    try:
        # Load and filter data
        invalid_episodes = get_invalid_episodes_from_summaries(summary_csv_path)
        df = pd.read_csv(paths_csv_path)
        df = filter_episodes_by_summary(df, invalid_episodes)
        episode_data = df[df['episode'] == episode_number]
        
        if episode_data.empty:
            print(f"Episode {episode_number} not found")
            return
        
        # Detect struggling zones
        struggle_analysis = detect_struggling_zones(episode_data)
        
        # Extract data
        x_path = episode_data['path_x'].values
        z_path = episode_data['path_z'].values
        speeds = episode_data['speed'].values
        times = episode_data['time_step'].values
        
        start_x = episode_data['start_x'].iloc[0]
        start_z = episode_data['start_z'].iloc[0]
        target_x = episode_data['target_x'].iloc[0]
        target_z = episode_data['target_z'].iloc[0]
        
        # Create plots
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # Plot 1: Trajectory with struggle zones
        scatter = ax1.scatter(x_path, z_path, c=speeds, cmap='viridis', s=30, alpha=0.7)
        ax1.plot(x_path, z_path, 'gray', alpha=0.5, linewidth=1, linestyle='--')
        
        # Highlight struggle zones in red
        for i, zone in enumerate(struggle_analysis['zones']):
            start_idx, end_idx = zone['start_idx'], zone['end_idx']
            struggle_x = x_path[start_idx:end_idx+1]
            struggle_z = z_path[start_idx:end_idx+1]
            ax1.scatter(struggle_x, struggle_z, c='red', s=80, alpha=0.8, 
                       marker='x', linewidth=2, label='Struggle Zone' if i == 0 else "")
            
            # Add zone label
            ax1.annotate(f'Zone {i+1}\n{zone["duration"]:.1f}s', 
                        (zone['center_x'], zone['center_z']), 
                        xytext=(10, 10), textcoords='offset points',
                        bbox=dict(boxstyle='round', facecolor='red', alpha=0.7),
                        fontsize=8, color='white')
        
        # Mark start and target
        ax1.scatter(start_x, start_z, c='green', s=200, marker='o', 
                   edgecolors='black', linewidth=2, label='Start', zorder=5)
        ax1.scatter(target_x, target_z, c='red', s=200, marker='*', 
                   edgecolors='black', linewidth=2, label='Target', zorder=5)
        
        plt.colorbar(scatter, ax=ax1, label='Speed (m/s)')
        ax1.set_xlabel('X Position (m)')
        ax1.set_ylabel('Z Position (m)')
        ax1.set_title(f'Episode {episode_number}: Trajectory with Struggle Zones')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        ax1.set_aspect('equal')
        
        # Plot 2: Speed over time
        ax2.plot(times, speeds, 'b-', linewidth=2, alpha=0.7)
        ax2.axhline(y=struggle_analysis['speed_threshold'], color='red', 
                   linestyle='--', alpha=0.7, label=f'Struggle Threshold: {struggle_analysis["speed_threshold"]:.2f} m/s')
        
        # Highlight struggle periods
        for zone in struggle_analysis['zones']:
            ax2.axvspan(zone['start_time'], zone['end_time'], alpha=0.3, color='red')
        
        ax2.set_xlabel('Time (seconds)')
        ax2.set_ylabel('Speed (m/s)')
        ax2.set_title('Speed Profile with Struggle Zones')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        
        plt.tight_layout()
        plt.show()
        
        # Print summary
        print(f"\n=== Episode {episode_number} Struggle Analysis ===")
        print(f"Speed threshold: {struggle_analysis['speed_threshold']:.2f} m/s")
        print(f"Struggle time: {struggle_analysis['total_struggle_time']:.1f}s ({struggle_analysis['struggle_percentage']:.1f}%)")
        print(f"Number of struggle zones: {len(struggle_analysis['zones'])}")
        
        for i, zone in enumerate(struggle_analysis['zones']):
            print(f"  Zone {i+1}: {zone['duration']:.1f}s at ({zone['center_x']:.1f}, {zone['center_z']:.1f})")
        
        return struggle_analysis
        
    except Exception as e:
        print(f"Error: {e}")

def analyze_multiple_episodes(paths_csv_path, summary_csv_path, max_episodes=20):
    """
    Analyze struggle patterns across multiple episodes
    """
    try:
        # Load data
        invalid_episodes = get_invalid_episodes_from_summaries(summary_csv_path)
        df = pd.read_csv(paths_csv_path)
        df = filter_episodes_by_summary(df, invalid_episodes)
        episodes = sorted(df['episode'].unique())[:max_episodes]
        
        all_zones = []
        episode_stats = []
        
        print(f"Analyzing {len(episodes)} episodes...")
        
        for episode in episodes:
            episode_data = df[df['episode'] == episode]
            if episode_data.empty:
                continue
            
            struggle_analysis = detect_struggling_zones(episode_data)
            
            # Collect episode stats
            episode_stats.append({
                'episode': episode,
                'struggle_percentage': struggle_analysis['struggle_percentage'],
                'num_zones': len(struggle_analysis['zones']),
                'total_struggle_time': struggle_analysis['total_struggle_time']
            })
            
            # Collect all zones
            for zone in struggle_analysis['zones']:
                zone['episode'] = episode
                all_zones.append(zone)
        
        # Create summary plots
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        
        # Plot 1: Struggle percentage distribution
        struggle_percentages = [stat['struggle_percentage'] for stat in episode_stats]
        axes[0].hist(struggle_percentages, bins=15, alpha=0.7, color='orange')
        axes[0].set_xlabel('Struggle Percentage (%)')
        axes[0].set_ylabel('Number of Episodes')
        axes[0].set_title('Struggle Distribution')
        axes[0].grid(True, alpha=0.3)
        
        # Plot 2: Number of struggle zones per episode
        num_zones = [stat['num_zones'] for stat in episode_stats]
        axes[1].hist(num_zones, bins=range(max(num_zones)+2), alpha=0.7, color='skyblue')
        axes[1].set_xlabel('Number of Struggle Zones')
        axes[1].set_ylabel('Number of Episodes')
        axes[1].set_title('Zones per Episode')
        axes[1].grid(True, alpha=0.3)
        
        # Plot 3: Spatial distribution of struggle zones
        if all_zones:
            x_coords = [zone['center_x'] for zone in all_zones]
            z_coords = [zone['center_z'] for zone in all_zones]
            durations = [zone['duration'] for zone in all_zones]
            
            scatter = axes[2].scatter(x_coords, z_coords, c=durations, s=50, alpha=0.6, cmap='Reds')
            axes[2].set_xlabel('X Position (m)')
            axes[2].set_ylabel('Z Position (m)')
            axes[2].set_title('Struggle Zones Locations')
            axes[2].grid(True, alpha=0.3)
            axes[2].set_aspect('equal')
            plt.colorbar(scatter, ax=axes[2], label='Duration (s)')
        
        plt.tight_layout()
        plt.show()
        
        # Print summary
        avg_struggle = np.mean(struggle_percentages)
        episodes_with_struggles = sum(1 for p in struggle_percentages if p > 0)
        
        print(f"\n=== Multi-Episode Analysis Summary ===")
        print(f"Episodes analyzed: {len(episodes)}")
        print(f"Average struggle percentage: {avg_struggle:.1f}%")
        print(f"Episodes with struggles: {episodes_with_struggles}/{len(episodes)} ({episodes_with_struggles/len(episodes)*100:.1f}%)")
        print(f"Total struggle zones found: {len(all_zones)}")
        
        if all_zones:
            avg_duration = np.mean([zone['duration'] for zone in all_zones])
            print(f"Average zone duration: {avg_duration:.1f}s")
        
        return episode_stats, all_zones
        
    except Exception as e:
        print(f"Error: {e}")

def list_available_episodes(paths_csv_path, summary_csv_path, max_episodes=10):
    """List available episodes"""
    try:
        invalid_episodes = get_invalid_episodes_from_summaries(summary_csv_path)
        df = pd.read_csv(paths_csv_path)
        df = filter_episodes_by_summary(df, invalid_episodes)
        episodes = sorted(df['episode'].unique())
        
        print(f"\nAvailable episodes (showing first {max_episodes}):")
        for episode in episodes[:max_episodes]:
            episode_data = df[df['episode'] == episode]
            print(f"Episode {episode}: {len(episode_data)} path points")
        
        if len(episodes) > max_episodes:
            print(f"... and {len(episodes) - max_episodes} more episodes")
        
        return episodes
    except:
        return []

# Example usage
if __name__ == "__main__":
    paths_csv = "test_1/successful_episode_paths.csv"
    summaries_csv = "test_1/successful_episode_summaries.csv"
    
    print("=== Wheelchair Struggling Zones Analysis ===")
    
    # List episodes
    episodes = list_available_episodes(paths_csv, summaries_csv)
    
    if episodes:
        # Analyze single episode
        print(f"\nAnalyzing episode {episodes[200]}...")
        visualize_episode_with_struggles(paths_csv, episodes[200], summaries_csv)
        
        # Analyze multiple episodes
        print(f"\nAnalyzing multiple episodes...")
        analyze_multiple_episodes(paths_csv, summaries_csv)
    else:
        print("No episodes found. Run Godot simulation first.")