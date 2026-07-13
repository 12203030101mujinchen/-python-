from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app.utils.data_loader import get_data_loader
from app.models import User
from datetime import datetime, timedelta
from app import db
import pandas as pd

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
def index():
    if current_user.is_authenticated:
        return render_template('dashboard/home.html', username=current_user.username)
    return render_template('auth/login.html')

@dashboard_bp.route('/home')
@login_required
def home():
    """首页"""
    data_loader = get_data_loader()
    
    # 获取统计数据
    if data_loader and data_loader.df is not None and not data_loader.df.empty:
        stats = data_loader.get_basic_stats()
    else:
        stats = {
            'total_jobs': 0,
            'total_companies': 0,
            'max_salary': 0,
            'avg_salary': 0,
            'job_types': 0,
            'total_provinces': 0
        }
    
    # 获取用户数量
    total_users = User.query.count()
    stats['total_users'] = total_users
    
    # 获取最新用户
    recent_users = User.query.order_by(User.created_at.desc()).limit(20).all()
    recent_users_data = [{
        'username': u.username,
        'created_at': u.created_at.strftime('%Y-%m-%d %H:%M') if u.created_at else '未知'
    } for u in recent_users]
    
    # 生成用户创建时间图表数据（过去90天）
    user_chart_data = get_user_chart_data()
    
    # 获取其他统计数据
    extra_stats = get_extra_stats(data_loader)
    stats.update(extra_stats)
    
    return render_template('dashboard/home.html', 
                         username=current_user.username,
                         recent_users=recent_users_data,
                         user_chart_data=user_chart_data,
                         stats=stats)

@dashboard_bp.route('/dashboard')
@login_required
def dashboard():
    """数据可视化大屏"""
    data_loader = get_data_loader()
    
    if data_loader and data_loader.df is not None and not data_loader.df.empty:
        stats = data_loader.get_basic_stats()
        province_data = data_loader.get_province_distribution()
        industry_data = data_loader.get_industry_stats()
        top_jobs = data_loader.get_top_salary_jobs()
        practice_ratio = data_loader.get_practice_ratio()
        map_data = data_loader.get_map_data()
    else:
        stats = {
            'total_jobs': 0,
            'total_companies': 0,
            'max_salary': 0,
            'avg_salary': 0,
            'job_types': 0,
            'total_provinces': 0
        }
        province_data = {'provinces': [], 'counts': []}
        industry_data = {'industries': [], 'counts': [], 'avg_salary': []}
        top_jobs = []
        practice_ratio = {'normal': 0, 'practice': 0}
        map_data = []
    
    return render_template('dashboard/dashboard.html', 
                         username=current_user.username,
                         stats=stats,
                         province_data=province_data,
                         industry_data=industry_data,
                         top_jobs=top_jobs,
                         practice_ratio=practice_ratio,
                         map_data=map_data)

def get_user_chart_data():
    """获取过去90天用户创建数据"""
    data = []
    now = datetime.now()
    for i in range(90):
        date = (now - timedelta(days=89-i)).date()
        count = User.query.filter(
            db.func.date(User.created_at) == date
        ).count()
        data.append(count)
    return data

def get_extra_stats(data_loader):
    """获取额外统计数据"""
    stats = {
        'max_education': '未知',
        'top_salary_company': '未知',
        'top_city': '未知'
    }
    
    if data_loader and data_loader.df is not None and not data_loader.df.empty:
        df = data_loader.df
        
        # 最高学历要求 - 按学历等级排序找最高的
        if 'educational' in df.columns:
            # 学历等级映射（从低到高）
            education_levels = {
                '学历不限': 0, '高中': 1, '中专/中技': 2, '大专': 3, '本科': 4, '硕士': 5, '博士': 6
            }
            education_counts = df['educational'].value_counts()
            max_level = -1
            max_education = '学历不限'
            for edu in education_counts.index:
                level = education_levels.get(edu, 0)
                if level > max_level:
                    max_level = level
                    max_education = edu
            stats['max_education'] = max_education
        
        # 最高薪猎头公司
        if 'companyTitle' in df.columns:
            try:
                # 尝试获取最高薪资的公司
                df_copy = df.copy()
                df_copy['salary_numeric'] = df_copy['salary'].apply(lambda x: eval(x)[1] if isinstance(x, str) else 0)
                top_row = df_copy.loc[df_copy['salary_numeric'].idxmax()]
                stats['top_salary_company'] = str(top_row['companyTitle'])[:10]
            except:
                pass
        
        # 岗位最多地区
        if 'Province' in df.columns:
            city_counts = df['Province'].value_counts()
            if not city_counts.empty:
                stats['top_city'] = city_counts.index[0]
    
    return stats

