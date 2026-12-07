
import json
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = BASE_DIR / "data" / "knowledge_base.json"


def load_knowledge_base():
    """Load the university facts from the JSON knowledge base."""
    with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


KNOWLEDGE = load_knowledge_base()


def generate_rooms():
    """Generate ECA and ECB room information from the stored floor rules."""
    rooms = []

    for building_id, room_range in KNOWLEDGE["room_ranges"].items():
        for number in range(
            room_range["first_number"],
            room_range["last_number"] + 1
        ):
            floor = None

            for floor_range in KNOWLEDGE["floor_ranges"]:
                if (
                    floor_range["first_number"]
                    <= number
                    <= floor_range["last_number"]
                ):
                    floor = floor_range["floor"]
                    break

            side = "Left" if number % 2 != 0 else "Right"

            rooms.append({
                "code": f"{building_id} {number:02d}",
                "building": building_id,
                "floor": floor,
                "side": side
            })

    rooms.extend(KNOWLEDGE["theatre_rooms"])

    return rooms


ROOMS = generate_rooms()


def normalize_text(text):
    """Make user questions easier to compare."""
    return re.sub(r"\s+", " ", text.strip().lower())


def find_room(question):
    """Identify a valid room code in the user's question."""
    text = question.upper()

    patterns = [
        r"\b(ECA|ECB)\s*[-]?\s*0*(\d{1,2})\b",
        r"\bTHEATRE\s*[-]?\s*0*(\d{1,2})\b"
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if not match:
            continue

        if pattern.startswith(r"\b(ECA"):
            building = match.group(1)
            number = int(match.group(2))

            if number < 1 or number > 20:
                return None

            room_code = f"{building} {number:02d}"

        else:
            number = int(match.group(1))

            if number < 1 or number > 4:
                return None

            room_code = f"Theatre {number}"

        for room in ROOMS:
            if room["code"] == room_code:
                return room

    return None


def find_building(question):
    """Identify a building using its name or known aliases."""
    text = normalize_text(question)

    for building in KNOWLEDGE["buildings"]:
        for alias in building["aliases"]:
            if normalize_text(alias) in text:
                return building

    return None


def get_route():
    """Return the stored walking directions."""
    return KNOWLEDGE["routes"]["steps"]


def answer_question(question):
    """Apply knowledge-based rules to answer a student's question."""

    if not question or not question.strip():
        return {
            "intent": "empty",
            "answer": "Please enter a question so I can help you.",
            "facts": [],
            "rules": []
        }

    text = normalize_text(question)

    # Rule 1: Questions about the starting point
    if any(word in text for word in [
        "start", "starting point", "begin", "where do i begin"
    ]):
        return {
            "intent": "starting_point",
            "answer": (
                "Your starting point is the University Library. "
                "MUST Navigator uses the library as the starting location "
                "for its prototype walking routes."
            ),
            "facts": ["Starting point: University Library"],
            "rules": ["START_POINT_RULE"]
        }

    # Rule 2: Questions about a specific room
    room = find_room(question)

    if room:
        return {
            "intent": "room_search",
            "answer": (
                f"{room['code']} is in {room['building']}. "
                f"It is allocated to the {room['floor']} "
                f"on the {room['side']} corridor in this prototype."
            ),
            "room": room,
            "building": room["building"],
            "facts": [
                f"Room: {room['code']}",
                f"Building: {room['building']}",
                f"Floor: {room['floor']}",
                f"Corridor: {room['side']}"
            ],
            "rules": [
                "ROOM_IDENTIFICATION_RULE",
                "FLOOR_ALLOCATION_RULE",
                "CORRIDOR_SIDE_RULE"
            ]
        }

    # Rule 3: Questions about walking directions
    if any(word in text for word in [
        "direction", "directions", "route", "how do i get",
        "how can i reach", "how do i reach", "navigate",
        "walking", "way to"
    ]):
        return {
            "intent": "route",
            "answer": (
                "The route starts at the University Library "
                "and follows the walking directions stored in the system."
            ),
            "route": get_route(),
            "facts": ["Route starts at the University Library"],
            "rules": ["ROUTE_RETRIEVAL_RULE"]
        }

    # Rule 4: Questions about a known building
    building = find_building(question)

    if building:
        building_id = building["id"]

        if building_id in KNOWLEDGE["room_ranges"]:
            room_count = (
                KNOWLEDGE["room_ranges"][building_id]["last_number"]
                - KNOWLEDGE["room_ranges"][building_id]["first_number"]
                + 1
            )
        elif building_id == "THEATRE":
            room_count = len(KNOWLEDGE["theatre_rooms"])
        else:
            room_count = 0

        return {
            "intent": "building_search",
            "answer": (
                f"{building['name']} is one of the destinations "
                f"available in MUST Navigator. "
                f"The prototype contains {room_count} room entries "
                f"for this building."
            ),
            "building": building,
            "facts": [
                f"Building: {building['name']}",
                f"Available room entries: {room_count}"
            ],
            "rules": ["BUILDING_IDENTIFICATION_RULE"]
        }

    # Rule 5: Unknown questions
    return {
        "intent": "unknown",
        "answer": (
            "I could not find enough information in my knowledge base "
            "to answer that question. Try asking about ECA, ECB, Theatre, "
            "a specific room, the starting point or walking directions."
        ),
        "facts": [],
        "rules": ["UNKNOWN_QUERY_RULE"]
    }


if __name__ == "__main__":
    print("MUST NAVIGATOR - INFERENCE ENGINE TEST")
    print("--------------------------------------")

    test_questions = [
        "Where is ECA 12?",
        "Find ECB 05",
        "Where is Theatre 3?",
        "Where do I start?",
        "Give me directions",
        "Tell me about Engineering Complex A",
        "Where is the cafeteria?"
    ]

    for question in test_questions:
        result = answer_question(question)

        print(f"\nQuestion: {question}")
        print(f"Intent: {result['intent']}")
        print(f"Answer: {result['answer']}")

        if "rules" in result:
            print(f"Rules applied: {', '.join(result['rules'])}")
