from flask import Flask, jsonify, request
from flask_cors import CORS
import json
from datetime import datetime
import os
import colorsys
import re
import joblib

app = Flask(__name__)
CORS(app)

# Store animation data
animation_data = {
    "status": "running",
    "frame_count": 0,
    "animations": []
}

LIKES_FILE = os.path.join(os.path.dirname(__file__), 'liked_configs.json')
NEXT_BEST_MODEL_FILE = os.path.join(os.path.dirname(__file__), 'next_best_model.joblib')
HEX_COLOR_RE = re.compile(r'^#?[0-9A-Fa-f]{6}$')
NEXT_BEST_MODEL_CACHE = None


def _load_likes():
    if not os.path.exists(LIKES_FILE):
        return []
    try:
        with open(LIKES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save_likes(likes):
    with open(LIKES_FILE, 'w', encoding='utf-8') as f:
        json.dump(likes, f, indent=2)


def _normalize_hex_color(hex_str):
    if not isinstance(hex_str, str) or not HEX_COLOR_RE.match(hex_str):
        raise ValueError('primary_color_hex must be a valid 6-digit hex color')
    normalized = hex_str if hex_str.startswith('#') else f'#{hex_str}'
    return normalized.lower()


def _hex_to_rgb_hsl(hex_color):
    hex_value = hex_color.lstrip('#')
    r = int(hex_value[0:2], 16)
    g = int(hex_value[2:4], 16)
    b = int(hex_value[4:6], 16)
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    h, l, s = colorsys.rgb_to_hls(rf, gf, bf)
    return {
        "rgb": {"r": r, "g": g, "b": b},
        "hsl": {
            "h": round(h * 360.0, 4),
            "s": round(s, 6),
            "l": round(l, 6)
        }
    }


def _rgb_to_hex(r, g, b):
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}"


def _load_next_best_model():
    global NEXT_BEST_MODEL_CACHE
    if NEXT_BEST_MODEL_CACHE is not None:
        return NEXT_BEST_MODEL_CACHE
    if not os.path.exists(NEXT_BEST_MODEL_FILE):
        return None
    try:
        NEXT_BEST_MODEL_CACHE = joblib.load(NEXT_BEST_MODEL_FILE)
    except Exception:
        NEXT_BEST_MODEL_CACHE = None
    return NEXT_BEST_MODEL_CACHE


def _most_common_value(values):
    if not values:
        return None
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return max(counts.items(), key=lambda item: item[1])[0]


def _filter_likes_by_user(likes, user_id):
    if not user_id:
        return likes
    return [like for like in likes if like.get('user_id') == user_id]

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/animation/status', methods=['GET'])
def get_animation_status():
    """Get current animation status"""
    return jsonify(animation_data)

@app.route('/api/animation/update', methods=['POST'])
def update_animation():
    """Update animation data from frontend"""
    data = request.get_json()
    animation_data['frame_count'] = data.get('frame_count', 0)
    animation_data['timestamp'] = datetime.now().isoformat()
    return jsonify({"message": "Animation data updated", "data": animation_data})

@app.route('/api/animation/add', methods=['POST'])
def add_animation():
    """Add a new animation configuration"""
    data = request.get_json()
    animation_config = {
        "id": len(animation_data['animations']) + 1,
        "name": data.get('name', 'Animation'),
        "type": data.get('type', 'rotation'),
        "speed": data.get('speed', 0.01),
        "color": data.get('color', '0x00ff88'),
        "created_at": datetime.now().isoformat()
    }
    animation_data['animations'].append(animation_config)
    return jsonify({"message": "Animation added", "animation": animation_config}), 201

@app.route('/api/animation/list', methods=['GET'])
def list_animations():
    """List all animations"""
    return jsonify(animation_data['animations'])

@app.route('/api/animation/<int:animation_id>', methods=['GET'])
def get_animation(animation_id):
    """Get a specific animation by ID"""
    for anim in animation_data['animations']:
        if anim['id'] == animation_id:
            return jsonify(anim)
    return jsonify({"error": "Animation not found"}), 404

@app.route('/api/animation/<int:animation_id>', methods=['DELETE'])
def delete_animation(animation_id):
    """Delete an animation"""
    global animation_data
    animation_data['animations'] = [a for a in animation_data['animations'] if a['id'] != animation_id]
    return jsonify({"message": "Animation deleted"})


@app.route('/api/likes', methods=['POST'])
def create_like():
    """Persist a liked frontend configuration for future ML training."""
    data = request.get_json(silent=True) or {}

    try:
        num_cubes = int(data.get('num_cubes'))
    except (TypeError, ValueError):
        return jsonify({"error": "num_cubes must be an integer"}), 400

    if num_cubes < 1 or num_cubes > 100:
        return jsonify({"error": "num_cubes must be between 1 and 100"}), 400

    try:
        primary_color_hex = _normalize_hex_color(data.get('primary_color_hex'))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        rotation_speed = float(data.get('rotation_speed', 0.02))
    except (TypeError, ValueError):
        return jsonify({"error": "rotation_speed must be numeric"}), 400

    try:
        frame_count = int(data.get('frame_count', 0))
    except (TypeError, ValueError):
        return jsonify({"error": "frame_count must be an integer"}), 400

    user_id = data.get('user_id')
    if user_id is not None and not isinstance(user_id, str):
        return jsonify({"error": "user_id must be a string"}), 400

    if isinstance(user_id, str):
        user_id = user_id.strip()
        if len(user_id) == 0:
            user_id = None
        elif len(user_id) > 128:
            return jsonify({"error": "user_id is too long"}), 400

    color_features = _hex_to_rgb_hsl(primary_color_hex)
    likes = _load_likes()

    like_record = {
        "id": len(likes) + 1,
        "timestamp": datetime.utcnow().isoformat() + 'Z',
        "user_id": user_id,
        "num_cubes": num_cubes,
        "primary_color_hex": primary_color_hex,
        "primary_color_rgb": color_features["rgb"],
        "primary_color_hsl": color_features["hsl"],
        "rotation_speed": rotation_speed,
        "frame_count": frame_count,
        "source": "web"
    }

    likes.append(like_record)
    _save_likes(likes)
    return jsonify({"message": "Like logged", "like": like_record}), 201


