import pandas as pd

df = pd.read_csv("sb3/successful_episode_summaries.csv")
df2 = pd.read_csv("rllib/successful_episode_summaries.csv")

print("Number of successful episode for sb3 :", len(df))
print("Number of successful episode for rllib :", len(df2))
