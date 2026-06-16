from flask import session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect
import sqlite3
import os
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "123456789"

UPLOAD_FOLDER = 'static/img/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def unique_upload_filename(filename):
    return f"{uuid.uuid4()}_{secure_filename(filename)}"


def password_matches(stored_password, entered_password):
    if not stored_password:
        return False

    try:
        if check_password_hash(stored_password, entered_password):
            return True
    except ValueError:
        pass

    return stored_password == entered_password

# Home Route
@app.route("/")
def home():
    search_query = request.args.get("q", "").strip()
    search_term = f"%{search_query.lower()}%" if search_query else None

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    if search_term:
        cursor.execute("""
            SELECT projects.*, users.name as author_name,
                   COUNT(likes.id) as like_count
            FROM projects
            JOIN users ON projects.user_id = users.id
            LEFT JOIN likes ON projects.id = likes.project_id
            WHERE LOWER(projects.title) LIKE ?
               OR LOWER(projects.tech_stack) LIKE ?
            GROUP BY projects.id
            ORDER BY projects.created_at DESC
        """, (search_term, search_term))
    else:
        cursor.execute("""
            SELECT projects.*, users.name as author_name,
                   COUNT(likes.id) as like_count
            FROM projects
            JOIN users ON projects.user_id = users.id
            LEFT JOIN likes ON projects.id = likes.project_id
            GROUP BY projects.id
            ORDER BY projects.created_at DESC
        """)
    projects = cursor.fetchall()

    cursor.execute("""
        SELECT projects.*, users.name as author_name,
               COUNT(likes.id) as like_count
        FROM projects
        JOIN users ON projects.user_id = users.id
        LEFT JOIN likes ON projects.id = likes.project_id
        GROUP BY projects.id
        ORDER BY like_count DESC
        LIMIT 3
    """)
    top_projects = cursor.fetchall()

    liked_projects = []
    if session.get("user_id"):
        cursor.execute("SELECT project_id FROM likes WHERE user_id=?",
                       (session["user_id"],))
        liked_projects = [row[0] for row in cursor.fetchall()]

    conn.close()

    demo_projects = [
        {
            "title": "TaskFlow Pro",
            "description": "A modern task management app with real-time collaboration, AI-powered prioritization and team analytics dashboard.",
            "tech_stack": ["React", "Node.js", "MongoDB"],
            "category": "web",
            "image": "project1.jpg",
            "author": "Sarah Chen",
            "likes": 142
        },
        {
            "title": "VisionAI Detector",
            "description": "Real-time object detection system using deep learning for smart security and surveillance applications.",
            "tech_stack": ["Python", "TensorFlow", "OpenCV"],
            "category": "ai",
            "image": "project2.jpg",
            "author": "Marcus Lee",
            "likes": 98
        },
        {
            "title": "FitTracker Mobile",
            "description": "Cross-platform fitness tracking app with personalized workout plans, nutrition logging and social challenges.",
            "tech_stack": ["React Native", "Firebase", "Redux"],
            "category": "mobile",
            "image": "project3.jpg",
            "author": "Emma Davis",
            "likes": 76
        },
        {
            "title": "EduConnect Platform",
            "description": "Online learning platform connecting students with expert tutors for live sessions and personalized education paths.",
            "tech_stack": ["Vue.js", "Django", "PostgreSQL"],
            "category": "web",
            "image": "project4.jpg",
            "author": "James Wilson",
            "likes": 201
        },
        {
            "title": "DesignSystem UI Kit",
            "description": "Comprehensive design system with 200+ accessible components, dark mode support and Figma integration.",
            "tech_stack": ["Figma", "React", "Storybook"],
            "category": "design",
            "image": "project5.jpg",
            "author": "Aisha Patel",
            "likes": 315
        },
        {
            "title": "ChatBot Framework",
            "description": "Open-source conversational AI framework with advanced NLP, multi-language support and context management.",
            "tech_stack": ["Python", "NLP", "FastAPI"],
            "category": "ai",
            "image": "project6.jpg",
            "author": "David Kim",
            "likes": 189
        },
        {
            "title": "CryptoTrack Dashboard",
            "description": "Real-time cryptocurrency portfolio tracker with price alerts, market analysis and beautiful data visualizations.",
            "tech_stack": ["Next.js", "Chart.js", "WebSocket"],
            "category": "web",
            "image": "project1.jpg",
            "author": "Ryan Park",
            "likes": 267
        },
    ]

    if search_query:
        demo_projects = [
            project for project in demo_projects
            if search_query.lower() in project["title"].lower()
            or any(search_query.lower() in tech.lower() for tech in project["tech_stack"])
        ]

    return render_template("index.html",
                         username=session.get("user_name"),
                         projects=projects,
                         top_projects=top_projects,
                         liked_projects=liked_projects,
                         demo_projects=demo_projects,
                         logged_in=bool(session.get("user_id")),
                         search_query=search_query)
