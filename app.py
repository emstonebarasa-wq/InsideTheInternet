from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL',)

db = os.SQLAlchemy(app)

@app.route('/')
def home():
    return "<h1>Inside the Internet</h1><p>Now running with Flask!</p>"

if __name__ == '__main__':
    app.run(debug=True)