"""
就业数据加载器
"""

import pandas as pd
import os
import sys

# 导入城市到省份映射
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
try:
    from data.process_city_mapping import CITY_TO_PROVINCE, get_province
except ImportError:
    # 如果导入失败，定义简单的映射
    CITY_TO_PROVINCE = {}
    def get_province(city):
        return city if city else '未知'

class EmploymentDataLoader:
    def __init__(self, csv_path=None):
        if csv_path is None:
            csv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'employment-data.csv')
        self.csv_path = csv_path
        self.df = None
        self.load_data()
    
    def load_data(self):
        """加载CSV数据"""
        encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312', 'gb18030']
        
        for encoding in encodings:
            try:
                self.df = pd.read_csv(self.csv_path, encoding=encoding)
                print(f"成功加载就业数据 {len(self.df)} 条 (编码: {encoding})")
                return
            except UnicodeDecodeError:
                continue
            except Exception as e:
                print(f"加载就业数据失败: {e}")
                self.df = pd.DataFrame()
                return
        
        print(f"加载就业数据失败: 无法识别的编码格式")
        self.df = pd.DataFrame()
    
    def get_industry_distribution(self):
        """获取行业分布数据（玫瑰图）"""
        if self.df.empty:
            return []
        
        # 统计各行业人数
        industry_counts = self.df['就业行业'].value_counts().reset_index()
        industry_counts.columns = ['name', 'value']
        
        # 转换为列表
        return industry_counts.to_dict('records')
    
    def get_education_distribution(self):
        """获取学历分布数据（环形图）"""
        if self.df.empty:
            return []
        
        # 统计各学历人数
        edu_counts = self.df['学历'].value_counts().reset_index()
        edu_counts.columns = ['name', 'value']
        
        # 计算百分比
        total = edu_counts['value'].sum()
        edu_counts['percent'] = (edu_counts['value'] / total * 100).round(1)
        
        return edu_counts.to_dict('records')
    
    def get_employment_direction(self):
        """获取毕业去向分布数据（环形图）"""
        if self.df.empty:
            return []
        
        # 统计各毕业去向人数
        direction_counts = self.df['毕业去向'].value_counts().reset_index()
        direction_counts.columns = ['name', 'value']
        
        # 计算百分比
        total = direction_counts['value'].sum()
        direction_counts['percent'] = (direction_counts['value'] / total * 100).round(1)
        
        return direction_counts.to_dict('records')
    
    def get_industry_salary(self):
        """获取各行业平均薪资"""
        if self.df.empty:
            return []
        
        # 按行业分组计算平均薪资
        industry_salary = self.df.groupby('就业行业').agg({
            '期望薪资': 'mean',
            'ID': 'count'
        }).reset_index()
        industry_salary.columns = ['industry', 'avg_salary', 'count']
        industry_salary = industry_salary.sort_values('avg_salary', ascending=False)
        
        return industry_salary.to_dict('records')
    
    def get_basic_stats(self):
        """获取基础统计"""
        if self.df.empty:
            return {
                'total': 0,
                'industries': 0,
                'educations': 0,
                'avg_salary': 0
            }
        
        return {
            'total': len(self.df),
            'industries': self.df['就业行业'].nunique(),
            'educations': self.df['学历'].nunique(),
            'avg_salary': round(self.df['期望薪资'].mean(), 0)
        }
    
    def get_industry_salary_for_chart(self):
        """获取各行业薪资分布（使用网络参考资料数据）"""
        # 根据网络参考资料，各行业最高薪资减去30%
        # 政府机关最低4000，最高10000；其他行业最低薪资不能超过政府机关
        # 排序：按薪资综合水平（政府机关排第4）
        industry_salary_data = [
            {'industry': '互联网', 'low_salary': 4000, 'high_salary': 59500},
            {'industry': '银行', 'low_salary': 4000, 'high_salary': 47600},
            {'industry': '建筑', 'low_salary': 3500, 'high_salary': 36400},
            {'industry': '政府机关', 'low_salary': 4000, 'high_salary': 10000},
            {'industry': '医疗', 'low_salary': 3800, 'high_salary': 31500},
            {'industry': '制造业', 'low_salary': 3000, 'high_salary': 29400},
            {'industry': '教育', 'low_salary': 3200, 'high_salary': 26600},
            {'industry': '文化传媒', 'low_salary': 2800, 'high_salary': 24500},
        ]
        
        # 获取每个行业的就业人数
        if not self.df.empty:
            counts = self.df.groupby('就业行业').size().to_dict()
            for item in industry_salary_data:
                item['count'] = counts.get(item['industry'], 0)
        else:
            for item in industry_salary_data:
                item['count'] = 0
        
        return industry_salary_data
    
    def get_salary_distribution(self, province=None):
        """获取就业薪资分布数据
        
        Args:
            province: 省份名称（可选），如果指定则筛选该省份的数据
        
        Returns:
            dict: 包含薪资区间和就业人数
        """
        if self.df.empty:
            return {'salary_ranges': [], 'counts': []}
        
        df = self.df.copy()
        
        # 如果指定了省份，先筛选该省份的数据
        if province:
            # 添加省份列
            df['省份'] = df['工作城市'].apply(get_province)
            # 筛选该省份的数据
            df = df[df['省份'] == province]
            
            # 如果筛选后为空，返回空数据
            if df.empty:
                return {'salary_ranges': [], 'counts': []}
        
        # 定义薪资区间
        salary_bins = [0, 5000, 8000, 10000, 12000, 15000, 20000, 30000]
        salary_labels = ['0-5k', '5k-8k', '8k-10k', '10k-12k', '12k-15k', '15k-20k', '20k+']
        
        # 统计每个薪资区间的就业人数
        counts = []
        for i in range(len(salary_bins) - 1):
            count = len(df[(df['期望薪资'] >= salary_bins[i]) & 
                                (df['期望薪资'] < salary_bins[i + 1])])
            counts.append(int(count))
        
        return {
            'salary_ranges': salary_labels,
            'counts': counts
        }


# 全局单例
_employment_loader = None

def get_employment_loader():
    """获取就业数据加载器单例"""
    global _employment_loader
    if _employment_loader is None:
        _employment_loader = EmploymentDataLoader()
    return _employment_loader
