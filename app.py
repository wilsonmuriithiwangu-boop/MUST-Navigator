
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from inference_engine import answer_question, ROOMS


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="MUST Navigator",
    page_icon="🧭",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #f5f7fb;
}
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}
h1, h2, h3 {
    color: #12345a;
}
div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# APPLICATION DATA
# =========================================================

BUILDINGS = {
    "ECA": "Engineering Complex A",
    "ECB": "Engineering Complex B",
    "THEATRE": "Theatre"
}

PAGES = [
    "Home",
    "AI Assistant",
    "Campus Route",
    "Indoor Room Finder"
]


def get_building_id(value):
    """Convert a building name or identifier to its internal ID."""

    if isinstance(value, dict):
        value = (
            value.get("id")
            or value.get("code")
            or value.get("name")
            or ""
        )

    value = str(value or "").strip().lower()

    aliases = {
        "eca": "ECA",
        "engineering a": "ECA",
        "engineering complex a": "ECA",
        "ecb": "ECB",
        "engineering b": "ECB",
        "engineering complex b": "ECB",
        "theatre": "THEATRE",
        "theatre hall": "THEATRE",
        "theatres": "THEATRE"
    }

    return aliases.get(value)


def get_room_details(room):
    if not room:
        return None

    building_id = get_building_id(room.get("building", ""))

    return {
        "code": room.get("code", "Unknown"),
        "building": BUILDINGS.get(building_id, "Unknown building"),
        "building_id": building_id,
        "floor": room.get("floor", "Not specified"),
        "side": room.get("side", "Not specified")
    }


# =========================================================
# SESSION STATE
# =========================================================

if "page" not in st.session_state:
    st.session_state.page = "Home"

if "selected_destination" not in st.session_state:
    st.session_state.selected_destination = None

if "selected_room" not in st.session_state:
    st.session_state.selected_room = None

if "last_answer" not in st.session_state:
    st.session_state.last_answer = None


def navigate_to(page):
    st.session_state.page = page
    st.rerun()


# =========================================================
# MAP DRAWING
# =========================================================