@dashboard_bp.route('/api/stats')
@login_required
def api_stats():
    """获取统计数据"""
    data_loader = get_data_loader()
    if data_loader:
        return jsonify(data_loader.get_basic_stats())
    return jsonify({})

@dashboard_bp.route('/api/city-distribution')
@login_required
def api_city_distribution():
    """获取城市分布"""
    data_loader = get_data_loader()
    if data_loader:
        return jsonify(data_loader.get_city_distribution())
    return jsonify({})

@dashboard_bp.route('/api/industry-stats')
@login_required
def api_industry_stats():
    """获取行业统计"""
    data_loader = get_data_loader()
    if data_loader:
        return jsonify(data_loader.get_industry_stats())
    return jsonify({})

@dashboard_bp.route('/api/top-jobs')
@login_required
def api_top_jobs():
    """获取Top职位"""
    data_loader = get_data_loader()
    if data_loader:
        return jsonify(data_loader.get_top_salary_jobs())
    return jsonify([])

@dashboard_bp.route('/api/practice-ratio')
@login_required
def api_practice_ratio():
    """获取实习占比"""
    data_loader = get_data_loader()
    if data_loader:
        return jsonify(data_loader.get_practice_ratio())
    return jsonify({})

@dashboard_bp.route('/api/map-data')
@login_required
def api_map_data():
    """获取地图数据"""
    data_loader = get_data_loader()
    if data_loader:
        return jsonify(data_loader.get_map_data())
    return jsonify([])

@dashboard_bp.route('/api/user-chart')
@login_required
def api_user_chart():
    """获取用户创建时间图表数据"""
    return jsonify(get_user_chart_data())

@dashboard_bp.route('/api/recent-users')
@login_required
def api_recent_users():
    """获取最新用户列表"""
    users = User.query.order_by(User.created_at.desc()).limit(20).all()
    return jsonify([{
        'username': u.username,
        'created_at': u.created_at.strftime('%Y-%m-%d %H:%M') if u.created_at else '未知'
    } for u in users])

@dashboard_bp.route('/job_detail')
@login_required
def job_detail():
    """职位详情页面"""
    return render_template('dashboard/job_detail.html', username=current_user.username)

@dashboard_bp.route('/recruitment_market')
@login_required
def recruitment_market():
    """招聘市场页面"""
    data_loader = get_data_loader()
    
    if data_loader and data_loader.df is not None and not data_loader.df.empty:
        df = data_loader.df
        
        # 获取筛选选项
        provinces = sorted(df['Province'].dropna().unique().tolist())
        educations = sorted(df['educational'].dropna().unique().tolist())
        experiences = sorted(df['workExperience'].dropna().unique().tolist())
        
        # 学历等级排序
        edu_order = {'学历不限': 0, '初中及以下': 1, '高中': 2, '中专/中技': 3, '大专': 4, '本科': 5, '硕士': 6, '博士': 7}
        educations = sorted(educations, key=lambda x: edu_order.get(x, 0))
    else:
        provinces = []
        educations = []
        experiences = []
    
    return render_template('dashboard/recruitment_market.html',
                         username=current_user.username,
                         provinces=provinces,
                         educations=educations,
                         experiences=experiences)

