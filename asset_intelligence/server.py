"""Loopback-only synthetic replay; no uploads or machine control."""
import json
from pathlib import Path
from flask import Flask,abort,jsonify,request

def create_app(path=Path("runs/demo.json")):
    data=json.loads(path.read_text())
    if data.get("mode")!="synthetic":raise ValueError("Only generated synthetic demonstration is supported")
    app=Flask(__name__,static_folder="web",static_url_path="/static")
    @app.before_request
    def guard():
        if request.host.split(":")[0] not in {"localhost","127.0.0.1"}:abort(403)
    @app.after_request
    def security(response):
        response.headers["Content-Security-Policy"]="default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Cache-Control"]="no-store"
        return response
    @app.get("/")
    def index():return app.send_static_file("index.html")
    @app.get("/api/replay")
    def replay():
        return jsonify({**data,"assets":[{k:v for k,v in a.items() if k!="traces"} for a in data["assets"]]})
    @app.get("/api/trace/<asset>/<int:index>")
    def trace(asset,index):
        row=next((a for a in data["assets"] if a["id"]==asset),None)
        if row is None or str(index) not in row["traces"]:abort(404)
        return jsonify(row["traces"][str(index)])
    return app

if __name__=="__main__":create_app().run(host="127.0.0.1",port=8000,debug=False)