# Signup Route
@app.route("/signup", methods=["POST"])
def signup():
    try:
        name = request.form["fullname"]
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        print(f"Signup attempt: {name}, {email}")

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        existing_user = cursor.fetchone()
        if existing_user:
            conn.close()
            flash("That email is already registered. Please log in.", "error")
            print("Email already exists!")
            return redirect("/#signupModal")

        hashed_password = generate_password_hash(password)
        cursor.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                   (name, email, hashed_password))
        conn.commit()
        conn.close()

        session["user_id"] = cursor.lastrowid
        session["user_name"] = name
        flash("Account created successfully! You are now logged in.", "success")
        print("Signup successful!")
        return redirect("/")

    except Exception as e:
        print(f"SIGNUP ERROR: {e}")
        return f"Error: {e}"

# Login Route
@app.route("/login", methods=["POST"])
def login():
    try:
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        print(f"Login attempt: {email}")

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and password_matches(user[3], password):
            session["user_id"] = user[0]
            session["user_name"] = user[1]
            flash("Logged in successfully!", "success")
            print(f"Login successful: {user[1]}")
            return redirect("/")
        else:
            flash("Invalid email or password.", "error")
            print("Login failed")
            return redirect("/#loginModal")

    except Exception as e:
        print(f"LOGIN ERROR: {e}")
        return f"Error: {e}"

# Logout Route
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect("/")

# Upload Project Route
@app.route("/upload-project", methods=["POST"])
def upload_project():
    if not session.get("user_id"):
        return redirect("/#loginModal")

    try:
        title = request.form["title"]
        description = request.form["description"]
        tech_stack = request.form["tech_stack"]
        category = request.form["category"]
        github_link = request.form.get("github_link", "")
        demo_link = request.form.get("demo_link", "")
        looking_for_collab = 1 if request.form.get("collab") else 0

        print(f"Uploading project: {title}")

        image_filename = "default.jpg"
        if 'thumbnail' in request.files:
            file = request.files['thumbnail']
            if file and allowed_file(file.filename):
                image_filename = unique_upload_filename(file.filename)
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO projects
            (user_id, title, description, tech_stack, category, image_filename, github_link, demo_link, looking_for_collab)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (session["user_id"], title, description, tech_stack, category,
              image_filename, github_link, demo_link, looking_for_collab))
        conn.commit()
        conn.close()

        flash("Project uploaded successfully!", "success")
        print("Project uploaded successfully!")
        return redirect("/")

    except Exception as e:
        print(f"UPLOAD ERROR: {e}")
        return f"Error: {e}"