def load_font(size, bold=False):
    fonts = [
        "arialbd.ttf" if bold else "arial.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    ]

    for font_name in fonts:
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            pass

    return ImageFont.load_default()


def centered_text(draw, position, text, font, color):
    draw.text(position, text, font=font, fill=color, anchor="mm")


def draw_route(draw, points, color, width=13):
    draw.line(
        points,
        fill="white",
        width=width + 8,
        joint="curve"
    )

    draw.line(
        points,
        fill=color,
        width=width,
        joint="curve"
    )


def create_campus_map(destination=None):

    width = 1100
    height = 700

    image = Image.new("RGB", (width, height), "#edf3ec")
    draw = ImageDraw.Draw(image)

    title_font = load_font(28, True)
    building_font = load_font(20, True)
    small_font = load_font(15)
    junction_font = load_font(16, True)

    # -----------------------------------------------------
    # BACKGROUND
    # -----------------------------------------------------

    draw.rectangle(
        (0, 0, width, height),
        fill="#edf3ec"
    )

    # Green landscape areas
    green_areas = [
        (25, 80, 180, 270),
        (920, 80, 1075, 270),
        (25, 430, 200, 650),
        (900, 430, 1075, 650)
    ]

    for area in green_areas:
        draw.rounded_rectangle(
            area,
            radius=25,
            fill="#dcebd8"
        )

    # Decorative trees
    tree_positions = [
        (75, 130), (135, 220),
        (970, 130), (1030, 220),
        (90, 500), (980, 520),
        (300, 85), (800, 85),
        (300, 610), (800, 610)
    ]

    for x, y in tree_positions:
        draw.ellipse(
            (x - 14, y - 14, x + 14, y + 14),
            fill="#75a875"
        )

        draw.ellipse(
            (x - 7, y - 7, x + 7, y + 7),
            fill="#a9c99b"
        )

    # -----------------------------------------------------
    # ROUTE COORDINATES
    #
    # ECA       = LEFT
    # THEATRE   = CENTRE
    # ECB       = RIGHT
    # -----------------------------------------------------

    common_route = [
        (550, 565),
        (550, 465),
        (550, 365),
        (550, 300)
    ]

    eca_route = [
        (550, 300),
        (440, 245),
        (330, 190),
        (225, 155)
    ]

    theatre_route = [
        (550, 300),
        (550, 245),
        (550, 190),
        (550, 155)
    ]

    ecb_route = [
        (550, 300),
        (660, 245),
        (770, 190),
        (875, 155)
    ]

    routes = {
        "ECA": eca_route,
        "THEATRE": theatre_route,
        "ECB": ecb_route
    }

    # Common route from Library
    common_color = "#2563eb" if destination else "#aab3c0"

    draw_route(
        draw,
        common_route,
        common_color,
        15
    )

    # Individual destination routes
    for building_id, points in routes.items():

        if destination == building_id:
            color = "#2563eb"
            thickness = 15
        else:
            color = "#aab3c0"
            thickness = 11

        draw_route(
            draw,
            points,
            color,
            thickness
        )

    # -----------------------------------------------------
    # CAMPUS JUNCTION
    # -----------------------------------------------------

    draw.ellipse(
        (530, 280, 570, 320),
        fill="white",
        outline="#64748b",
        width=4
    )

    centered_text(
        draw,
        (550, 340),
        "Campus Junction",
        junction_font,
        "#334155"
    )

    # -----------------------------------------------------
    # ENGINEERING COMPLEX A - LEFT
    # -----------------------------------------------------

    draw.rounded_rectangle(
        (105, 90, 345, 180),
        radius=16,
        fill="white",
        outline="#64748b",
        width=4
    )

    centered_text(
        draw,
        (225, 125),
        "Engineering Complex A",
        building_font,
        "#12345a"
    )

    centered_text(
        draw,
        (225, 153),
        "Academic Building",
        small_font,
        "#64748b"
    )

    # -----------------------------------------------------
    # THEATRE - CENTRE
    # -----------------------------------------------------

    draw.rounded_rectangle(
        (430, 65, 670, 155),
        radius=16,
        fill="white",
        outline="#64748b",
        width=4
    )

    centered_text(
        draw,
        (550, 100),
        "Theatre",
        building_font,
        "#12345a"
    )

    centered_text(
        draw,
        (550, 128),
        "Lecture Halls",
        small_font,
        "#64748b"
    )

    # -----------------------------------------------------
    # ENGINEERING COMPLEX B - RIGHT
    # -----------------------------------------------------

    draw.rounded_rectangle(
        (755, 90, 995, 180),
        radius=16,
        fill="white",
        outline="#64748b",
        width=4
    )

    centered_text(
        draw,
        (875, 125),
        "Engineering Complex B",
        building_font,
        "#12345a"
    )

    centered_text(
        draw,
        (875, 153),
        "Academic Building",
        small_font,
        "#64748b"
    )

    # -----------------------------------------------------
    # UNIVERSITY LIBRARY - STARTING POINT
    # -----------------------------------------------------

    draw.rounded_rectangle(
        (390, 560, 710, 650),
        radius=18,
        fill="#dbeafe",
        outline="#2563eb",
        width=5
    )

    centered_text(
        draw,
        (550, 594),
        "University Library",
        title_font,
        "#12345a"
    )

    centered_text(
        draw,
        (550, 625),
        "Starting Point",
        small_font,
        "#2563eb"
    )

    # Starting marker
    draw.ellipse(
        (535, 535, 565, 565),
        fill="#2563eb",
        outline="white",
        width=4
    )

    # -----------------------------------------------------
    # SELECTED DESTINATION MARKER
    # -----------------------------------------------------

    marker_positions = {
        "ECA": (225, 195),
        "THEATRE": (550, 170),
        "ECB": (875, 195)
    }

    if destination in marker_positions:

        x, y = marker_positions[destination]

        draw.ellipse(
            (x - 13, y - 13, x + 13, y + 13),
            fill="#2563eb",
            outline="white",
            width=4
        )

    # -----------------------------------------------------
    # MAP TITLE AND LEGEND
    # -----------------------------------------------------

    draw.text(
        (35, 25),
        "MUST CAMPUS WALKING MAP",
        font=title_font,
        fill="#12345a"
    )

    draw.line(
        (790, 35, 850, 35),
        fill="#2563eb",
        width=9
    )

    draw.text(
        (860, 25),
        "Selected route",
        font=small_font,
        fill="#334155"
    )

    draw.text(
        (35, 670),
        "Illustrative demonstration map — not a surveyed campus map",
        font=small_font,
        fill="#64748b"
    )

    return image


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.markdown("# 🧭 MUST Navigator")
st.sidebar.caption("Campus Navigation Assistant")

st.sidebar.divider()

for page in PAGES:

    label = f"● {page}" if st.session_state.page == page else page

    if st.sidebar.button(
        label,
        key=f"navigation_{page}",
        use_container_width=True
    ):
        navigate_to(page)

st.sidebar.divider()

st.sidebar.markdown("### Starting Point")
st.sidebar.info("📍 University Library")

st.sidebar.caption(
    "Explore the Engineering Complexes and Theatre."
)


# =========================================================
# HOME PAGE
# =========================================================

if st.session_state.page == "Home":

    st.title("🧭 MUST Navigator")

    st.write(
        "Your campus navigation and information assistant."
    )

    st.image(
        create_campus_map(),
        use_container_width=True
    )

    st.header("Explore the University")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("Engineering Complex A")
        st.write("Explore rooms 01–20 across four floors.")

    with col2:
        st.subheader("Theatre")
        st.write("Find Theatre rooms 1, 2, 3 and 4.")

    with col3:
        st.subheader("Engineering Complex B")
        st.write("Explore rooms 01–20 across four floors.")

    st.divider()

    if st.button("Open AI Assistant", type="primary"):
        navigate_to("AI Assistant")


# =========================================================
# AI ASSISTANT PAGE
# =========================================================

elif st.session_state.page == "AI Assistant":

    st.title("🤖 AI Campus Assistant")

    st.write(
        "Ask questions about campus buildings, rooms "
        "and walking directions."
    )

    st.markdown("### Example questions")

    st.caption("Where is ECA 07?")

    st.caption("Find ECB 05")

    st.caption("Where is Theatre 3?")

    st.caption("Give me directions")

    st.divider()

    with st.form("assistant_form", clear_on_submit=False):

        question = st.text_input(
            "Enter your question",
            placeholder="For example: Where is ECA 07?"
        )

        submitted = st.form_submit_button(
            "Ask Assistant",
            type="primary"
        )

    if submitted:

        if not question.strip():
            st.warning("Please enter a question.")

        else:
            try:
                result = answer_question(question.strip())

                st.session_state.last_answer = result

                room = result.get("room")
                building = result.get("building")

                # -----------------------------------------
                # AUTOMATIC ROOM NAVIGATION
                # -----------------------------------------

                if room:

                    details = get_room_details(room)

                    if details and details["building_id"]:

                        st.session_state.selected_room = details

                        st.session_state.selected_destination = (
                            details["building_id"]
                        )

                        st.session_state.page = "Campus Route"

                        st.rerun()

                # -----------------------------------------
                # AUTOMATIC BUILDING NAVIGATION
                # -----------------------------------------

                if building:

                    building_id = get_building_id(building)

                    if building_id:

                        st.session_state.selected_room = None

                        st.session_state.selected_destination = (
                            building_id
                        )

                        st.session_state.page = "Campus Route"

                        st.rerun()

                # -----------------------------------------
                # NORMAL ANSWER
                # -----------------------------------------

                st.subheader("Assistant Response")

                st.write(
                    result.get(
                        "answer",
                        "I could not find an answer."
                    )
                )

            except Exception as error:

                st.error("The assistant encountered an error.")

                st.write(str(error))


# =========================================================
# CAMPUS ROUTE PAGE
# =========================================================

elif st.session_state.page == "Campus Route":

    st.title("🗺️ Campus Route")

    st.caption(
        "Walking routes from the University Library "
        "to your selected destination."
    )

    destination_options = {
        "Engineering Complex A": "ECA",
        "Theatre": "THEATRE",
        "Engineering Complex B": "ECB"
    }

    current_destination = st.session_state.selected_destination

    current_label = next(
        (
            name
            for name, code in destination_options.items()
            if code == current_destination
        ),
        "Engineering Complex A"
    )

    selected_label = st.selectbox(
        "Choose your destination",
        list(destination_options.keys()),
        index=list(destination_options.keys()).index(current_label)
    )

    selected_code = destination_options[selected_label]

    if selected_code != st.session_state.selected_destination:

        st.session_state.selected_destination = selected_code

        st.session_state.selected_room = None

    # Display map
    st.image(
        create_campus_map(
            st.session_state.selected_destination
        ),
        use_container_width=True
    )

    # Room information
    room_details = st.session_state.selected_room

    if room_details:

        st.divider()

        st.subheader("Selected Room")

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("**Room**")

            st.write(room_details["code"])

            st.markdown("**Building**")

            st.write(room_details["building"])

        with col2:

            st.markdown("**Floor**")

            st.write(room_details["floor"])

            st.markdown("**Corridor**")

            st.write(room_details["side"])


# =========================================================
# INDOOR ROOM FINDER
# =========================================================

elif st.session_state.page == "Indoor Room Finder":

    st.title("🚪 Indoor Room Finder")

    st.write(
        "Select a room to find its building, floor "
        "and corridor."
    )

    if not ROOMS:

        st.warning("No rooms were found in the knowledge base.")

    else:

        room_lookup = {}

        for room in ROOMS:

            details = get_room_details(room)

            if details and details["building_id"]:

                label = (
                    f'{details["building"]} — '
                    f'{details["code"]}'
                )

                room_lookup[label] = room

        room_labels = list(room_lookup.keys())

        if room_labels:

            selected_room_label = st.selectbox(
                "Select a room",
                room_labels
            )

            if st.button("Find Room", type="primary"):

                selected_room = room_lookup[selected_room_label]

                details = get_room_details(selected_room)

                st.session_state.selected_room = details

                st.session_state.selected_destination = (
                    details["building_id"]
                )

                st.session_state.page = "Campus Route"

                st.rerun()

        else:

            st.warning("No valid room records were found.")
