from flask import Flask, request, jsonify
from flask_cors import CORS
from services.ig_parser import extract_usernames, find_not_following_back

app = Flask(__name__)
CORS(app)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    if "followers" not in request.files or "following" not in request.files:
        return jsonify({"error": "Both 'followers' and 'following' files are required."}), 400

    followers_file = request.files["followers"]
    following_file = request.files["following"]

    try:
        followers = extract_usernames(followers_file)
        following = extract_usernames(following_file, key="relationships_following")
    except ValueError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        return jsonify({"error": f"Failed to parse files: {str(e)}"}), 422

    not_following_back = find_not_following_back(followers, following)

    return jsonify({
        "followers_count": len(followers),
        "following_count": len(following),
        "not_following_back_count": len(not_following_back),
        "not_following_back": sorted(not_following_back),
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)