# Profile Route
@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect("/#loginModal")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id=?", (session["user_id"],))
    user = cursor.fetchone()
    cursor.execute("SELECT * FROM projects WHERE user_id=? ORDER BY created_at DESC",
                   (session["user_id"],))
    user_projects = cursor.fetchall()
    total_projects = len(user_projects)
    collab_projects = sum(1 for project in user_projects if project[9])
    cursor.execute("""
        SELECT COUNT(likes.id)
        FROM likes
        JOIN projects ON likes.project_id = projects.id
        WHERE projects.user_id=?
    """, (session["user_id"],))
    total_likes = cursor.fetchone()[0] or 0
    # Get incoming collab requests
    cursor.execute("""
        SELECT collab_requests.*,
               users.name as sender_name,
               projects.title as project_title
        FROM collab_requests
        JOIN users ON collab_requests.sender_id = users.id
        JOIN projects ON collab_requests.project_id = projects.id
        WHERE collab_requests.owner_id=?
        ORDER BY collab_requests.created_at DESC
    """, (session["user_id"],))
    collab_requests = cursor.fetchall()

    # Get sent requests
    cursor.execute("""
        SELECT collab_requests.*,
               projects.title as project_title
        FROM collab_requests
        JOIN projects ON collab_requests.project_id = projects.id
        WHERE collab_requests.sender_id=?
        ORDER BY collab_requests.created_at DESC
    """, (session["user_id"],))
    sent_requests = cursor.fetchall()

    conn.close()
    return render_template("profile.html",
                         user=user,
                         projects=user_projects,
                         total_projects=total_projects,
                         total_likes=total_likes,
                         collab_projects=collab_projects,
                         collab_requests=collab_requests,
                         sent_requests=sent_requests)

# Edit Project Page
@app.route("/edit-project/<int:project_id>")
def edit_project(project_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects WHERE id=? AND user_id=?",
                   (project_id, session["user_id"]))
    project = cursor.fetchone()
    conn.close()

    if not project:
        return "Project not found or unauthorized!", 403

    return render_template("edit_project.html", project=project)

