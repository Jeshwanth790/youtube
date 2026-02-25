import os
import uuid
import json
from datetime import datetime
from functools import wraps

from flask import (Flask, render_template, redirect, url_for, request,
                   flash, jsonify, abort, session)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (LoginManager, UserMixin, login_user, logout_user,
                         login_required, current_user)
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image

from config import Config

# ---------------------------------------------------------------------------
# App Initialization
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'
csrf = CSRFProtect(app)

# Ensure upload directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['THUMBNAIL_FOLDER'], exist_ok=True)

# ---------------------------------------------------------------------------
# Database Models
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id          = db.Column(db.Integer, primary_key=True)
    username    = db.Column(db.String(64),  unique=True, nullable=False)
    email       = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role        = db.Column(db.String(20),  default='user')  # 'user' or 'admin'
    avatar      = db.Column(db.String(256), default='default_avatar.png')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    videos      = db.relationship('Video',   backref='uploader', lazy=True,
                                  cascade='all, delete-orphan')
    comments    = db.relationship('Comment', backref='author',   lazy=True,
                                  cascade='all, delete-orphan')
    likes       = db.relationship('Like',    backref='user',     lazy=True,
                                  cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'

    def total_views(self):
        return sum(v.views for v in self.videos)

    def total_likes(self):
        return sum(len(v.likes) for v in self.videos)

    def total_comments(self):
        return sum(len(v.comments) for v in self.videos)


class Video(db.Model):
    __tablename__ = 'videos'
    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    filename    = db.Column(db.String(256), nullable=False)
    thumbnail   = db.Column(db.String(256), default='default_thumb.png')
    views       = db.Column(db.Integer, default=0)
    category    = db.Column(db.String(64), default='General')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    comments    = db.relationship('Comment', backref='video', lazy=True,
                                  cascade='all, delete-orphan')
    likes       = db.relationship('Like',    backref='video', lazy=True,
                                  cascade='all, delete-orphan')

    def like_count(self):
        return len(self.likes)

    def is_liked_by(self, user):
        if not user or not user.is_authenticated:
            return False
        return Like.query.filter_by(user_id=user.id, video_id=self.id).first() is not None

    def time_since(self):
        delta = datetime.utcnow() - self.created_at
        if delta.days >= 365:
            return f"{delta.days // 365} year(s) ago"
        if delta.days >= 30:
            return f"{delta.days // 30} month(s) ago"
        if delta.days > 0:
            return f"{delta.days} day(s) ago"
        hours = delta.seconds // 3600
        if hours > 0:
            return f"{hours} hour(s) ago"
        minutes = delta.seconds // 60
        return f"{minutes} minute(s) ago"

    def format_views(self):
        v = self.views
        if v >= 1_000_000:
            return f"{v/1_000_000:.1f}M"
        if v >= 1_000:
            return f"{v/1_000:.1f}K"
        return str(v)


class Comment(db.Model):
    __tablename__ = 'comments'
    id          = db.Column(db.Integer, primary_key=True)
    text        = db.Column(db.Text, nullable=False)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    video_id    = db.Column(db.Integer, db.ForeignKey('videos.id'), nullable=False)
    ai_sentiment = db.Column(db.String(20)) # 'positive', 'neutral', 'negative'
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)


class Like(db.Model):
    __tablename__ = 'likes'
    id       = db.Column(db.Integer, primary_key=True)
    user_id  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    video_id = db.Column(db.Integer, db.ForeignKey('videos.id'), nullable=False)
    __table_args__ = (db.UniqueConstraint('user_id', 'video_id', name='unique_like'),)


