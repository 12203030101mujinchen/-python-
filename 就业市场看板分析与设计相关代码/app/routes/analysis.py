from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required
from app.utils.data_loader import get_data_loader
from app.utils.employment_data_loader import get_employment_loader

analysis_bp = Blueprint('analysis', __name__, url_prefix='/analysis')

@analysis_bp.route('/')
@login_required
def index():
    """可视化分析"""
    data_loader = get_data_loader()
    
    # 获取初始数据（不筛选）
    if data_loader and data_loader.df is not None and not data_loader.df.empty:
        salary_data = data_loader.get_salary_distribution_by_industry()
    else:
        salary_data = {
            'salary_ranges': [],
            'industries': [],
            'series_data': {},
            'all_education': [],
            'all_experience': [],
            'all_industry_categories': ['互联网', '金融', '教育培训', '医疗健康', '消费品', '房产家居', '制造业', '文娱体育', '专业服务', '其他']
        }
    
    return render_template('analysis/salary_analysis.html',
                         username=request.args.get('username', ''),
                         salary_data=salary_data)

@analysis_bp.route('/education')
@login_required
def education():
    """学历分布"""
    data_loader = get_data_loader()
    
    # 获取初始数据
    if data_loader and data_loader.df is not None and not data_loader.df.empty:
        edu_data = data_loader.get_education_distribution()
    else:
        edu_data = {
            'experience_salary_data': [],
            'education_ratio_data': [],
            'all_education': [],
            'all_experience': []
        }
    
    return render_template('analysis/education_distribution.html',
                         username=request.args.get('username', ''),
                         edu_data=edu_data)

@analysis_bp.route('/api/salary_analysis')
@login_required
def api_salary_analysis():
    """获取薪资分布分析数据"""
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'salary_ranges': [],
            'industries': [],
            'series_data': {},
            'all_education': [],
            'all_experience': [],
            'all_industry_categories': []
        })
    
    # 获取筛选参数
    education = request.args.get('education', '')
    experience = request.args.get('experience', '')
    industry_category = request.args.get('industry_category', '')
    
    salary_data = data_loader.get_salary_distribution_by_industry(education, experience, industry_category)
    
    return jsonify({
        'success': True,
        **salary_data
    })

@analysis_bp.route('/api/education_distribution')
@login_required
def api_education_distribution():
    """获取学历分布数据"""
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'experience_salary_data': [],
            'education_ratio_data': [],
            'all_education': [],
            'all_experience': []
        })
    
    # 获取筛选参数
    education = request.args.get('education', '')
    
    edu_data = data_loader.get_education_distribution_filtered(education)
    
    return jsonify({
        'success': True,
        **edu_data
    })

@analysis_bp.route('/employment')
@login_required
def employment():
    """就业分析"""
    loader = get_employment_loader()
    
    # 获取初始数据
    if loader and loader.df is not None and not loader.df.empty:
        industry_data = loader.get_industry_distribution()
        education_data = loader.get_education_distribution()
        direction_data = loader.get_employment_direction()
        salary_data = loader.get_industry_salary_for_chart()
    else:
        industry_data = []
        education_data = []
        direction_data = []
        salary_data = []
    
    return render_template('analysis/employment_analysis.html',
                         username=request.args.get('username', ''),
                         industry_data=industry_data,
                         education_data=education_data,
                         direction_data=direction_data,
                         salary_data=salary_data)

@analysis_bp.route('/api/employment_data')
@login_required
def api_employment_data():
    """获取就业分析数据"""
    loader = get_employment_loader()
    
    if not loader or loader.df is None or loader.df.empty:
        return jsonify({
            'success': False,
            'industry_data': [],
            'education_data': [],
            'direction_data': [],
            'salary_data': []
        })
    
    industry_data = loader.get_industry_distribution()
    education_data = loader.get_education_distribution()
    direction_data = loader.get_employment_direction()
    salary_data = loader.get_industry_salary_for_chart()
    
    return jsonify({
        'success': True,
        'industry_data': industry_data,
        'education_data': education_data,
        'direction_data': direction_data,
        'salary_data': salary_data
    })

