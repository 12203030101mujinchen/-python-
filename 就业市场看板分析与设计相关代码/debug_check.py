import pandas as pd
df = pd.read_csv('data/JobListData_with_province.csv', encoding='utf-8-sig')
df['publish_time'] = pd.to_datetime(df['publish_time'], errors='coerce')
df = df.dropna(subset=['publish_time'])

# 检查互联网岗位月度数据
job_df = df[df['type'] == '互联网'].copy()
job_df['month'] = job_df['publish_time'].dt.to_period('M')
monthly = job_df.groupby('month').size()

# 确保连续
all_months = pd.period_range(start=monthly.index.min(), end=monthly.index.max(), freq='M')
monthly = monthly.reindex(all_months, fill_value=0)

with open('debug_info.txt', 'w') as f:
    f.write('互联网岗位月度数据:\n')
    f.write(str(monthly) + '\n\n')
    f.write(f'总共月份数: {len(monthly)}\n')
    f.write(f'最近3个月均值: {monthly.tail(3).mean():.2f}\n')
    f.write(f'历史均值: {monthly.mean():.2f}\n')
    f.write(f'最后一个月值: {monthly.iloc[-1]}\n')
    f.write(f'倒数第二个月值: {monthly.iloc[-2]}\n')

print("Debug info saved to debug_info.txt")