@app.route('/api/likes', methods=['GET'])
def list_likes():
    """Return liked configurations, optional ?limit=N for recent entries."""
    likes = _load_likes()
    limit_raw = request.args.get('limit')

    if limit_raw:
        try:
            limit = max(1, int(limit_raw))
            likes = likes[-limit:]
        except ValueError:
            return jsonify({"error": "limit must be an integer"}), 400

    return jsonify({"count": len(likes), "likes": likes})


@app.route('/api/preferences/load', methods=['POST'])
def load_preferences():
    """Suggest preferred cubes/color using historical likes and optional user scope."""
    data = request.get_json(silent=True) or {}
    likes = _load_likes()

    user_id = data.get('user_id')
    if user_id is not None and not isinstance(user_id, str):
        return jsonify({"error": "user_id must be a string"}), 400
    if isinstance(user_id, str):
        user_id = user_id.strip() or None

    num_cubes = None
    if data.get('num_cubes') is not None:
        try:
            num_cubes = int(data.get('num_cubes'))
        except (TypeError, ValueError):
            return jsonify({"error": "num_cubes must be an integer"}), 400

    primary_color_hex = None
    if data.get('primary_color_hex'):
        try:
            primary_color_hex = _normalize_hex_color(data.get('primary_color_hex'))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    scoped_likes = _filter_likes_by_user(likes, user_id)
    pool = scoped_likes if scoped_likes else likes
    source = 'user' if scoped_likes else 'global'

    suggested_color = None
    suggested_num_cubes = None

    if num_cubes is not None:
        matching_for_color = [
            like.get('primary_color_hex') for like in pool if like.get('num_cubes') == num_cubes
        ]
        suggested_color = _most_common_value(matching_for_color)

    if primary_color_hex is not None:
        matching_for_cubes = [
            like.get('num_cubes') for like in pool if like.get('primary_color_hex') == primary_color_hex
        ]
        suggested_num_cubes = _most_common_value(matching_for_cubes)

    # Fallback to last known preference when direct cross-feature matches are missing.
    if (suggested_color is None or suggested_num_cubes is None) and pool:
        last_like = pool[-1]
        if suggested_color is None:
            suggested_color = last_like.get('primary_color_hex')
        if suggested_num_cubes is None:
            suggested_num_cubes = last_like.get('num_cubes')

    return jsonify({
        "user_id": user_id,
        "source": source,
        "dataset_size": len(pool),
        "input": {
            "num_cubes": num_cubes,
            "primary_color_hex": primary_color_hex
        },
        "preference": {
            "suggested_num_cubes": suggested_num_cubes,
            "suggested_primary_color_hex": suggested_color
        }
    })


@app.route('/api/preferences/next-best', methods=['POST'])
def next_best_preference():
    """Predict the next likely preference using the trained model if available."""
    data = request.get_json(silent=True) or {}

    try:
        num_cubes = int(data.get('num_cubes'))
    except (TypeError, ValueError):
        return jsonify({"error": "num_cubes must be an integer"}), 400

    if num_cubes < 1 or num_cubes > 100:
        return jsonify({"error": "num_cubes must be between 1 and 100"}), 400

    try:
        primary_color_hex = _normalize_hex_color(data.get('primary_color_hex'))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        rotation_speed = float(data.get('rotation_speed', 0.02))
    except (TypeError, ValueError):
        return jsonify({"error": "rotation_speed must be numeric"}), 400

    model_artifact = _load_next_best_model()
    if not model_artifact:
        return jsonify({
            "message": "Model not trained yet. Train backend/next_best_model.joblib first.",
            "next_best": None,
            "source": "unavailable"
        }), 503

    rgb = _hex_to_rgb_hsl(primary_color_hex)["rgb"]
    x = [[
        float(num_cubes),
        float(rgb["r"]),
        float(rgb["g"]),
        float(rgb["b"]),
        float(rotation_speed),
    ]]

    model = model_artifact["model"]
    prediction = model.predict(x)[0]

    next_num_cubes = int(round(prediction[0]))
    next_num_cubes = max(1, min(64, next_num_cubes))

    next_r = max(0, min(255, int(round(prediction[1]))))
    next_g = max(0, min(255, int(round(prediction[2]))))
    next_b = max(0, min(255, int(round(prediction[3]))))

    next_color_hex = _rgb_to_hex(next_r, next_g, next_b)
    next_color_features = _hex_to_rgb_hsl(next_color_hex)

    return jsonify({
        "source": "ml",
        "input": {
            "num_cubes": num_cubes,
            "primary_color_hex": primary_color_hex,
            "rotation_speed": rotation_speed,
        },
        "next_best": {
            "suggested_num_cubes": next_num_cubes,
            "suggested_primary_color_hex": next_color_hex,
            "suggested_primary_color_rgb": next_color_features["rgb"],
            "suggested_primary_color_hsl": next_color_features["hsl"],
        },
        "model_metadata": model_artifact.get("metadata", {}),
    })

if __name__ == '__main__':
    # Use port 5001 to avoid conflicts with other services on 5000
    app.run(debug=True, host='0.0.0.0', port=5001)
