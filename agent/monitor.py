import os
import json
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from agent.database import db, Resource
from agent.config import Config

class NewResourceHandler(FileSystemEventHandler):
    def __init__(self, app):
        self.app = app

    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.json'):
            self.process_file(event.src_path)

    def process_file(self, file_path):
        with self.app.app_context():
            # Skip templates or non-data files if any
            if 'template' in file_path:
                return

            # Check if already in DB
            relative_path = os.path.relpath(file_path, Config.DATA_PATH)
            if Resource.query.filter_by(file_path=relative_path).first():
                return

            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                
                # Basic validation based on awesome-appsec template
                if all(k in data for k in ('name', 'url')):
                    # Extract category and type from path
                    # data/Category/ResourceType/xxxx.json
                    parts = relative_path.split(os.sep)
                    category = parts[0] if len(parts) > 0 else 'Unknown'
                    resource_type = parts[1] if len(parts) > 1 else 'Unknown'

                    resource = Resource(
                        file_path=relative_path,
                        name=data['name'],
                        url=data['url'],
                        category=category,
                        resource_type=resource_type
                    )
                    db.session.add(resource)
                    db.session.commit()
                    print(f"Discovered new resource: {resource.name}")
            except Exception as e:
                print(f"Error processing {file_path}: {e}")

def start_monitoring(app):
    observer = Observer()
    handler = NewResourceHandler(app)
    observer.schedule(handler, Config.DATA_PATH, recursive=True)
    observer.start()
    return observer

def scan_existing(app):
    with app.app_context():
        for root, dirs, files in os.walk(Config.DATA_PATH):
            for file in files:
                if file.endswith('.json'):
                    full_path = os.path.join(root, file)
                    handler = NewResourceHandler(app)
                    handler.process_file(full_path)
