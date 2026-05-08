from flask import Flask, render_template, redirect, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import datetime
import os

app = Flask(__name__)
app.secret_key = "secret123"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///monarch.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads/'

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

db = SQLAlchemy(app)

class Monarch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(300), nullable=False, unique=True)
    password = db.Column(db.String(200), nullable=False)
    profile_image = db.Column(db.String(300), default='default_avatar.png')
    role = db.Column(db.String(100), default='Field Operative')
    date_joined = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    monsters = db.relationship('Monster', backref='author', lazy=True)
    comments = db.relationship('Comment', backref='author', lazy=True)

class Monster(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    image = db.Column(db.String(300), nullable=False)
    power = db.Column(db.String(100))
    height = db.Column(db.String(50))
    type = db.Column(db.String(100))
    created_by = db.Column(db.Integer, db.ForeignKey('monarch.id'), nullable=False)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    monster_id = db.Column(db.Integer, db.ForeignKey('monster.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('monarch.id'), nullable=False)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = Monarch.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user'] = user.email
            return redirect(url_for('index'))
        return "Invalid credentials ❌"
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        if Monarch.query.filter_by(email=email).first():
            return "Email exists ❌"
        new_user = Monarch(name=name, email=email, password=generate_password_hash(password))
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/emp')
def emp():
    if 'user' not in session: return redirect(url_for('login'))
    employees = Monarch.query.all()
    return render_template('emp.html', employees=employees)

@app.route('/emp/<int:emp_id>')
def emp_profile(emp_id):
    if 'user' not in session: return redirect(url_for('login'))
    employee = Monarch.query.get_or_404(emp_id)
    return render_template('profile.html', user=employee)

@app.route('/edit-emp/<int:emp_id>', methods=['GET', 'POST'])
def edit_emp(emp_id):
    if 'user' not in session: return redirect(url_for('login'))
    employee = Monarch.query.get_or_404(emp_id)
    if request.method == 'POST':
        employee.name = request.form['name']
        employee.role = request.form['role']

        file = request.files.get('profile_image')
        url = request.form.get('profile_image_url')

        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            employee.profile_image = filename
        elif url:
            employee.profile_image = url

        db.session.commit()
        return redirect(url_for('emp'))

    return render_template('edit_emp.html', employee=employee)

@app.route('/delete-emp/<int:emp_id>')
def delete_emp(emp_id):
    if 'user' not in session: return redirect(url_for('login'))
    employee = Monarch.query.get_or_404(emp_id)
    db.session.delete(employee)
    db.session.commit()
    return redirect(url_for('emp'))

@app.route('/monsters')
def monsters():
    if 'user' not in session: return redirect(url_for('login'))
    all_monsters = Monster.query.all()
    return render_template('monsters.html', monsters=all_monsters)

@app.route('/monster/<int:monster_id>')
def monster_detail(monster_id):
    if 'user' not in session: return redirect(url_for('login'))
    monster = Monster.query.get_or_404(monster_id)
    return render_template('monster_detail.html', monster=monster)

@app.route('/add-monster', methods=['GET', 'POST'])
def add_monster():
    if 'user' not in session: return redirect(url_for('login'))
    user = Monarch.query.filter_by(email=session['user']).first()

    if request.method == 'POST':
        file = request.files.get('image')
        url = request.form.get('image_url')

        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        else:
            filename = url

        new_monster = Monster(
            name=request.form['name'],
            description=request.form['description'],
            image=filename,
            power=request.form['power'],
            height=request.form['height'],
            type=request.form['type'],
            created_by=user.id
        )
        db.session.add(new_monster)
        db.session.commit()
        return redirect(url_for('monsters'))

    return render_template('add_monster.html')

@app.route('/add-comment/<int:monster_id>', methods=['POST'])
def add_comment(monster_id):
    if 'user' not in session: return redirect(url_for('login'))
    user = Monarch.query.filter_by(email=session['user']).first()
    new_comment = Comment(content=request.form['content'], monster_id=monster_id, user_id=user.id)
    db.session.add(new_comment)
    db.session.commit()
    return redirect(url_for('monster_detail', monster_id=monster_id))

@app.route('/profile')
def profile():
    if 'user' not in session: return redirect(url_for('login'))
    user = Monarch.query.filter_by(email=session['user']).first()
    return render_template('profile.html', user=user)

@app.route('/about')
def about():
    return render_template('about.html')

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0")