# ============================================================
# AI SERVICE
# ============================================================
class AIService:
    @staticmethod
    def generate_description(title, category):
        # Simulated AI generation logic
        prompts = [
            f"Check out this amazing {category if category else 'video'} about {title}! Don't forget to like and subscribe.",
            f"New upload: {title}. In this video, we explore everything you need to know about this topic. #ViewTube #AI",
            f"Highly requested video: {title}. A deep dive into the world of {category if category else title}. Hope you enjoy!",
            f"Unboxing the secrets of {title}. Watch until the end for a surprise!"
        ]
        import random
        return random.choice(prompts)

    @staticmethod
    def analyze_sentiment(text):
        # Simulated sentiment analysis
        text = text.lower()
        pos_words = ['love', 'great', 'awesome', 'good', 'nice', 'wow', 'amazing', 'best', 'thanks']
        neg_words = ['hate', 'bad', 'worst', 'boring', 'stupid', 'terrible', 'fail', 'noob']
        
        pos_count = sum(1 for w in pos_words if w in text)
        neg_count = sum(1 for w in neg_words if w in text)
        
        if pos_count > neg_count: return 'positive'
        if neg_count > pos_count: return 'negative'
        return 'neutral'

    @staticmethod
    def get_related_videos(current_video, limit=5):
        # AI-enhanced recommendation (keyword matching)
        all_videos = Video.query.filter(Video.id != current_video.id).all()
        
        def calculate_relevance(v):
            score = 0
            # Title overlap
            v_title = v.title.lower()
            c_title = current_video.title.lower()
            overlap = set(v_title.split()) & set(c_title.split())
            score += len(overlap) * 2
            
            # Category match
            if v.category == current_video.category:
                score += 5
            
            return score

        # Sort by score
        related = sorted(all_videos, key=calculate_relevance, reverse=True)
        return related[:limit]

ai_service = AIService()


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
CATEGORIES = ['General', 'Music', 'Gaming', 'Education', 'News',
              'Sports', 'Travel', 'Food', 'Tech', 'Comedy', 'Film']

def allowed_video(filename):
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS'])

def allowed_image(filename):
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_IMAGE_EXTENSIONS'])

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated

def save_thumbnail_from_frame(video_path, thumb_filename):
    """Try to extract first frame as thumbnail using Pillow (fallback)."""
    pass  # Handled by custom upload or default thumb


