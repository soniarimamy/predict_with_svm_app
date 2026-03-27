import os
import time
import base64
import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request

# charger .env
load_dotenv()

app = Flask(__name__)

# 🔗 URLs
BASE_URL = "https://localhost:8243/svm/1.0.0"
TOKEN_URL = "https://localhost:9443/oauth2/token"

# Credentials depuis .env
CONSUMER_KEY = os.getenv("CONSUMER_KEY")
CONSUMER_SECRET = os.getenv("CONSUMER_SECRET")

# Cache token
token_cache = { "access_token": None, "expires_at": 0 }

# Fonction pour générer token
def generate_token():
    credentials = f"{CONSUMER_KEY}:{CONSUMER_SECRET}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    headers = {
        "Authorization": f"Basic {encoded_credentials}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {"grant_type": "client_credentials"}
    response = requests.post(TOKEN_URL, headers=headers, data=data, verify=False)
    if response.status_code == 200:
        token_data = response.json()
        access_token = token_data["access_token"]
        expires_in = token_data.get("expires_in", 3600)
        token_cache["access_token"] = access_token
        token_cache["expires_at"] = time.time() + expires_in - 60
        return access_token
    else:
        raise Exception(f"Erreur token: {response.text}")


# récupérer token avec cache
def get_token():
    if token_cache["access_token"] is None or time.time() > token_cache["expires_at"]:
        return generate_token()
    return token_cache["access_token"]


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None
    if request.method == "POST":
        mot = request.form.get("mot")
        try:
            token = get_token()
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            # appel orchestrate
            response = requests.post(
                f"{BASE_URL}/orchestrate",
                json={"mot": mot},
                headers=headers,
                verify=False
            )
            if response.status_code == 200:
                result = response.json()
            else:
                error = f"Erreur API: {response.text}"
            # récupérer graphe
            graph = requests.get(
                f"{BASE_URL}/show_perf_as_graph",
                headers=headers,
                verify=False
            )
            if graph.status_code == 200:
                with open("static/graph.png", "wb") as f:
                    f.write(graph.content)
            else:
                error = "Erreur récupération graphe"
        except Exception as e:
            error = str(e)
    return render_template("index.html", result=result, error=error)


if __name__ == "__main__":
    app.run(debug=True)
