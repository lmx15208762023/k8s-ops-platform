from flask import Flask
import socket
app = Flask(__name__)
@app.route('/')
def index():
    return "Hello from K8s Ops Platform! Host: " + socket.gethostname()
app.run(host='0.0.0.0', port=5000)
