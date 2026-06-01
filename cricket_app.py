from flask import Flask, render_template, request, jsonify
from cricket_responses import get_cricket_response

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("cricket.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True)
    user_message = data.get("message") if data else None
    if not user_message:
        return jsonify({"response": "Please type a message."}), 400

    try:
        response = get_cricket_response(user_message)
    except Exception as e:
        print(f"Chat error: {e}")
        return jsonify({"response": "Sorry, I cannot answer right now."}), 500

    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True, port=5001)
