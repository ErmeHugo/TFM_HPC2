import pandas as pd
i = 58597
i = 111325
i = 132253
i = 231731
i = 232676
i = 106018
"""
df = pd.read_csv("results/1/successful_episode_paths.csv",dtype ={'episode': int, "start_pos_id": int, "target_pos_id": int,
                                                               "start_x": float, "start_z": float, "target_x": float, "target_z": float,
                                                               "time_step": float, "path_x": float, "path_z": float, "speed": float,
                                                               "heading": float, "distance_to_target": float},nrows=250000)
print(df.head(5))
"""
df = pd.read_csv("results/1/successful_episode_summaries.csv")
print(df.head(5))

df = pd.read_csv("results/1/accessibility_metrics.csv")
print(df.head(5))

df = pd.read_csv("results/1/movement_data.csv")
print(df.head(5))