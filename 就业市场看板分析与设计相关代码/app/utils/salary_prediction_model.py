"""
薪资预测模型
使用One-Hot编码 + KNN回归算法预测岗位薪资
6个特征：省份、岗位类型、学历、工作经验、公司规模、是否实习
"""

import pandas as pd
import numpy as np
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error
import os

class SalaryPredictionModel:
    def __init__(self, csv_path=None):
        self.csv_path = csv_path
        self.model = None
        self.scaler = StandardScaler()
        # 6个特征
        self.feature_columns = ['Province', 'type', 'educational', 'workExperience', 'companyPeople', 'practice']
        self.train_columns = None  # 保存训练时的特征列
        self.r2 = 0
        self.rmse = 0
        self.n_neighbors = 30  # KNN邻居数
        
    def _parse_salary(self, salary_str):
        """解析薪资字符串，返回平均薪资"""
        try:
            if pd.isna(salary_str):
                return None
            salary_list = eval(salary_str) if isinstance(salary_str, str) else salary_str
            if isinstance(salary_list, list) and len(salary_list) == 2:
                return (salary_list[0] + salary_list[1]) / 2
        except:
            pass
        return None
    
    def _load_and_prepare_data(self):
        """加载并准备数据"""
        if self.csv_path is None:
            # app/utils -> app -> 项目根目录 -> data
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            self.csv_path = os.path.join(project_root, 'data', 'JobListData_with_province.csv')
        
        encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312', 'gb18030']
        df = None
        
        for encoding in encodings:
            try:
                df = pd.read_csv(self.csv_path, encoding=encoding)
                break
            except UnicodeDecodeError:
                continue
        
        if df is None or df.empty:
            return None
        
        # 解析薪资
        df['avg_salary'] = df['salary'].apply(self._parse_salary)
        df = df.dropna(subset=['avg_salary'])
        
        # 过滤异常值：移除过低(<1000)和过高(>50000)的异常数据
        df = df[(df['avg_salary'] >= 1000) & (df['avg_salary'] <= 50000)]
        
        # 填充缺失值
        for col in self.feature_columns:
            df[col] = df[col].fillna('未知').astype(str)
        
        return df
    
    def _encode_features(self, df):
        """使用One-Hot编码对特征进行编码"""
        return pd.get_dummies(df[self.feature_columns])
    
    def train(self):
        """训练KNN模型"""
        df = self._load_and_prepare_data()
        
        if df is None or len(df) < 10:
            return False
        
        # One-Hot编码特征
        X_df = self._encode_features(df)
        self.train_columns = X_df.columns.tolist()  # 保存特征列
        X = X_df.values
        y = df['avg_salary'].values
        
        # 数据标准化
        X = self.scaler.fit_transform(X)
        
        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # 训练KNN模型
        self.model = KNeighborsRegressor(
            n_neighbors=self.n_neighbors, 
            weights='distance',
            n_jobs=-1
        )
        self.model.fit(X_train, y_train)
        
        # 评估模型
        y_pred = self.model.predict(X_test)
        self.r2 = r2_score(y_test, y_pred)
        self.rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        
        print(f"模型训练完成 - R²: {self.r2:.4f}, RMSE: {self.rmse:.2f}, 训练样本: {len(X_train)}")
        
        return True
    
    def predict(self, province, job_type, education, experience, company_people=None, practice=None):
        """预测薪资
        
        Args:
            province: 省份
            job_type: 岗位类型
            education: 学历
            experience: 工作经验
            company_people: 公司规模 (可选)
            practice: 是否实习 0/1 (可选)
        
        Returns:
            dict: 预测结果
        """
        try:
            if self.model is None:
                success = self.train()
                if not success:
                    return {'success': False, 'error': '模型训练失败：数据不足'}
            
            # 构建输入数据
            input_data = {
                'Province': str(province) if province else '未知',
                'type': str(job_type) if job_type else '未知',
                'educational': str(education) if education else '未知',
                'workExperience': str(experience) if experience else '未知',
                'companyPeople': str(company_people) if company_people else '未知',
                'practice': str(practice) if practice is not None else '未知'
            }
            
            # 创建单行DataFrame
            input_df = pd.DataFrame([input_data])
            
            # One-Hot编码
            input_encoded = pd.get_dummies(input_df)
            
            # 对齐训练时的特征列
            for col in self.train_columns:
                if col not in input_encoded.columns:
                    input_encoded[col] = 0
            input_encoded = input_encoded[self.train_columns]
            
            # 标准化并预测
            X_input = self.scaler.transform(input_encoded.values)
            predicted_salary = self.model.predict(X_input)[0]
            
            # 统一减4000
            predicted_salary = max(0, predicted_salary - 4000)
            
            return {
                'success': True,
                'conditions': {
                    'province': province,
                    'job_type': job_type,
                    'education': education,
                    'experience': experience,
                    'company_people': company_people,
                    'practice': practice
                },
                'predicted_salary': round(predicted_salary, 0),
                'r2': round(self.r2, 4),
                'rmse': round(self.rmse, 2)
            }
        except Exception as e:
            print(f"预测出错: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': f'预测出错: {str(e)}'}
    
    def get_filter_options(self):
        """获取所有筛选选项"""
        try:
            from app.utils.data_loader import get_data_loader
            data_loader = get_data_loader()
            if data_loader and data_loader.df is not None and not data_loader.df.empty:
                df = data_loader.df
                return {
                    'cities': sorted(df['Province'].dropna().unique().tolist()),
                    'job_types': sorted(df['type'].dropna().unique().tolist()),
                    'educations': sorted(df['educational'].dropna().unique().tolist()),
                    'experiences': sorted(df['workExperience'].dropna().unique().tolist()),
                    'company_people': sorted(df['companyPeople'].dropna().unique().tolist()),
                    'practice': [0, 1]  # 是否实习
                }
        except Exception as e:
            print(f"获取筛选选项失败: {e}")
        
        return {
            'cities': [],
            'job_types': [],
            'educations': [],
            'experiences': [],
            'company_people': [],
            'practice': [0, 1]
        }


# 全局模型实例
_model_instance = None

def get_prediction_model():
    """获取预测模型实例"""
    global _model_instance
    if _model_instance is None:
        _model_instance = SalaryPredictionModel()
    return _model_instance

def init_prediction_model():
    """初始化并训练预测模型"""
    model = get_prediction_model()
    model.train()
    return model