@dashboard_bp.route('/api/search_jobs')
@login_required
def search_jobs():
    """搜索和筛选招聘数据"""
    try:
        data_loader = get_data_loader()
        
        if not data_loader or data_loader.df is None or data_loader.df.empty:
            return jsonify({'success': False, 'total': 0, 'data': []})
        
        df = data_loader.df
        
        # 获取参数
        keyword = request.args.get('keyword', '').strip().lower()
        education = request.args.get('education', '')
        experience = request.args.get('experience', '')
        province = request.args.get('province', '')
        
        print(f"[DEBUG] 接收参数 - keyword: '{keyword}', education: '{education}', experience: '{experience}', province: '{province}'")
        
        # 检查列是否存在
        print(f"[DEBUG] 数据列名: {list(df.columns)}")
        print(f"[DEBUG] educational列存在: {'educational' in df.columns}")
        print(f"[DEBUG] educational样本值: {df['educational'].head(3).tolist() if 'educational' in df.columns else 'N/A'}")
        print(f"[DEBUG] Province列样本值: {df['Province'].head(3).tolist() if 'Province' in df.columns else 'N/A'}")
        
        # 使用向量化筛选
        mask = pd.Series(True, index=df.index)
        
        # 关键词筛选
        if keyword:
            keyword_mask = pd.Series(False, index=df.index)
            for col in ['companyTitle', 'title', 'Province', 'address', 'companyNature', 'type']:
                if col in df.columns:
                    keyword_mask |= df[col].astype(str).str.lower().str.contains(keyword, na=False)
            mask &= keyword_mask
        
        # 学历筛选 - 改为精确匹配
        if education and education != '不限':
            edu_val = education.strip()
            # 先检查学历列的唯一值
            edu_unique = df['educational'].dropna().unique().tolist()
            print(f"[DEBUG] 学历列唯一值: {edu_unique[:10]}")
            
            # 精确匹配
            edu_mask = df['educational'].astype(str).str.strip() == edu_val
            print(f"[DEBUG] 学历筛选条件: '{edu_val}', 匹配数量: {edu_mask.sum()}")
            mask &= edu_mask
        
        # 经验筛选 - 精确匹配
        if experience and experience != '不限':
            exp_val = experience.strip()
            exp_mask = df['workExperience'].astype(str).str.strip() == exp_val
            print(f"[DEBUG] 经验筛选条件: '{exp_val}', 匹配数量: {exp_mask.sum()}")
            mask &= exp_mask
        
        # 省份筛选 - 精确匹配
        if province and province != '不限':
            pro_val = province.strip()
            # 先检查省份列的唯一值
            pro_unique = df['Province'].dropna().unique().tolist()
            print(f"[DEBUG] 省份列唯一值: {pro_unique[:10]}")
            
            pro_mask = df['Province'].astype(str).str.strip() == pro_val
            print(f"[DEBUG] 省份筛选条件: '{pro_val}', 匹配数量: {pro_mask.sum()}")
            mask &= pro_mask
        
        print(f"[DEBUG] 筛选后总数: {mask.sum()}")
        
        # 筛选结果
        filtered_df = df[mask].head(500)
        
        # 解析薪资
        def parse_salary(s):
            try:
                if isinstance(s, str) and s.strip():
                    lst = eval(s)
                    return f"{lst[0]}-{lst[1]}"
            except:
                pass
            return '面议'
        
        salary_list = filtered_df['salary'].apply(parse_salary).tolist()
        
        # 构建返回结果 - 处理NaN值
        results = []
        for idx, (_, row) in enumerate(filtered_df.iterrows(), 1):
            def safe_val(v):
                """安全处理值，将NaN和None转为空字符串"""
                if v is None or (isinstance(v, float) and pd.isna(v)):
                    return ''
                return v
            
            results.append({
                'id': idx,
                'title': safe_val(row.get('title')),
                'company': safe_val(row.get('companyTitle')),
                'province': safe_val(row.get('Province')),
                'address': safe_val(row.get('address')),
                'education': safe_val(row.get('educational')),
                'experience': safe_val(row.get('workExperience')),
                'salary': salary_list[idx - 1] if idx <= len(salary_list) else '面议',
                'industry': safe_val(row.get('companyNature')),
                'work_tag': safe_val(row.get('workTag')),
                'hr_name': safe_val(row.get('hrName')),
                'company_tags': safe_val(row.get('companyTags')),
            })
        
        return jsonify({
            'success': True,
            'total': len(df[mask]),
            'data': results
        })
        
    except Exception as e:
        import traceback
        print(f"[ERROR] 搜索出错: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'total': 0, 'data': [], 'error': str(e)})
