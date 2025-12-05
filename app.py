from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # 用于session加密
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///data.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# 数据库模型
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Data(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    keyword = db.Column(db.String(100), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_processed = db.Column(db.Boolean, default=False)

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    data_id = db.Column(db.Integer, db.ForeignKey('data.id'), nullable=False)
    report_content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    data = db.relationship('Data', backref=db.backref('report', uselist=False))

# 登录页面
@app.route('/')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        if user and user.password == password:
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('dashboard'))
        else:
            flash('用户名或密码错误', 'error')
    
    return render_template('login.html')

# 注销功能
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    return redirect(url_for('login'))

# 后台主页
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

# 数据展示页面
@app.route('/data')
def data_list():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # 从session获取临时存储的爬取数据
    crawled_data = session.get('crawled_data', [])
    
    return render_template('data.html', data_list=crawled_data)

# 数据仓库页面（支持搜索）
@app.route('/warehouse')
def warehouse():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    keyword = request.args.get('keyword')
    if keyword:
        # 按关键字搜索数据
        all_data = Data.query.filter(
            (Data.title.contains(keyword)) | 
            (Data.content.contains(keyword)) | 
            (Data.keyword.contains(keyword))
        ).order_by(Data.created_at.desc()).all()
    else:
        # 获取所有保存到数据库的数据，按日期倒序
        all_data = Data.query.order_by(Data.created_at.desc()).all()
    
    return render_template('warehouse.html', data_list=all_data)

# 百度爬虫模拟函数（实际项目中需要对接真实爬虫）
def baidu_crawler(keyword):
    # 这里模拟百度爬虫返回的数据
    # 实际项目中需要替换为真实的百度爬虫API调用
    import random
    mock_data = [
        {
            'title': f'{keyword} - 百度百科',
            'content': f'这是关于{keyword}的百度百科介绍内容...',
            'source_url': f'https://baike.baidu.com/item/{keyword}'
        },
        {
            'title': f'{keyword}最新资讯 - 新闻报道',
            'content': f'这是关于{keyword}的最新新闻报道内容...',
            'source_url': f'https://news.baidu.com/ns?word={keyword}'
        },
        {
            'title': f'{keyword}相关数据分析报告',
            'content': f'这是关于{keyword}的数据分析报告内容...',
            'source_url': f'https://www.baidu.com/s?wd={keyword}%20数据分析'
        },
        {
            'title': f'{keyword}市场趋势研究',
            'content': f'这是关于{keyword}市场趋势的研究报告内容...',
            'source_url': f'https://www.baidu.com/s?wd={keyword}%20市场趋势'
        },
        {
            'title': f'{keyword}技术应用案例',
            'content': f'这是关于{keyword}技术应用的案例分析内容...',
            'source_url': f'https://www.baidu.com/s?wd={keyword}%20应用案例'
        },
        {
            'title': f'{keyword}行业发展白皮书',
            'content': f'这是关于{keyword}行业发展的白皮书内容...',
            'source_url': f'https://www.baidu.com/s?wd={keyword}%20白皮书'
        }
    ]
    
    # 为每条数据添加唯一ID
    for i, item in enumerate(mock_data):
        item['id'] = i + 1
        item['keyword'] = keyword
    
    return mock_data

# 搜索功能（对接爬虫）
@app.route('/search', methods=['POST'])
def search():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    keyword = request.form['keyword']
    if not keyword:
        flash('请输入关键字', 'error')
        return redirect(url_for('dashboard'))
    
    # 调用百度爬虫函数获取数据
    crawled_data = baidu_crawler(keyword)
    
    # 将爬取的数据存储到session中
    session['crawled_data'] = crawled_data
    
    return redirect(url_for('data_list'))

# 保存爬取数据到数据库
@app.route('/save_data', methods=['POST'])
def save_data():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # 获取选中的数据ID
    selected_ids = request.form.getlist('data_ids')
    crawled_data = session.get('crawled_data', [])
    
    saved_count = 0
    for data_id in selected_ids:
        data_id = int(data_id)
        # 查找对应的爬取数据
        for item in crawled_data:
            if item['id'] == data_id:
                # 保存到数据库
                new_data = Data(
                    keyword=item['keyword'],
                    title=item['title'],
                    content=item['content'],
                    source_url=item['source_url']
                )
                db.session.add(new_data)
                db.session.commit()
                saved_count += 1
                break
    
    flash(f'成功保存 {saved_count} 条数据到数据库', 'success')
    return redirect(url_for('data_list'))

if __name__ == '__main__':
    # 创建数据库表
    with app.app_context():
        db.create_all()
        # 检查是否存在管理员用户，如果不存在则创建
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', password='admin888')
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True)