# ---------------------------------------------------------------------------
# Routes – Authentication
# ---------------------------------------------------------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')

        # First user becomes admin
        role = 'admin' if User.query.count() == 0 else 'user'
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f'Account created! Welcome, {username}!', 'success')
        login_user(user)
        return redirect(url_for('index'))
    return render_template('auth/register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password   = request.form.get('password', '')
        remember   = request.form.get('remember') == 'on'

        user = (User.query.filter_by(email=identifier).first() or
                User.query.filter_by(username=identifier).first())
        if user and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('Invalid credentials. Please try again.', 'danger')
    return render_template('auth/login.html')


@app.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ---------------------------------------------------------------------------
# Routes – Homepage & Trending
# ---------------------------------------------------------------------------
@app.route('/')
def index():
    page     = request.args.get('page', 1, type=int)
    category = request.args.get('category', '')
    query    = Video.query.order_by(Video.created_at.desc())
    if category:
        query = query.filter_by(category=category)
    videos = query.paginate(page=page, per_page=app.config['VIDEOS_PER_PAGE'],
                            error_out=False)
    return render_template('index.html', videos=videos,
                           categories=CATEGORIES, selected_category=category)


@app.route('/trending')
def trending():
    page   = request.args.get('page', 1, type=int)
    videos = Video.query.order_by(Video.views.desc()).paginate(
        page=page, per_page=app.config['VIDEOS_PER_PAGE'], error_out=False)
    return render_template('trending.html', videos=videos)


# ---------------------------------------------------------------------------
# Routes – Search
# ---------------------------------------------------------------------------
@app.route('/search')
def search():
    q    = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    if q:
        videos = Video.query.filter(
            Video.title.ilike(f'%{q}%') | Video.description.ilike(f'%{q}%')
        ).order_by(Video.created_at.desc()).paginate(
            page=page, per_page=app.config['VIDEOS_PER_PAGE'], error_out=False)
    else:
        videos = Video.query.paginate(page=page,
                                      per_page=app.config['VIDEOS_PER_PAGE'],
                                      error_out=False)
    return render_template('search/results.html', videos=videos, query=q)


# ---------------------------------------------------------------------------
# Routes – Video
# ---------------------------------------------------------------------------
@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        title       = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category    = request.form.get('category', 'General')
        video_file  = request.files.get('video')
        thumb_file  = request.files.get('thumbnail')

        if not title:
            flash('Title is required.', 'danger')
            return render_template('video/upload.html', categories=CATEGORIES)
        if not video_file or not allowed_video(video_file.filename):
            flash('Please upload a valid video file (mp4, webm, ogg, mov).', 'danger')
            return render_template('video/upload.html', categories=CATEGORIES)

        # Save video
        ext         = video_file.filename.rsplit('.', 1)[1].lower()
        vid_name    = f"{uuid.uuid4().hex}.{ext}"
        video_path  = os.path.join(app.config['UPLOAD_FOLDER'], vid_name)
        video_file.save(video_path)

        # Save thumbnail
        thumb_name = 'default_thumb.png'
        if thumb_file and allowed_image(thumb_file.filename):
            t_ext      = thumb_file.filename.rsplit('.', 1)[1].lower()
            thumb_name = f"{uuid.uuid4().hex}.{t_ext}"
            thumb_path = os.path.join(app.config['THUMBNAIL_FOLDER'], thumb_name)
            img = Image.open(thumb_file)
            img.thumbnail((640, 360))
            img.save(thumb_path)

        video = Video(title=title, description=description, filename=vid_name,
                      thumbnail=thumb_name, category=category,
                      user_id=current_user.id)
        db.session.add(video)
        db.session.commit()
        flash('Video uploaded successfully!', 'success')
        return redirect(url_for('watch', video_id=video.id))

    return render_template('video/upload.html', categories=CATEGORIES)


@app.route('/watch/<int:video_id>')
def watch(video_id):
    video = Video.query.get_or_404(video_id)
    video.views += 1
    db.session.commit()

    # AI-Enhanced Recommendations
    recommended = ai_service.get_related_videos(video, limit=10)
    
    comments = Comment.query.filter_by(video_id=video_id).order_by(Comment.created_at.desc()).all()
    liked = False
    if current_user.is_authenticated:
        liked = Like.query.filter_by(user_id=current_user.id, video_id=video_id).first() is not None
    
    return render_template('video/watch.html', video=video, comments=comments, 
                           liked=liked, recommended=recommended)


@app.route('/video/edit/<int:video_id>', methods=['GET', 'POST'])
@login_required
def edit_video(video_id):
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id and not current_user.is_admin:
        abort(403)

    if request.method == 'POST':
        video.title       = request.form.get('title', video.title).strip()
        video.description = request.form.get('description', video.description).strip()
        video.category    = request.form.get('category', video.category)

        thumb_file = request.files.get('thumbnail')
        if thumb_file and allowed_image(thumb_file.filename):
            t_ext      = thumb_file.filename.rsplit('.', 1)[1].lower()
            thumb_name = f"{uuid.uuid4().hex}.{t_ext}"
            thumb_path = os.path.join(app.config['THUMBNAIL_FOLDER'], thumb_name)
            img = Image.open(thumb_file)
            img.thumbnail((640, 360))
            img.save(thumb_path)
            video.thumbnail = thumb_name

        db.session.commit()
        flash('Video updated successfully!', 'success')
        return redirect(url_for('watch', video_id=video.id))

    return render_template('video/edit.html', video=video, categories=CATEGORIES)


@app.route('/video/delete/<int:video_id>', methods=['POST'])
@login_required
def delete_video(video_id):
    video = Video.query.get_or_404(video_id)
    if video.user_id != current_user.id and not current_user.is_admin:
        abort(403)

    # Remove file
    try:
        os.remove(os.path.join(app.config['UPLOAD_FOLDER'], video.filename))
    except FileNotFoundError:
        pass

    db.session.delete(video)
    db.session.commit()
    flash('Video deleted.', 'info')
    return redirect(url_for('dashboard'))


# ---------------------------------------------------------------------------
# Routes – Likes & Comments (AJAX)
# ---------------------------------------------------------------------------
@app.route('/like/<int:video_id>', methods=['POST'])
@login_required
def toggle_like(video_id):
    video = Video.query.get_or_404(video_id)
    existing = Like.query.filter_by(user_id=current_user.id,
                                    video_id=video_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        liked = False
    else:
        like = Like(user_id=current_user.id, video_id=video_id)
        db.session.add(like)
        db.session.commit()
        liked = True

    return jsonify({'liked': liked, 'count': video.like_count()})


@app.route('/comment/add/<int:video_id>', methods=['POST'])
@login_required
def add_comment(video_id):
    video = Video.query.get_or_404(video_id)
    text = request.form.get('text')
    if not text:
        return jsonify({'error': 'Comment is empty'}), 400
    
    # AI Sentiment Analysis
    sentiment = ai_service.analyze_sentiment(text)
    
    comment = Comment(text=text, user_id=current_user.id, video_id=video_id, ai_sentiment=sentiment)
    db.session.add(comment)
    db.session.commit()
    
    return jsonify({
        'id': comment.id,
        'username': current_user.username,
        'text': comment.text,
        'sentiment': sentiment,
        'created_at': comment.created_at.strftime('%b %d, %Y')
    })


@app.route('/comment/delete/<int:comment_id>', methods=['POST'])
@login_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    if comment.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    db.session.delete(comment)
    db.session.commit()
    return jsonify({'success': True})


# ---------------------------------------------------------------------------
# Routes – Creator Dashboard
# ---------------------------------------------------------------------------
@app.route('/dashboard')
@login_required
def dashboard():
    videos = Video.query.filter_by(user_id=current_user.id)\
                        .order_by(Video.created_at.desc()).all()
    return render_template('dashboard/creator.html', videos=videos)


# ---------------------------------------------------------------------------
# Routes – Admin Panel
# ---------------------------------------------------------------------------
@app.route('/admin')
@login_required
@admin_required
def admin_panel():
    users          = User.query.order_by(User.created_at.desc()).all()
    videos         = Video.query.order_by(Video.created_at.desc()).all()
    total_users    = User.query.count()
    total_videos   = Video.query.count()
    total_views    = db.session.query(db.func.sum(Video.views)).scalar() or 0
    total_comments = Comment.query.count()
    total_likes    = Like.query.count()
    return render_template('admin/panel.html', users=users, videos=videos,
                           total_users=total_users, total_videos=total_videos,
                           total_views=total_views, total_comments=total_comments,
                           total_likes=total_likes)


@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete your own account.", 'danger')
        return redirect(url_for('admin_panel'))
    db.session.delete(user)
    db.session.commit()
    flash(f'User "{user.username}" deleted.', 'info')
    return redirect(url_for('admin_panel'))


@app.route('/admin/delete_video/<int:video_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_video(video_id):
    video = Video.query.get_or_404(video_id)
    try:
        os.remove(os.path.join(app.config['UPLOAD_FOLDER'], video.filename))
    except FileNotFoundError:
        pass
    db.session.delete(video)
    db.session.commit()
    flash('Video deleted by admin.', 'info')
    return redirect(url_for('admin_panel'))


# ---------------------------------------------------------------------------
# REST API Endpoints
# ---------------------------------------------------------------------------
@app.route('/api/videos')
def api_videos():
    page   = request.args.get('page', 1, type=int)
    limit  = request.args.get('limit', 12, type=int)
    videos = Video.query.order_by(Video.created_at.desc()).paginate(
        page=page, per_page=limit, error_out=False)
    return jsonify({
        'total': videos.total,
        'pages': videos.pages,
        'page':  videos.page,
        'videos': [{
            'id':          v.id,
            'title':       v.title,
            'description': v.description,
            'thumbnail':   v.thumbnail,
            'views':       v.views,
            'likes':       v.like_count(),
            'uploader':    v.uploader.username,
            'category':    v.category,
            'created_at':  v.created_at.isoformat()
        } for v in videos.items]
    })


@app.route('/api/video/<int:video_id>')
def api_video(video_id):
    v = Video.query.get_or_404(video_id)
    return jsonify({
        'id':          v.id,
        'title':       v.title,
        'description': v.description,
        'filename':    v.filename,
        'thumbnail':   v.thumbnail,
        'views':       v.views,
        'likes':       v.like_count(),
        'comments':    [{'text': c.text, 'user': c.author.username,
                         'created_at': c.created_at.isoformat()}
                        for c in v.comments],
        'uploader':    v.uploader.username,
        'category':    v.category,
        'created_at':  v.created_at.isoformat()
    })


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------
@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(413)
def too_large(e):
    flash('File is too large. Maximum size is 500 MB.', 'danger')
    return redirect(url_for('upload'))


# ---------------------------------------------------------------------------
# CLI – Initialize Database
# ---------------------------------------------------------------------------
@app.cli.command('init-db')
def init_db():
    db.create_all()
    print('Database initialized.')


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------
# AI API Endpoints
@app.route('/api/ai/generate-description', methods=['POST'])
@login_required
def ai_generate_description():
    data = request.json
    title = data.get('title', '')
    category = data.get('category', '')
    
    if not title:
        return jsonify({'error': 'Title is required'}), 400
        
    description = ai_service.generate_description(title, category)
    return jsonify({'description': description})

# ---- Database and Folder Initialization ----
with app.app_context():
    # Ensure folders exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['THUMBNAIL_FOLDER'], exist_ok=True)
    
    db.create_all()
    # Create a default admin if none exists
    if not User.query.filter_by(role='admin').first():
        admin = User(username='admin', email='admin@example.com', role='admin')
        admin.set_password('Admin@1234')
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: admin / Admin@1234")

if __name__ == '__main__':
    # Render deployment configuration
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
