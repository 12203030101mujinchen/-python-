from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required
from app.utils.salary_prediction_model import get_prediction_model, init_prediction_model
from app.utils.trend_prediction_model import get_trend_model

prediction_bp = Blueprint('prediction', __name__, url_prefix='/prediction')

@prediction_bp.route('/')
@login_required
def index():
    """预测推荐"""
    return render_template('prediction/salary_prediction.html')

@prediction_bp.route('/salary')
@login_required
def salary():
    """薪资预测"""
    model = get_prediction_model()
    filter_options = model.get_filter_options()
    
    return render_template('prediction/salary_prediction.html',
                         filter_options=filter_options)

@prediction_bp.route('/trend')
@login_required
def trend():
    """趋势预测"""
    model = get_trend_model()
    job_types = model.get_job_types()
    
    return render_template('prediction/trend_prediction.html',
                         job_types=job_types)

@prediction_bp.route('/api/salary/predict', methods=['POST'])
@login_required
def api_salary_predict():
    """薪资预测API"""
    try:
        data = request.get_json()
        
        province = data.get('address', '')
        job_type = data.get('job_type', '')
        education = data.get('education', '')
        experience = data.get('experience', '')
        company_people = data.get('company_people', None)
        practice = data.get('practice', None)
        year = data.get('year', 2026)  # 招聘年份，默认为2026
        
        model = get_prediction_model()
        result = model.predict(province, job_type, education, experience, company_people, practice)
        
        # 根据招聘年份调整预测薪资（模拟薪资增长趋势）
        # 2026年基准，2027年+5%，2028年+10%
        if result.get('success') and result.get('predicted_salary'):
            base_year = 2026
            year_diff = year - base_year
            growth_rate = 1 + (year_diff * 0.05)  # 每年增长5%
            result['predicted_salary'] = int(result['predicted_salary'] * growth_rate)
            # 在条件中添加年份
            result['conditions']['year'] = year
        
        return jsonify(result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})

@prediction_bp.route('/api/trend/predict', methods=['POST'])
@login_required
def api_trend_predict():
    """趋势预测API"""
    try:
        data = request.get_json()
        
        job_type = data.get('job_type', '')
        n_months = int(data.get('n_months', 6))
        
        print(f"API接收到的参数: job_type={job_type}, n_months={n_months}")
        
        model = get_trend_model()
        result = model.predict_demand_trend(job_type, n_months)
        
        if result.get('success'):
            print(f"返回的预测月份数量: {len(result['forecast_data']['months'])}")
            print(f"返回的预测数据数量: {len(result['forecast_data']['predicted'])}")
        
        return jsonify(result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})

@prediction_bp.route('/api/filter_options')
@login_required
def api_filter_options():
    """获取筛选选项"""
    model = get_prediction_model()
    options = model.get_filter_options()
    return jsonify({'success': True, 'options': options})
