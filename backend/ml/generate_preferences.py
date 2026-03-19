import argparse
import colorsys
import json
import os
import random
from datetime import datetime, timedelta

LIKES_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "liked_configs.json")


def _load_likes(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def _save_likes(path, likes):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(likes, f, indent=2)


def _clamp(value, low, high):
    return max(low, min(high, value))


def _rgb_to_hex(r, g, b):
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}"


def _rgb_to_hsl(r, g, b):
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    h, l, s = colorsys.rgb_to_hls(rf, gf, bf)
    return {
        "h": round(h * 360.0, 4),
        "s": round(s, 6),
        "l": round(l, 6),
    }


def _hsl_to_rgb(h, s, l):
    h_norm = (h % 360.0) / 360.0
    r, g, b = colorsys.hls_to_rgb(h_norm, l, s)
    return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))


def _random_persona(rng):
    personas = [
        {"name": "cool_low", "cube_center": 10, "hue_center": 210, "sat": 0.8, "light": 0.58, "speed": 0.017},
        {"name": "warm_mid", "cube_center": 18, "hue_center": 25, "sat": 0.9, "light": 0.54, "speed": 0.021},
        {"name": "violet_high", "cube_center": 30, "hue_center": 285, "sat": 0.75, "light": 0.56, "speed": 0.026},
        {"name": "green_mid", "cube_center": 22, "hue_center": 125, "sat": 0.78, "light": 0.5, "speed": 0.022},
    ]
    return rng.choice(personas)


def _next_state(rng, persona, prev_num, prev_h, prev_s, prev_l):
    # Random walk with gentle pull toward persona center.
    next_num = int(round(prev_num + rng.gauss(0, 3) + (persona["cube_center"] - prev_num) * 0.22))
    next_num = _clamp(next_num, 4, 48)

    next_h = prev_h + rng.gauss(0, 18) + (persona["hue_center"] - prev_h) * 0.18
    next_h = next_h % 360
    next_s = _clamp(prev_s + rng.gauss(0, 0.05) + (persona["sat"] - prev_s) * 0.20, 0.45, 1.0)
    next_l = _clamp(prev_l + rng.gauss(0, 0.04) + (persona["light"] - prev_l) * 0.20, 0.35, 0.75)

    speed = _clamp(persona["speed"] + rng.gauss(0, 0.004), 0.008, 0.045)
    return next_num, next_h, next_s, next_l, round(speed, 4)


def generate_synthetic_preferences(num_users, events_per_user, seed, likes_path):
    rng = random.Random(seed)
    likes = _load_likes(likes_path)
    next_id = (likes[-1]["id"] + 1) if likes else 1

    start_time = datetime.utcnow() - timedelta(days=30)

    for idx in range(1, num_users + 1):
        user_id = f"synthetic_user_{idx:04d}"
        persona = _random_persona(rng)

        # Start near persona center.
        num_cubes = _clamp(int(round(persona["cube_center"] + rng.gauss(0, 5))), 4, 48)
        hue = (persona["hue_center"] + rng.gauss(0, 25)) % 360
        sat = _clamp(persona["sat"] + rng.gauss(0, 0.08), 0.45, 1.0)
        light = _clamp(persona["light"] + rng.gauss(0, 0.08), 0.35, 0.75)

        for event in range(events_per_user):
            num_cubes, hue, sat, light, rotation_speed = _next_state(
                rng, persona, num_cubes, hue, sat, light
            )
            r, g, b = _hsl_to_rgb(hue, sat, light)
            event_time = start_time + timedelta(minutes=(idx * events_per_user + event) * 3)

            likes.append(
                {
                    "id": next_id,
                    "timestamp": event_time.isoformat() + "Z",
                    "user_id": user_id,
                    "num_cubes": num_cubes,
                    "primary_color_hex": _rgb_to_hex(r, g, b),
                    "primary_color_rgb": {"r": r, "g": g, "b": b},
                    "primary_color_hsl": _rgb_to_hsl(r, g, b),
                    "rotation_speed": rotation_speed,
                    "frame_count": rng.randint(60, 6000),
                    "source": "synthetic",
                    "persona": persona["name"],
                }
            )
            next_id += 1

    _save_likes(likes_path, likes)
    return likes


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic user preferences.")
    parser.add_argument("--num-users", type=int, default=1000, help="Number of synthetic users")
    parser.add_argument("--events-per-user", type=int, default=8, help="Likes per user")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--likes-path", default=LIKES_FILE, help="Path to liked_configs.json")
    args = parser.parse_args()

    likes = generate_synthetic_preferences(
        num_users=args.num_users,
        events_per_user=args.events_per_user,
        seed=args.seed,
        likes_path=args.likes_path,
    )

    print(
        f"Generated synthetic preferences for {args.num_users} users "
        f"({args.events_per_user} events/user). Total rows now: {len(likes)}"
    )


if __name__ == "__main__":
    main()

