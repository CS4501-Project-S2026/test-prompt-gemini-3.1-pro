import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import date

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-blue-green-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///art_prompts.db'
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB max file size

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- Database Models ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class Prompt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.Date, default=date.today)
    responses = db.relationship('Response', backref='prompt', lazy=True)

class Response(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    file_path = db.Column(db.String(200))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt_id = db.Column(db.Integer, db.ForeignKey('prompt.id'), nullable=False)
    user = db.relationship('User', backref='responses')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---
@app.route('/')
def index():
    prompts = Prompt.query.all()
    return render_template('index.html', prompts=prompts)

@app.route('/prompt/<int:prompt_id>', methods=['GET', 'POST'])
def view_prompt(prompt_id):
    prompt = Prompt.query.get_or_404(prompt_id)
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash('You must be logged in to post a response.')
            return redirect(url_for('login'))
        
        text_response = request.form.get('text_response')
        file = request.files.get('file_upload')
        file_path = None

        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            file_path = filename

        new_response = Response(text=text_response, file_path=file_path, user_id=current_user.id, prompt_id=prompt.id)
        db.session.add(new_response)
        db.session.commit()
        return redirect(url_for('view_prompt', prompt_id=prompt.id))
        
    return render_template('prompt.html', prompt=prompt)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.')
            return redirect(url_for('register'))
            
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        flash('Invalid username or password.')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# --- Initialization ---
def setup_database():
    with app.app_context():
        db.create_all()
        # Seed the database with 3 initial prompts if empty
        if not Prompt.query.first():
            prompts = [
                Prompt(title="Prompt 1: Ocean Whispers", description="Draw or describe something you'd find at the bottom of a mystical sea."),
                Prompt(title="Prompt 2: Emerald City", description="Create a cityscape using entirely shades of green."),
                Prompt(title="Prompt 3: The Clockwork Bird", description="Design a mechanical creature of the sky.")
            ]
            db.session.bulk_save_objects(prompts)
            db.session.commit()

if __name__ == '__main__':
    setup_database()
    app.run(debug=True)