@analysis_bp.route('/province')
@login_required
def province():
    """热门省份分析"""
    return render_template('analysis/province_analysis.html',
                         username=request.args.get('username', ''))

@analysis_bp.route('/api/all_cities')
@login_required
def api_all_cities():
    """获取所有城市列表"""
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'cities': []
        })
    
    cities = data_loader.get_all_cities()
    
    return jsonify({
        'success': True,
        'cities': cities
    })

@analysis_bp.route('/api/city_salary_distribution')
@login_required
def api_city_salary_distribution():
    """获取指定城市的薪资分布数据"""
    city = request.args.get('city', '')
    
    if not city:
        return jsonify({
            'success': False,
            'salary_ranges': [],
            'counts': []
        })
    
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'salary_ranges': [],
            'counts': []
        })
    
    result = data_loader.get_city_salary_distribution(city)
    
    return jsonify({
        'success': True,
        'salary_ranges': result['salary_ranges'],
        'counts': result['counts']
    })

@analysis_bp.route('/api/city_company_scale')
@login_required
def api_city_company_scale():
    """获取指定城市的公司规模分布"""
    city = request.args.get('city', '')
    
    if not city:
        return jsonify({
            'success': False,
            'data': []
        })
    
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'data': []
        })
    
    result = data_loader.get_city_company_scale(city)
    
    return jsonify({
        'success': True,
        'data': result
    })

@analysis_bp.route('/api/city_education_distribution')
@login_required
def api_city_education_distribution():
    """获取指定城市的学历要求分布"""
    city = request.args.get('city', '')
    
    if not city:
        return jsonify({
            'success': False,
            'data': []
        })
    
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'data': []
        })
    
    result = data_loader.get_city_education_distribution(city)
    
    return jsonify({
        'success': True,
        'data': result
    })

@analysis_bp.route('/api/employment_salary_distribution')
@login_required
def api_employment_salary_distribution():
    """获取就业薪资分布数据"""
    province = request.args.get('province', '')
    
    loader = get_employment_loader()
    
    if not loader or loader.df is None or loader.df.empty:
        return jsonify({
            'success': False,
            'salary_ranges': [],
            'counts': []
        })
    
    result = loader.get_salary_distribution(province if province else None)
    
    return jsonify({
        'success': True,
        'salary_ranges': result['salary_ranges'],
        'counts': result['counts']
    })

@analysis_bp.route('/api/all_provinces')
@login_required
def api_all_provinces():
    """获取所有省份列表"""
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'provinces': []
        })
    
    provinces = data_loader.get_all_provinces()
    
    return jsonify({
        'success': True,
        'provinces': provinces
    })

@analysis_bp.route('/api/province_salary_distribution')
@login_required
def api_province_salary_distribution():
    """获取指定省份的薪资分布数据"""
    province = request.args.get('province', '')
    
    if not province:
        return jsonify({
            'success': False,
            'salary_ranges': [],
            'counts': []
        })
    
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'salary_ranges': [],
            'counts': []
        })
    
    result = data_loader.get_province_salary_distribution(province)
    
    return jsonify({
        'success': True,
        'salary_ranges': result['salary_ranges'],
        'counts': result['counts']
    })

@analysis_bp.route('/api/province_company_scale')
@login_required
def api_province_company_scale():
    """获取指定省份的公司规模分布"""
    province = request.args.get('province', '')
    
    if not province:
        return jsonify({
            'success': False,
            'data': []
        })
    
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'data': []
        })
    
    result = data_loader.get_province_company_scale(province)
    
    return jsonify({
        'success': True,
        'data': result
    })

@analysis_bp.route('/api/province_education_distribution')
@login_required
def api_province_education_distribution():
    """获取指定省份的学历要求分布"""
    province = request.args.get('province', '')
    
    if not province:
        return jsonify({
            'success': False,
            'data': []
        })
    
    data_loader = get_data_loader()
    
    if not data_loader or data_loader.df is None or data_loader.df.empty:
        return jsonify({
            'success': False,
            'data': []
        })
    
    result = data_loader.get_province_education_distribution(province)
    
    return jsonify({
        'success': True,
        'data': result
    })