# Update Project Route
@app.route("/update-project/<int:project_id>", methods=["POST"])
def update_project(project_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    try:
        title = request.form["title"]
        description = request.form["description"]
        tech_stack = request.form["tech_stack"]
        category = request.form["category"]
        github_link = request.form.get("github_link", "")
        demo_link = request.form.get("demo_link", "")

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        if 'thumbnail' in request.files:
            file = request.files['thumbnail']
            if file and file.filename != '' and allowed_file(file.filename):
                image_filename = unique_upload_filename(file.filename)
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
                cursor.execute("""
                    UPDATE projects
                    SET title=?, description=?, tech_stack=?, category=?,
                        github_link=?, demo_link=?, image_filename=?
                    WHERE id=? AND user_id=?
                """, (title, description, tech_stack, category,
                      github_link, demo_link, image_filename,
                      project_id, session["user_id"]))
            else:
                cursor.execute("""
                    UPDATE projects
                    SET title=?, description=?, tech_stack=?, category=?,
                        github_link=?, demo_link=?
                    WHERE id=? AND user_id=?
                """, (title, description, tech_stack, category,
                      github_link, demo_link,
                      project_id, session["user_id"]))

        conn.commit()
        conn.close()
        print(f"Project {project_id} updated!")
        return redirect("/profile")

    except Exception as e:
        print(f"UPDATE ERROR: {e}")
        return f"Error: {e}"

# Delete Project Route
@app.route("/delete-project/<int:project_id>")
def delete_project(project_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM projects WHERE id=? AND user_id=?",
                   (project_id, session["user_id"]))
    conn.commit()
    conn.close()

    flash("Project deleted!", "success")
    print(f"Project {project_id} deleted!")
    return redirect("/profile")
# Like Project Route
@app.route("/like-project/<int:project_id>")
def like_project(project_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Check if already liked
    cursor.execute("SELECT * FROM likes WHERE user_id=? AND project_id=?",
                   (session["user_id"], project_id))
    existing_like = cursor.fetchone()

    if existing_like:
        # Unlike it
        cursor.execute("DELETE FROM likes WHERE user_id=? AND project_id=?",
                       (session["user_id"], project_id))
        print(f"Unliked project {project_id}")
    else:
        # Like it
        cursor.execute("INSERT INTO likes (user_id, project_id) VALUES (?, ?)",
                       (session["user_id"], project_id))
        print(f"Liked project {project_id}")

    conn.commit()
    conn.close()
    return redirect("/")
# View Single Project Page
@app.route("/project/<int:project_id>")
def view_project(project_id):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Get project details
    cursor.execute("""
        SELECT projects.*, users.name as author_name,
               COUNT(DISTINCT likes.id) as like_count
        FROM projects
        JOIN users ON projects.user_id = users.id
        LEFT JOIN likes ON projects.id = likes.project_id
        WHERE projects.id = ?
        GROUP BY projects.id
    """, (project_id,))
    project = cursor.fetchone()

    if not project:
        return "Project not found!", 404

    # Get comments
    cursor.execute("""
        SELECT comments.*, users.name as commenter_name
        FROM comments
        JOIN users ON comments.user_id = users.id
        WHERE comments.project_id = ?
        ORDER BY comments.created_at DESC
    """, (project_id,))
    comments = cursor.fetchall()

    # Check if current user liked this
    is_liked = False
    if session.get("user_id"):
        cursor.execute("SELECT * FROM likes WHERE user_id=? AND project_id=?",
                       (session["user_id"], project_id))
        is_liked = cursor.fetchone() is not None

    conn.close()
    return render_template("project.html",
                         project=project,
                         comments=comments,
                         is_liked=is_liked,
                         username=session.get("user_name"),
                         user_id=session.get("user_id"))

# Send Collaboration Request
@app.route("/send-collab-request/<int:project_id>", methods=["POST"])
def send_collab_request(project_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    message = request.form.get("message", "").strip()

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT user_id FROM projects WHERE id=?", (project_id,))
    project_owner = cursor.fetchone()

    if not project_owner:
        conn.close()
        return "Project not found!", 404

    owner_id = project_owner[0]

    if owner_id == session["user_id"]:
        conn.close()
        return redirect(f"/project/{project_id}")

    cursor.execute("""
        SELECT id FROM collab_requests
        WHERE project_id=? AND sender_id=? AND owner_id=? AND status='Pending'
    """, (project_id, session["user_id"], owner_id))
    existing_request = cursor.fetchone()

    if existing_request:
        conn.close()
        return redirect(f"/project/{project_id}")

    cursor.execute("""
        INSERT INTO collab_requests (project_id, sender_id, owner_id, message, status)
        VALUES (?, ?, ?, ?, 'Pending')
    """, (project_id, session["user_id"], owner_id, message))
    conn.commit()
    conn.close()

    flash("Collaboration request sent!", "success")

    return redirect(f"/project/{project_id}")

# Accept Collaboration Request
@app.route("/accept-collab-request/<int:request_id>", methods=["POST"])
def accept_collab_request(request_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE collab_requests
        SET status='Accepted'
        WHERE id=? AND owner_id=? AND status='Pending'
    """, (request_id, session["user_id"]))
    conn.commit()
    conn.close()

    flash("Collaboration request accepted!", "success")

    return redirect("/profile")

# Reject Collaboration Request
@app.route("/reject-collab-request/<int:request_id>", methods=["POST"])
def reject_collab_request(request_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE collab_requests
        SET status='Rejected'
        WHERE id=? AND owner_id=? AND status='Pending'
    """, (request_id, session["user_id"]))
    conn.commit()
    conn.close()

    flash("Collaboration request rejected.", "success")

    return redirect("/profile")

# Add Comment Route
@app.route("/add-comment/<int:project_id>", methods=["POST"])
def add_comment(project_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    comment_text = request.form.get("comment", "").strip()

    if comment_text:
        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO comments (project_id, user_id, comment)
            VALUES (?, ?, ?)
        """, (project_id, session["user_id"], comment_text))
        conn.commit()
        conn.close()
        flash("Comment added!", "success")
        print(f"Comment added to project {project_id}")

    return redirect(f"/project/{project_id}")

# Delete Comment Route
@app.route("/delete-comment/<int:comment_id>/<int:project_id>")
def delete_comment(comment_id, project_id):
    if not session.get("user_id"):
        return redirect("/#loginModal")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    # Only allow deleting your own comments
    cursor.execute("DELETE FROM comments WHERE id=? AND user_id=?",
                   (comment_id, session["user_id"]))
    conn.commit()
    conn.close()

    flash("Comment deleted!", "success")
    return redirect(f"/project/{project_id}")
    
if __name__ == "__main__":
    app.run(debug=True)