# 🏆 SkeleVision – Touch the Bones, Learn the Names

An **award-winning** interactive anatomy learning application that uses MediaPipe Holistic to create a stunning real-time glowing skeleton overlay. Touch any body part to see the corresponding bone name and learn fascinating facts!

## ✨ Features

### 🎯 Core Features
- **Real-time Skeleton Overlay**: Neon glowing skeleton that mirrors your movements
- **Interactive Touch Detection**: Touch any body part with your finger to learn bone names
- **Educational Content**: 12+ major bones with detailed names and fun facts
- **Visual Feedback**: Pulsing animations, labels, and beautiful info boxes
- **Discovery History**: Track which bones you've discovered in real-time

### 🎨 Premium Features
- **Modern Web Interface**: Beautiful, responsive web-based UI
- **Particle Effects**: Stunning visual effects with animated particles
- **Achievement System**: Unlock achievements as you discover bones
- **Statistics Tracking**: Real-time stats on bones found and session time
- **Multiple Themes**: Choose from Neon, Ocean, or Fire themes
- **Sound Effects**: Audio feedback for discoveries and achievements
- **Smooth Animations**: Polished transitions and animations throughout

## 🚀 Quick Start

### Installation

1. **Install Python 3.8 or higher**

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

### Run the Application

**Option 1: Use the startup script (Windows)**
```bash
start.bat
```

**Option 2: Manual start**
```bash
python app.py
```

3. **Open your browser** and navigate to:
```
http://localhost:5000
```

### Usage

1. **Stand in front of your webcam** (3-5 feet away recommended)
2. **Wait for the skeleton to appear** (it will overlay on your body)
3. **Touch any body part** (elbow, knee, shoulder, etc.) with your index finger
4. **Watch as the bone lights up** with its name and a fun fact!
5. **Track your progress** in the sidebar and unlock achievements

## 🎯 Supported Body Parts

### Upper Body
- **Shoulders**: Clavicle / Scapula
- **Elbows**: Humerus / Ulna  
- **Wrists**: Radius / Ulna

### Core
- **Hips**: Pelvis

### Lower Body
- **Knees**: Femur / Tibia
- **Ankles**: Tibia / Fibula

Each bone includes:
- Scientific name
- Category (Upper Body, Core, Lower Body)
- Difficulty level (Easy, Medium, Hard)
- Fascinating educational fact

## 🏆 Achievements

Unlock achievements as you explore:
- 🌟 **First Discovery**: Discover your first bone
- ⭐ **5 Bones Found**: Discover 5 different bones
- 💎 **Master Anatomist**: Discover all 12 bones!

## 🎨 Themes

Choose from three beautiful themes:
- **Neon**: Classic cyan and magenta glow
- **Ocean**: Cool blue tones
- **Fire**: Warm orange and red

## 🛠️ Technical Details

### Technology Stack
- **Backend**: Flask (Python web framework)
- **Computer Vision**: MediaPipe Holistic
- **Video Processing**: OpenCV
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Visual Effects**: Canvas API for particles

### Features
- Real-time video streaming via Flask
- RESTful API for stats and bone data
- Touch detection using distance calculation
- Multi-layer rendering for glow effects
- Responsive design for all screen sizes

## 📁 Project Structure

```
MediaPipe Holistic/
├── app.py                 # Flask backend and MediaPipe processing
├── templates/
│   └── index.html        # Main HTML template
├── static/
│   ├── css/
│   │   └── style.css     # Beautiful styling
│   └── js/
│       ├── app.js        # Main application logic
│       └── particles.js  # Particle effects system
├── requirements.txt       # Python dependencies
├── start.bat             # Windows startup script
└── README.md             # This file
```

## 🎓 Educational Value

Perfect for:
- **Biology students** learning human anatomy
- **Medical students** studying skeletal structure
- **Physiotherapy students** understanding body mechanics
- **Teachers** demonstrating anatomy interactively
- **Anyone** curious about how their body works!

## 🎯 Demo Tips for Judges

1. **Stand 3-5 feet from camera** for best detection
2. **Ensure good lighting** - face the light source
3. **Touch different body parts** - show variety
4. **Watch the achievements unlock** - demonstrate progression
5. **Try different themes** - show customization
6. **Point out the statistics** - show tracking features

## 🔧 Customization

### Adding More Bones

Edit the `BONE_DATA` dictionary in `app.py`:

```python
'new_bone': {
    'landmark': 0,  # MediaPipe landmark index
    'name': 'Bone Name',
    'fact': 'Interesting fact about this bone.',
    'category': 'Category',
    'difficulty': 'Easy/Medium/Hard'
}
```

### Adjusting Touch Sensitivity

Modify the `touch_threshold` in the `detect_touch` method (default: 50 pixels).

## 🐛 Troubleshooting

**Camera not detected?**
- Check camera permissions
- Try a different camera index in `app.py`
- Ensure no other app is using the camera

**Skeleton not appearing?**
- Stand further from camera
- Improve lighting conditions
- Ensure you're fully visible in frame

**Touch detection not working?**
- Make sure your index finger is clearly visible
- Try touching closer to the joint
- Check that hand landmarks are being detected

## 📝 License

This project is created for educational purposes and hackathon competition.

## 🙏 Credits

Built with:
- MediaPipe by Google
- Flask web framework
- OpenCV computer vision library

---

**Built with ❤️ for AI in Education**

**Ready to win that hackathon! 🏆**
