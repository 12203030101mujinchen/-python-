import pandas as pd

# 读取数据
encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312', 'gb18030']
df = None
for encoding in encodings:
    try:
        df = pd.read_csv('data/JobListData_with_province.csv', encoding=encoding)
        break
    except:
        continue

# 解析薪资
def parse_salary(salary_str):
    try:
        if pd.isna(salary_str):
            return None
        salary_list = eval(salary_str) if isinstance(salary_str, str) else salary_str
        if isinstance(salary_list, list) and len(salary_list) == 2:
            return (salary_list[0] + salary_list[1]) / 2
    except:
        pass
    return None

df['avg_salary'] = df['salary'].apply(parse_salary)
df = df.dropna(subset=['avg_salary'])
df = df[(df['avg_salary'] >= 1000) & (df['avg_salary'] <= 50000)]

print("=" * 60)
print("各学历的平均薪资统计：")
print("=" * 60)
edu_stats = df.groupby('educational')['avg_salary'].agg(['mean', 'min', 'max', 'count']).sort_values('mean', ascending=False)
print(edu_stats)

print("\n" + "=" * 60)
print("各工作经验的平均薪资统计：")
print("=" * 60)
exp_stats = df.groupby('workExperience')['avg_salary'].agg(['mean', 'min', 'max', 'count']).sort_values('mean', ascending=False)
print(exp_stats)

print("\n" + "=" * 60)
print("各省份的平均薪资统计：")
print("=" * 60)
province_stats = df.groupby('Province')['avg_salary'].agg(['mean', 'min', 'max', 'count']).sort_values('mean', ascending=False)
print(province_stats.head(20))

print("\n" + "=" * 60)
print("本科 + 不同经验的薪资统计：")
print("=" * 60)
benke = df[df['educational'] == '本科']
print(benke.groupby('workExperience')['avg_salary'].agg(['mean', 'count']).sort_values('mean', ascending=False))
