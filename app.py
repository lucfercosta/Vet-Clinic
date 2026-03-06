from flask import Flask
from routes import manage_routes

app = Flask(__name__)
app.secret_key = "flash_key"

manage_routes(app)

if __name__ == "__main__":
    app.run(debug=True)