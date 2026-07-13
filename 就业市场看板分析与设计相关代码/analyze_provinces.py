import pandas as pd
import sys
sys.path.insert(0, 'data')
from process_city_mapping import CITY_TO_PROVINCE

# 读取就业数据
df = pd.read_csv('data/employment-data.csv')
print(f'总数据量: {len(df)}')
print(f'\n所有城市:')
print(df['工作城市'].unique())
print(f'\n城市数量: {df["工作城市"].nunique()}')

# 统计各省份
df['省份'] = df['工作城市'].map(CITY_TO_PROVINCE)
print(f'\n各省份数据统计:')
province_counts = df['省份'].value_counts()
print(province_counts)

# 找出未匹配的
unmatched = df[df['省份'].isna()]['工作城市'].unique()
if len(unmatched) > 0:
    print(f'\n未匹配到省份的城市 ({len(unmatched)} 个):')
    print(unmatched)
