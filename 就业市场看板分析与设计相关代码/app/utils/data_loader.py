"""
使用带省份列的CSV文件，简化地图数据处理
"""

import pandas as pd
import os

class DataLoader:
    def __init__(self, csv_path):
        self.csv_path = csv_path
        self.df = None
        self.load_data()
    
    def load_data(self):
        """加载CSV数据 - 自动检测编码"""
        encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312', 'gb18030']
        
        for encoding in encodings:
            try:
                self.df = pd.read_csv(self.csv_path, encoding=encoding)
                print(f"成功加载 {len(self.df)} 条数据 (编码: {encoding})")
                return
            except UnicodeDecodeError:
                continue
            except Exception as e:
                print(f"加载数据失败: {e}")
                self.df = pd.DataFrame()
                return
        
        print(f"加载数据失败: 无法识别的编码格式")
        self.df = pd.DataFrame()
    
    def _parse_salary(self, salary_str):
        """解析薪资字符串"""
        try:
            if pd.isna(salary_str):
                return None
            salary_list = eval(salary_str) if isinstance(salary_str, str) else salary_str
            if isinstance(salary_list, list) and len(salary_list) == 2:
                return (salary_list[0] + salary_list[1]) / 2
        except:
            pass
        return None
    
    def get_basic_stats(self):
        """获取基础统计数据"""
        if self.df.empty:
            return {
                'total_jobs': 0,
                'total_companies': 0,
                'max_salary': 0,
                'avg_salary': 0,
                'job_types': 0,
                'total_cities': 0,
                'total_provinces': 0
            }
        
        # 解析薪资
        salaries = self.df['salary'].apply(self._parse_salary).dropna()
        
        return {
            'total_jobs': len(self.df),
            'total_companies': self.df['companyTitle'].nunique(),
            'max_salary': int(salaries.max()) if len(salaries) > 0 else 0,
            'avg_salary': int(salaries.mean()) if len(salaries) > 0 else 0,
            'job_types': self.df['title'].nunique(),
            'total_cities': self.df['address'].nunique(),
            'total_provinces': self.df['Province'].nunique()
        }
    
    def get_city_distribution(self):
        """获取城市分布数据"""
        if self.df.empty:
            return {'cities': [], 'counts': []}
        
        city_counts = self.df['address'].value_counts().head(10)
        return {
            'cities': city_counts.index.tolist(),
            'counts': city_counts.values.tolist()
        }
    
    def get_province_distribution(self):
        """获取省份分布数据"""
        if self.df.empty:
            return {'provinces': [], 'counts': []}
        
        province_counts = self.df['Province'].value_counts()
        return {
            'provinces': list(province_counts.index),
            'counts': [int(x) for x in province_counts.values]
        }
    
    def get_industry_stats(self):
        """获取行业统计数据"""
        if self.df.empty:
            return {'industries': [], 'counts': [], 'avg_salary': []}
        
        industry_data = []
        for industry in self.df['type'].value_counts().head(6).index:
            industry_df = self.df[self.df['type'] == industry]
            salaries = industry_df['salary'].apply(self._parse_salary).dropna()
            avg_salary = salaries.mean() if len(salaries) > 0 else 0
            
            industry_data.append({
                'industry': industry,
                'count': len(industry_df),
                'avg_salary': round(avg_salary, 0)
            })
        
        return {
            'industries': [d['industry'] for d in industry_data],
            'counts': [d['count'] for d in industry_data],
            'avg_salary': [d['avg_salary'] for d in industry_data]
        }
    
    def get_top_salary_jobs(self):
        """获取薪资Top10职位"""
        if self.df.empty:
            return []
        
        jobs_with_salary = []
        for _, row in self.df.iterrows():
            try:
                salary_list = eval(row['salary']) if isinstance(row['salary'], str) else row['salary']
                if isinstance(salary_list, list) and len(salary_list) == 2:
                    avg_salary = (salary_list[0] + salary_list[1]) / 2
                    jobs_with_salary.append({
                        'title': row['title'],
                        'company': row['companyTitle'],
                        'salary': avg_salary,
                        'salary_range': f"{salary_list[0]}-{salary_list[1]}"
                    })
            except:
                continue
        
        jobs_with_salary.sort(key=lambda x: x['salary'], reverse=True)
        return jobs_with_salary[:10]
    
    def get_practice_ratio(self):
        """获取实习/正式岗位占比"""
        if self.df.empty or 'practice' not in self.df.columns:
            return {'normal': 0, 'practice': 0}
        
        practice_counts = self.df['practice'].value_counts()
        total = len(self.df)
        normal = practice_counts.get(0, 0)
        practice = practice_counts.get(1, 0)
        
        return {
            'normal': round(normal / total * 100, 1) if total > 0 else 0,
            'practice': round(practice / total * 100, 1) if total > 0 else 0
        }
    
    def get_map_data(self):
        """获取地图数据 - 按省份统计"""
        if self.df.empty:
            return []
        
        # 按省份统计企业数量
        province_counts = self.df.groupby('Province')['companyTitle'].nunique()
        
        # 转换为 ECharts 需要的格式：{name: 省份名, value: 企业数量}
        map_data = []
        for province, count in province_counts.items():
            map_data.append({
                'name': province,
                'value': int(count)
            })
        
        return map_data
    
    # 行业大类别映射 - 基于companyNature
    INDUSTRY_CATEGORIES = {
        '互联网': ['互联网', '互联网金融', '电子商务', '计算机软件', 'IT服务', '智能硬件', 
                   '移动互联网', '社交网络', '新零售', '企业服务', '游戏', '通信', 
                   '运营商/增值服务', 'O2O', '生活服务（O2O）', '信息安全', '数据服务', '消费电子'],
        '金融': ['银行', '证券/期货', '投资/融资', '保险', '基金', '信托', '金融服务', '会计/审计'],
        '教育培训': ['培训/辅导机构', '教育培训', '教育', '学术/科研', '院校'],
        '医疗健康': ['医疗健康', '医疗器械', '生物/制药', '医疗服务', '保健', '医药', '化学/化工', '环保', '新能源'],
        '消费品': ['批发/零售', '食品/饮料/烟酒', '餐饮', '服装/纺织', '家具/家电', '化妆品', '快消品'],
        '房产家居': ['房地产开发经营', '装修装饰', '家居/家装', '建材', '物业/商业中心', '园林/园艺'],
        '制造业': ['机械/机电/重工', '汽车/摩托车', '原材料及加工/模具', '仪器仪表/工业自动化', '4S店/后市场'],
        '文娱体育': ['广播/影视', '旅游', '酒店/民宿', '娱乐/体育/休闲', '体育', '出版/印刷'],
        '专业服务': ['咨询', '法律', '人力资源服务', '翻译', '检测/认证', '商务服务', '广告营销', '广告/公关/会展'],
        '其他': []
    }
    
    def get_salary_distribution_by_industry(self, education=None, experience=None, industry_category=None):
        """获取薪资分布数据 - 按薪资区间统计各行业岗位数量
        
        Args:
            education: 学历筛选（可选）
            experience: 工作经验筛选（可选）
            industry_category: 行业大类别筛选（可选）
        
        Returns:
            dict: 包含薪资区间和各行业分布数据
        """
        if self.df.empty:
            return {
                'salary_ranges': [],
                'industries': [],
                'series_data': {},
                'all_education': [],
                'all_experience': [],
                'all_industry_categories': list(self.INDUSTRY_CATEGORIES.keys())
            }
        
        df = self.df.copy()
        
        # 应用筛选条件
        if education and education != '不限':
            df = df[df['educational'] == education]
        
        if experience and experience != '不限':
            df = df[df['workExperience'] == experience]
        
        # 应用行业大类别筛选 - 使用companyNature列
        if industry_category and industry_category != '不限' and industry_category in self.INDUSTRY_CATEGORIES:
            sub_industries = self.INDUSTRY_CATEGORIES[industry_category]
            df = df[df['companyNature'].isin(sub_industries)]
        
        # 获取所有可选的学历和经验（用于下拉框）
        all_education = sorted(df['educational'].dropna().unique().tolist()) if not df.empty else []
        all_experience = sorted(df['workExperience'].dropna().unique().tolist()) if not df.empty else []
        
        if df.empty:
            return {
                'salary_ranges': [],
                'industries': [],
                'series_data': {},
                'all_education': all_education,
                'all_experience': all_experience,
                'all_industry_categories': list(self.INDUSTRY_CATEGORIES.keys())
            }
        
        # 定义薪资区间
        salary_bins = [0, 5000, 10000, 15000, 20000, 25000, 30000, 40000, 50000, 100000]
        salary_labels = ['0-5k', '5k-10k', '10k-15k', '15k-20k', '20k-25k', '25k-30k', '30k-40k', '40k-50k', '50k+']
        
        # 解析每个岗位的薪资 - 使用companyNature作为行业字段
        job_data = []
        for _, row in df.iterrows():
            try:
                salary_list = eval(row['salary']) if isinstance(row['salary'], str) else row['salary']
                if isinstance(salary_list, list) and len(salary_list) == 2:
                    avg_salary = (salary_list[0] + salary_list[1]) / 2
                    industry = row.get('companyNature', '其他')
                    industry = industry if pd.notna(industry) else '其他'
                    job_data.append({
                        'industry': industry,
                        'avg_salary': avg_salary
                    })
            except:
                continue
        
        if not job_data:
            return {
                'salary_ranges': salary_labels,
                'industries': [],
                'series_data': {},
                'all_education': all_education,
                'all_experience': all_experience,
                'all_industry_categories': list(self.INDUSTRY_CATEGORIES.keys())
            }
        
        job_df = pd.DataFrame(job_data)
        
        # 获取所有行业（按岗位数量排序）
        all_industry_counts = job_df['industry'].value_counts()
        top_industries = all_industry_counts.index.tolist()
        
        # 按薪资区间统计每个行业的岗位数量
        series_data = {}
        for industry in top_industries:
            industry_jobs = job_df[job_df['industry'] == industry]
            counts = []
            for i in range(len(salary_bins) - 1):
                count = len(industry_jobs[(industry_jobs['avg_salary'] >= salary_bins[i]) & 
                                         (industry_jobs['avg_salary'] < salary_bins[i + 1])])
                counts.append(int(count))
            series_data[industry] = counts
        
        return {
            'salary_ranges': salary_labels,
            'industries': top_industries,
            'series_data': series_data,
            'all_education': all_education,
            'all_experience': all_experience,
            'all_industry_categories': list(self.INDUSTRY_CATEGORIES.keys())
        }
    
    def get_education_distribution(self, education=None):
        """获取学历分布数据
        
        Args:
            education: 学历筛选（可选）
        
        Returns:
            dict: 包含工作年限薪资涨幅和学历占比数据
        """
        if self.df.empty:
            return {
                'experience_salary_data': [],
                'education_ratio_data': [],
                'all_education': [],
                'all_experience': []
            }
        
        df = self.df.copy()
        
        # 获取所有可选的学历（用于下拉框）
        all_education = sorted(df['educational'].dropna().unique().tolist())
        all_experience = sorted(df['workExperience'].dropna().unique().tolist())
        
        # 解析薪资并准备数据
        job_data = []
        for _, row in df.iterrows():
            try:
                salary_list = eval(row['salary']) if isinstance(row['salary'], str) else row['salary']
                if isinstance(salary_list, list) and len(salary_list) == 2:
                    avg_salary = (salary_list[0] + salary_list[1]) / 2
                    job_data.append({
                        'educational': row.get('educational', '未知'),
                        'workExperience': row.get('workExperience', '未知'),
                        'avg_salary': avg_salary
                    })
            except:
                continue
        
        if not job_data:
            return {
                'experience_salary_data': [],
                'education_ratio_data': [],
                'all_education': all_education,
                'all_experience': all_experience
            }
        
        job_df = pd.DataFrame(job_data)
        
        # 1. 工作年限薪资涨幅数据（按工作经验分组统计）
        experience_stats = job_df.groupby('workExperience').agg({
            'avg_salary': 'mean',
            'educational': 'count'
        }).rename(columns={'educational': 'count'}).reset_index()
        
        # 按照经验排序
        exp_order = ['经验不限', '1年以内', '1-3年', '3-5年', '5-10年', '10年以上']
        experience_stats['order'] = experience_stats['workExperience'].apply(
            lambda x: exp_order.index(x) if x in exp_order else 999
        )
        experience_stats = experience_stats.sort_values('order')
        
        experience_salary_data = []
        for _, row in experience_stats.iterrows():
            experience_salary_data.append({
                'experience': row['workExperience'],
                'avg_salary': round(row['avg_salary'], 0),
                'count': int(row['count'])
            })
        
        # 2. 学历要求占比数据（按学历分组统计岗位数量）
        education_stats = job_df.groupby('educational').agg({
            'educational': 'count'
        }).rename(columns={'educational': 'count'}).reset_index()
        
        # 计算总岗位数用于计算百分比
        total_count = education_stats['count'].sum()
        
        # 按照学历排序
        edu_order = ['学历不限', '初中及以下', '高中', '中专/中技', '大专', '本科', '硕士', '博士']
        education_stats['order'] = education_stats['educational'].apply(
            lambda x: edu_order.index(x) if x in edu_order else 999
        )
        education_stats = education_stats.sort_values('order')
        
        education_ratio_data = []
        for _, row in education_stats.iterrows():
            count = int(row['count'])
            percent = round(count / total_count * 100, 1) if total_count > 0 else 0
            education_ratio_data.append({
                'education': row['educational'],
                'count': count,
                'percent': percent
            })
        
        return {
            'experience_salary_data': experience_salary_data,
            'education_ratio_data': education_ratio_data,
            'all_education': all_education,
            'all_experience': all_experience
        }
    
    def get_education_distribution_filtered(self, education=None):
        """获取筛选后的学历分布数据
        
        左侧图表使用筛选后的数据，右侧图表使用原始未筛选数据
        
        Args:
            education: 学历筛选（可选）
        
        Returns:
            dict: 包含筛选后的工作年限薪资涨幅和未筛选的学历占比数据
        """
        if self.df.empty:
            return {
                'experience_salary_data': [],
                'education_ratio_data': [],
                'all_education': [],
                'all_experience': []
            }
        
        # ========== 左侧图表数据（筛选后）==========
        df = self.df.copy()
        
        # 应用学历筛选
        if education and education != '不限':
            df = df[df['educational'] == education]
        
        # 获取所有可选的学历（用于下拉框）- 从原始数据获取
        all_education = sorted(self.df['educational'].dropna().unique().tolist())
        all_experience = sorted(self.df['workExperience'].dropna().unique().tolist())
        
        if df.empty:
            return {
                'experience_salary_data': [],
                'education_ratio_data': self._get_education_ratio_raw(),
                'all_education': all_education,
                'all_experience': all_experience
            }
        
        # 解析薪资并准备筛选后的数据
        job_data = []
        for _, row in df.iterrows():
            try:
                salary_list = eval(row['salary']) if isinstance(row['salary'], str) else row['salary']
                if isinstance(salary_list, list) and len(salary_list) == 2:
                    avg_salary = (salary_list[0] + salary_list[1]) / 2
                    job_data.append({
                        'educational': row.get('educational', '未知'),
                        'workExperience': row.get('workExperience', '未知'),
                        'avg_salary': avg_salary
                    })
            except:
                continue
        
        if not job_data:
            return {
                'experience_salary_data': [],
                'education_ratio_data': self._get_education_ratio_raw(),
                'all_education': all_education,
                'all_experience': all_experience
            }
        
        job_df = pd.DataFrame(job_data)
        
        # 1. 工作年限薪资涨幅数据（筛选后）
        experience_stats = job_df.groupby('workExperience').agg({
            'avg_salary': 'mean',
            'workExperience': 'count'
        }).rename(columns={'workExperience': 'count'}).reset_index()
        
        exp_order = ['经验不限', '1年以内', '1-3年', '3-5年', '5-10年', '10年以上']
        experience_stats['order'] = experience_stats['workExperience'].apply(
            lambda x: exp_order.index(x) if x in exp_order else 999
        )
        experience_stats = experience_stats.sort_values('order')
        
        experience_salary_data = []
        for _, row in experience_stats.iterrows():
            experience_salary_data.append({
                'experience': row['workExperience'],
                'avg_salary': round(row['avg_salary'], 0),
                'count': int(row['count'])
            })
        
        # 2. 学历要求占比数据（未筛选的原始数据）
        education_ratio_data = self._get_education_ratio_raw()
        
        return {
            'experience_salary_data': experience_salary_data,
            'education_ratio_data': education_ratio_data,
            'all_education': all_education,
            'all_experience': all_experience
        }
    
    def _get_education_ratio_raw(self):
        """获取未筛选的学历要求占比数据（内部方法）"""
        if self.df.empty:
            return []
        
        job_data = []
        for _, row in self.df.iterrows():
            try:
                educational = row['educational'] if 'educational' in row.index else None
                if pd.isna(educational):
                    continue
                job_data.append({
                    'educational': educational
                })
            except:
                continue
        
        if not job_data:
            return []
        
        job_df = pd.DataFrame(job_data)
        
        # 按学历分组统计
        education_stats = job_df.groupby('educational').agg({
            'educational': 'count'
        }).rename(columns={'educational': 'count'}).reset_index()
        
        total_count = education_stats['count'].sum()
        
        edu_order = ['学历不限', '初中及以下', '高中', '中专/中技', '大专', '本科', '硕士', '博士']
        education_stats['order'] = education_stats['educational'].apply(
            lambda x: edu_order.index(x) if x in edu_order else 999
        )
        education_stats = education_stats.sort_values('order')
        
        education_ratio_data = []
        for _, row in education_stats.iterrows():
            count = int(row['count'])
            percent = round(count / total_count * 100, 1) if total_count > 0 else 0
            education_ratio_data.append({
                'education': row['educational'],
                'count': count,
                'percent': percent
            })
        
        return education_ratio_data
    
    def get_all_provinces(self):
        """获取所有省份列表"""
        if self.df.empty:
            return []
        
        provinces = self.df['Province'].dropna().unique().tolist()
        return sorted(provinces)
    
    def get_all_cities(self):
        """获取所有城市列表"""
        if self.df.empty:
            return []
        
        cities = self.df['address'].dropna().unique().tolist()
        return sorted(cities)
    
    def get_city_salary_distribution(self, city):
        """获取指定城市的薪资分布数据
        
        Args:
            city: 城市名称
        
        Returns:
            dict: 包含薪资区间和公司数量
        """
        if self.df.empty:
            return {'salary_ranges': [], 'counts': []}
        
        # 筛选该城市的数据
        city_df = self.df[self.df['address'] == city]
        
        if city_df.empty:
            return {'salary_ranges': [], 'counts': []}
        
        # 定义薪资区间
        salary_bins = [0, 5000, 8000, 10000, 12000, 15000, 20000, 25000, 30000, 50000]
        salary_labels = ['0-5k', '5k-8k', '8k-10k', '10k-12k', '12k-15k', '15k-20k', '20k-25k', '25k-30k', '30k+']
        
        # 统计每个薪资区间的公司数量
        counts = []
        for i in range(len(salary_bins) - 1):
            count = 0
            for _, row in city_df.iterrows():
                try:
                    salary_list = eval(row['salary']) if isinstance(row['salary'], str) else row['salary']
                    if isinstance(salary_list, list) and len(salary_list) == 2:
                        avg_salary = (salary_list[0] + salary_list[1]) / 2
                        if salary_bins[i] <= avg_salary < salary_bins[i + 1]:
                            count += 1
                except:
                    continue
            counts.append(count)
        
        return {
            'salary_ranges': salary_labels,
            'counts': counts
        }
    
    def get_city_company_scale(self, city):
        """获取指定城市的公司规模分布
        
        Args:
            city: 城市名称
        
        Returns:
            list: 公司规模数据 [{name, value}]
        """
        if self.df.empty:
            return []
        
        # 筛选该城市的数据
        city_df = self.df[self.df['address'] == city]
        
        if city_df.empty:
            return []
        
        # 定义公司规模标签映射
        scale_mapping = {
            '[0, 20]': '0-20人',
            '[20, 99]': '20-99人',
            '[100, 499]': '100-499人',
            '[500, 999]': '500-999人',
            '[1000, 9999]': '1000-9999人',
            '[10000, 99999]': '10000人以上'
        }
        
        # 统计各规模公司数量
        scale_counts = {}
        for _, row in city_df.iterrows():
            try:
                scale_str = str(row['companyPeople'])
                if scale_str in scale_mapping:
                    scale_name = scale_mapping[scale_str]
                    scale_counts[scale_name] = scale_counts.get(scale_name, 0) + 1
            except:
                continue
        
        # 按固定顺序输出
        order = ['0-20人', '20-99人', '100-499人', '500-999人', '1000-9999人', '10000人以上']
        result = []
        for scale in order:
            if scale in scale_counts:
                result.append({'name': scale, 'value': scale_counts[scale]})
        
        return result
    
    def get_city_education_distribution(self, city):
        """获取指定城市的学历要求分布
        
        Args:
            city: 城市名称
        
        Returns:
            list: 学历分布数据 [{name, value}]
        """
        if self.df.empty:
            return []
        
        # 筛选该城市的数据
        city_df = self.df[self.df['address'] == city]
        
        if city_df.empty:
            return []
        
        # 统计各学历要求数量
        edu_counts = city_df['educational'].value_counts().reset_index()
        edu_counts.columns = ['name', 'value']
        
        # 按学历排序
        edu_order = ['学历不限', '初中及以下', '高中', '中专/中技', '大专', '本科', '硕士', '博士']
        edu_counts['order'] = edu_counts['name'].apply(
            lambda x: edu_order.index(x) if x in edu_order else 999
        )
        edu_counts = edu_counts.sort_values('order')
        
        return edu_counts.to_dict('records')
    
    def get_province_salary_distribution(self, province):
        """获取指定省份的薪资分布数据
        
        Args:
            province: 省份名称
        
        Returns:
            dict: 包含薪资区间和公司数量
        """
        if self.df.empty:
            return {'salary_ranges': [], 'counts': []}
        
        # 筛选该省份的数据
        province_df = self.df[self.df['Province'] == province]
        
        if province_df.empty:
            return {'salary_ranges': [], 'counts': []}
        
        # 定义薪资区间
        salary_bins = [0, 5000, 8000, 10000, 12000, 15000, 20000, 25000, 30000, 50000]
        salary_labels = ['0-5k', '5k-8k', '8k-10k', '10k-12k', '12k-15k', '15k-20k', '20k-25k', '25k-30k', '30k+']
        
        # 统计每个薪资区间的公司数量
        counts = []
        for i in range(len(salary_bins) - 1):
            count = 0
            for _, row in province_df.iterrows():
                try:
                    salary_list = eval(row['salary']) if isinstance(row['salary'], str) else row['salary']
                    if isinstance(salary_list, list) and len(salary_list) == 2:
                        avg_salary = (salary_list[0] + salary_list[1]) / 2
                        if salary_bins[i] <= avg_salary < salary_bins[i + 1]:
                            count += 1
                except:
                    continue
            counts.append(count)
        
        return {
            'salary_ranges': salary_labels,
            'counts': counts
        }
    
    def get_province_company_scale(self, province):
        """获取指定省份的公司规模分布
        
        Args:
            province: 省份名称
        
        Returns:
            list: 公司规模数据 [{name, value}]
        """
        if self.df.empty:
            return []
        
        # 筛选该省份的数据
        province_df = self.df[self.df['Province'] == province]
        
        if province_df.empty:
            return []
        
        # 定义公司规模标签映射
        scale_mapping = {
            '[0, 20]': '0-20人',
            '[20, 99]': '20-99人',
            '[100, 499]': '100-499人',
            '[500, 999]': '500-999人',
            '[1000, 9999]': '1000-9999人',
            '[10000, 99999]': '10000人以上'
        }
        
        # 统计各规模公司数量
        scale_counts = {}
        for _, row in province_df.iterrows():
            try:
                scale_str = str(row['companyPeople'])
                if scale_str in scale_mapping:
                    scale_name = scale_mapping[scale_str]
                    scale_counts[scale_name] = scale_counts.get(scale_name, 0) + 1
            except:
                continue
        
        # 按固定顺序输出
        order = ['0-20人', '20-99人', '100-499人', '500-999人', '1000-9999人', '10000人以上']
        result = []
        for scale in order:
            if scale in scale_counts:
                result.append({'name': scale, 'value': scale_counts[scale]})
        
        return result
    
    def get_province_education_distribution(self, province):
        """获取指定省份的学历要求分布
        
        Args:
            province: 省份名称
        
        Returns:
            list: 学历分布数据 [{name, value}]
        """
        if self.df.empty:
            return []
        
        # 筛选该省份的数据
        province_df = self.df[self.df['Province'] == province]
        
        if province_df.empty:
            return []
        
        # 统计各学历要求数量
        edu_counts = province_df['educational'].value_counts().reset_index()
        edu_counts.columns = ['name', 'value']
        
        # 按学历排序
        edu_order = ['学历不限', '初中及以下', '高中', '中专/中技', '大专', '本科', '硕士', '博士']
        edu_counts['order'] = edu_counts['name'].apply(
            lambda x: edu_order.index(x) if x in edu_order else 999
        )
        edu_counts = edu_counts.sort_values('order')
        
        return edu_counts.to_dict('records')


# 全局数据加载器实例
data_loader = None

def init_data_loader(csv_path=None):
    """初始化数据加载器"""
    global data_loader
    
    if csv_path is None:
        # 默认路径：使用带省份列的新文件
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        csv_path = os.path.join(project_root, 'data', 'JobListData_with_province.csv')
    
    data_loader = DataLoader(csv_path)
    return data_loader

def get_data_loader():
    """获取数据加载器实例"""
    return data_loader
