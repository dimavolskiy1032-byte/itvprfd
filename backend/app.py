# TaskFlow — учебная версия API
import logging
import os
from pathlib import Path

from sqlalchemy.exc import IntegrityError
from flask import Flask, jsonify, request

from auth import auth_bp, bcrypt
from models import Comment, Project, Task, db

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("TASKFLOW_DB", "sqlite:///taskflow.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)
bcrypt.init_app(app)
app.register_blueprint(auth_bp)


def init_database():
    with app.app_context():
        db.create_all()
        script = Path(__file__).with_name("schema.sql").read_text(
            encoding="utf-8"
        )
        connection = db.engine.raw_connection()
        try:
            connection.executescript(script)
            connection.commit()
        finally:
            connection.close()


Path(app.instance_path).mkdir(exist_ok=True)
init_database()
log = logging.FileHandler(Path(app.instance_path) / "app.log", encoding="utf-8")
log.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
app.logger.setLevel(logging.INFO)
app.logger.addHandler(log)
app.logger.info("TaskFlow started")


@app.errorhandler(404)
def missing(_):
    app.logger.info("Route not found")
    return jsonify(error="not found"), 404


@app.errorhandler(500)
def failed(_):
    db.session.rollback()
    app.logger.error("Internal server error")
    return jsonify(error="internal server error"), 500


ALLOWED_STATUSES = ("open", "in_progress", "done")


def task_to_dict(task):
    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "project_id": task.project_id,
    }


def error(message, status):
    return jsonify({"error": message}), status


@app.get("/tasks")
def get_tasks():
    tasks = Task.query.order_by(Task.id).all()
    return jsonify([task_to_dict(task) for task in tasks])


@app.get("/tasks/<int:task_id>")
def get_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return error("task not found", 404)
    return jsonify(task_to_dict(task))


@app.post("/tasks")
def create_task():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("title"), str):
        return error("title is required", 400)

    title = data["title"].strip()
    status = data.get("status", "open")
    project_id = data.get("project_id")
    if not title or len(title) > 200:
        return error("title is required", 400)
    if status not in ALLOWED_STATUSES:
        return error("invalid status", 400)
    if type(project_id) is not int or db.session.get(Project, project_id) is None:
        return error("project not found", 400)

    task = Task(title=title, status=status, project_id=project_id)
    db.session.add(task)
    db.session.commit()
    return jsonify(task_to_dict(task)), 201


@app.put("/tasks/<int:task_id>")
def update_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return error("task not found", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return error("JSON body is required", 400)

    if "title" in data:
        if not isinstance(data["title"], str) or len(data["title"].strip()) > 200 or not data["title"].strip():
            return error("title must not be empty", 400)
        task.title = data["title"].strip()

    if "status" in data:
        if data["status"] not in ALLOWED_STATUSES:
            return error("invalid status", 400)
        task.status = data["status"]

    if "project_id" in data:
        if type(data["project_id"]) is not int or db.session.get(Project, data["project_id"]) is None:
            return error("project not found", 400)
        task.project_id = data["project_id"]

    db.session.commit()
    return jsonify(task_to_dict(task))


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return error("task not found", 404)

    db.session.delete(task)
    db.session.commit()
    return "", 204


@app.post("/projects")
def create_project():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    name = data["name"].strip() if isinstance(data.get("name"), str) else ""
    if not name or len(name) > 120:
        return error("name is required", 400)
    project = Project(name=name)
    db.session.add(project)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("project already exists", 409)
    return jsonify({"id": project.id, "name": project.name}), 201


@app.get("/projects/<int:project_id>/tasks")
def project_tasks(project_id):
    project = db.session.get(Project, project_id)
    if project is None:
        return error("project not found", 404)
    return jsonify([task_to_dict(task) for task in project.tasks])


@app.post("/tasks/<int:task_id>/comments")
def add_comment(task_id):
    task = db.session.get(Task, task_id)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    text = data["text"].strip() if isinstance(data.get("text"), str) else ""
    if task is None:
        return error("task not found", 404)
    if not text or len(text) > 300:
        return error("text is required", 400)
    comment = Comment(text=text, task_id=task_id)
    db.session.add(comment)
    db.session.commit()
    return jsonify({"id": comment.id, "text": comment.text}), 201


@app.get("/tasks/<int:task_id>/comments")
def get_comments(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return error("task not found", 404)
    return jsonify([{"id": c.id, "text": c.text} for c in task.comments])


if __name__ == "__main__":
    app.run()
