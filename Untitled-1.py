from flask import Flask, request, jsonify, render_template_string
import cv2
import numpy as np
import base64

app = Flask(__name__)

# --- Simple color ranges (HSV) for detection ---
COLOR_RANGES = {
    "black": ([0, 0, 0], [180, 255, 50]),
    "white": ([0, 0, 200], [180, 30, 255]),
    "blue": ([90, 50, 50], [130, 255, 255]),
    "red": ([0, 50, 50], [10, 255, 255]),
    "green": ([40, 50, 50], [80, 255, 255]),
    "yellow": ([20, 100, 100], [30, 255, 255]),
    "gray": ([0, 0, 50], [180, 30, 200]),
    "pink": ([140, 50, 50], [170, 255, 255]),
    "purple": ([130, 50, 50], [150, 255, 255]),
    "orange": ([10, 100, 100], [20, 255, 255]),
    "beige": ([10, 30, 150], [25, 120, 255]),
    "navy": ([100, 100, 20], [125, 255, 100]),
    "burgundy": ([160, 100, 20], [179, 255, 150]),
}

# --- General single-color advice ---
ADVICE = {
    "black": "Black goes well with grey, white, or bold accents.",
    "white": "White pairs nicely with black, navy, or pastel shades.",
    "blue": "Blue looks great with beige, white, or light grey.",
    "red": "Red pairs well with black or subtle neutrals.",
    "green": "Green works well with beige, yellow, or white.",
    "yellow": "Yellow looks good with green or dark neutrals.",
    "gray": "Gray is versatile – try black, white, or navy.",
    "pink": "Pink goes nicely with white, beige, or denim blue.",
    "purple": "Purple pairs well with gray or pale blue.",
    "orange": "Orange looks bold with black or earthy tones.",
    "beige": "Beige is subtle – try black, brown, or navy.",
    "navy": "Navy goes well with white or lighter blue tones.",
    "burgundy": "Burgundy matches nicely with white or beige.",
}

# --- Specific pair-based advice ---
PAIR_ADVICE = {
    ("black", "white"): "Classic and elegant! Black & white always works.",
    ("white", "black"): "Fresh and formal look with white top and black bottom.",
    ("blue", "black"): "Smart and modern vibe – blue top with black bottom.",
    ("red", "black"): "Bold and confident choice – red with black is powerful.",
    ("yellow", "blue"): "Bright and cheerful – yellow top with blue bottom.",
    ("green", "white"): "Refreshing style – green with white feels natural.",
    ("pink", "blue"): "Trendy and playful – pink with denim blue is a cute combo.",
    ("purple", "gray"): "Stylish and balanced – purple with gray is chic.",
    ("orange", "beige"): "Warm and earthy – orange with beige feels cozy.",
}

# --- Detect dominant color ---
def detect_color(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    max_color = "unknown"
    max_pixels = 0

    for color, (lower, upper) in COLOR_RANGES.items():
        mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
        count = cv2.countNonZero(mask)
        if count > max_pixels:
            max_pixels = count
            max_color = color
    return max_color

# --- Home page ---
@app.route("/")
def index():
    return render_template_string("""
<!DOCTYPE html>
<html>
<head>
    <title>Outfit Analyzer</title>
</head>
<body style="text-align:center; font-family:Arial;">
    <h2>👕 Outfit Analyzer</h2>

    <!-- Upload Section -->
    <h3>Upload an Image</h3>
    <input type="file" id="upload">
    <button id="uploadBtn">Upload & Analyze</button>

    <hr>

    <!-- Camera Section -->
    <h3>Use Camera</h3>
    <button id="startCamera">Start Camera</button>
    <button id="capture" style="display:none;">Capture & Analyze</button><br><br>
    <video id="video" width="400" height="300" autoplay style="display:none;"></video>

    <hr>
    <div id="result" style="font-size:18px; color:darkblue;"></div>

<script>
    const video = document.getElementById('video');
    const canvas = document.createElement('canvas');
    const result = document.getElementById('result');
    let stream = null;

    // Start camera
    document.getElementById('startCamera').addEventListener('click', () => {
        navigator.mediaDevices.getUserMedia({ video: true })
            .then(s => {
                stream = s;
                video.srcObject = stream;
                video.style.display = "block";
                document.getElementById('capture').style.display = "inline-block";
            })
            .catch(err => { alert("Camera access denied: " + err); });
    });

    // Capture from camera
    document.getElementById('capture').addEventListener('click', () => {
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        canvas.getContext('2d').drawImage(video, 0, 0);
        const dataUrl = canvas.toDataURL('image/jpeg');

        fetch('/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: dataUrl })
        })
        .then(res => res.json())
        .then(data => {
            result.innerHTML = `
                <b>Top Wear Color:</b> ${data.top_color}<br>
                <b>Bottom Wear Color:</b> ${data.bottom_color}<br>
                <b style="color:blue;">Advice:</b> ${data.advice}
            `;
        });
    });

    // Upload from file
    document.getElementById('uploadBtn').addEventListener('click', () => {
        const fileInput = document.getElementById('upload');
        if (!fileInput.files[0]) {
            alert("Please select a file first!");
            return;
        }
        const formData = new FormData();
        formData.append("file", fileInput.files[0]);

        fetch('/analyze', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            result.innerHTML = `
                <b>Top Wear Color:</b> ${data.top_color}<br>
                <b>Bottom Wear Color:</b> ${data.bottom_color}<br>
                <b style="color:blue;">Advice:</b> ${data.advice}
            `;
        });
    });

    // Close camera with ESC
    document.addEventListener('keydown', (event) => {
        if (event.key === "Escape" && stream) {
            stream.getTracks().forEach(track => track.stop());
            video.srcObject = null;
            video.style.display = "none";
            document.getElementById('capture').style.display = "none";
        }
    });
</script>
</body>
</html>
""")

# --- Analyze route ---
@app.route("/analyze", methods=["POST"])
def analyze():
    if "file" in request.files:
        file = request.files["file"].read()
        npimg = np.frombuffer(file, np.uint8)
        img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)
    else:
        data = request.json["image"].split(",")[1]
        file = base64.b64decode(data)
        npimg = np.frombuffer(file, np.uint8)
        img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    h, w, _ = img.shape
    top = img[:h//2, :]
    bottom = img[h//2:, :]

    top_color = detect_color(top)
    bottom_color = detect_color(bottom)

    # Use pair advice if available, else fallback to single color
    advice = PAIR_ADVICE.get(
        (top_color, bottom_color),
        ADVICE.get(top_color, "No advice available.")
    )

    return jsonify({
        "top_color": top_color,
        "bottom_color": bottom_color,
        "advice": advice
    })

if __name__ == "__main__":
    app.run(debug=True)