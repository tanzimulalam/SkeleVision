from flask import Flask, render_template, Response, jsonify, request
from flask_cors import CORS
import cv2
import mediapipe as mp
import numpy as np
import math
import json
from collections import deque
import threading
import time
import requests
import os

app = Flask(__name__)
CORS(app)

# ---- Gemini API ----
GEMINI_API_KEY = "AIzaSyCNP2g_CEwHBJWye1PIhBx_TArzNiAqgKU"
GEMINI_MODELS = [
    "gemini-1.5-flash-latest",
    "gemini-1.5-pro-latest",
    "gemini-pro"
]
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
FASTEST_MODEL = None

# ---- MediaPipe Tasks API (0.10.x) ----
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.core.base_options import BaseOptions

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
POSE_MODEL = os.path.join(MODEL_DIR, "pose_landmarker.task")
HAND_MODEL = os.path.join(MODEL_DIR, "hand_landmarker.task")

# ---- Bone database ----
BONE_DATA = {
    'nose': {
        'landmark': 0, 'name': 'Nasal Bone', 'scientific_name': 'Os nasale',
        'fact': 'The nasal bone forms the bridge of your nose and protects the nasal cavity.',
        'detailed_info': 'The nasal bones are two small oblong bones that form the bridge of the nose.',
        'category': 'Head & Face', 'system': 'Axial Skeleton', 'function': 'Nasal structure, facial support',
        'diagram_id': 'nose', 'source': 'face'
    },
    'left_shoulder': {
        'landmark': 11, 'name': 'Scapula', 'scientific_name': 'Scapula',
        'fact': 'The scapula, or shoulder blade, connects the arm to the trunk.',
        'detailed_info': 'The scapula has three borders and provides attachment for 17 muscles.',
        'category': 'Upper Limb', 'system': 'Appendicular Skeleton', 'function': 'Arm movement, muscle attachment',
        'diagram_id': 'shoulder-left', 'source': 'pose'
    },
    'right_shoulder': {
        'landmark': 12, 'name': 'Scapula', 'scientific_name': 'Scapula',
        'fact': 'The scapula allows for a wide range of arm movements.',
        'detailed_info': 'The scapula is highly mobile, allowing the arm to move in multiple planes.',
        'category': 'Upper Limb', 'system': 'Appendicular Skeleton', 'function': 'Shoulder mobility',
        'diagram_id': 'shoulder-right', 'source': 'pose'
    },
    'left_elbow': {
        'landmark': 13, 'name': 'Humerus', 'scientific_name': 'Humerus',
        'fact': 'The humerus is the longest bone of the upper arm.',
        'detailed_info': 'The distal end of the humerus forms the elbow joint with the radius and ulna.',
        'category': 'Upper Limb', 'system': 'Appendicular Skeleton', 'function': 'Arm structure, elbow joint',
        'diagram_id': 'elbow-left', 'source': 'pose'
    },
    'right_elbow': {
        'landmark': 14, 'name': 'Humerus', 'scientific_name': 'Humerus',
        'fact': 'The elbow joint allows flexion and extension of the forearm.',
        'detailed_info': 'The elbow is formed by three bones: humerus, radius, and ulna.',
        'category': 'Upper Limb', 'system': 'Appendicular Skeleton', 'function': 'Elbow joint',
        'diagram_id': 'elbow-right', 'source': 'pose'
    },
    'left_wrist': {
        'landmark': 15, 'name': 'Radius & Ulna', 'scientific_name': 'Radius, Ulna',
        'fact': 'The radius rotates around the ulna during forearm rotation.',
        'detailed_info': 'The radius is on the thumb side and rotates around the ulna.',
        'category': 'Upper Limb', 'system': 'Appendicular Skeleton', 'function': 'Forearm rotation, wrist movement',
        'diagram_id': 'wrist-left', 'source': 'pose'
    },
    'left_hip': {
        'landmark': 23, 'name': 'Pelvis', 'scientific_name': 'Os coxae',
        'fact': 'The pelvis is formed by three fused bones: ilium, ischium, and pubis.',
        'detailed_info': 'The pelvis supports the weight of the upper body and protects internal organs.',
        'category': 'Pelvic Girdle', 'system': 'Appendicular Skeleton', 'function': 'Weight support, organ protection',
        'diagram_id': 'hip-left', 'source': 'pose'
    },
    'right_hip': {
        'landmark': 24, 'name': 'Pelvis', 'scientific_name': 'Os coxae',
        'fact': 'The pelvis transfers weight from the upper body to the lower limbs.',
        'detailed_info': 'The pelvic girdle connects the axial skeleton to the lower limbs.',
        'category': 'Pelvic Girdle', 'system': 'Appendicular Skeleton', 'function': 'Weight transfer',
        'diagram_id': 'hip-right', 'source': 'pose'
    },
    'left_knee': {
        'landmark': 25, 'name': 'Femur & Tibia', 'scientific_name': 'Femur, Tibia',
        'fact': 'The femur is the longest and strongest bone in the human body.',
        'detailed_info': 'The knee joint is the largest joint in the body, formed by the femur, tibia, and patella.',
        'category': 'Lower Limb', 'system': 'Appendicular Skeleton', 'function': 'Weight bearing, locomotion',
        'diagram_id': 'knee-left', 'source': 'pose'
    },
    'right_knee': {
        'landmark': 26, 'name': 'Femur & Tibia', 'scientific_name': 'Femur, Tibia',
        'fact': 'The knee can bear up to 4-5 times your body weight during running.',
        'detailed_info': 'The knee is a complex hinge joint that allows flexion, extension, and slight rotation.',
        'category': 'Lower Limb', 'system': 'Appendicular Skeleton', 'function': 'Locomotion, weight bearing',
        'diagram_id': 'knee-right', 'source': 'pose'
    },
    'left_ankle': {
        'landmark': 27, 'name': 'Tibia & Fibula', 'scientific_name': 'Tibia, Fibula',
        'fact': "The tibia bears most of the body's weight, while the fibula provides stability.",
        'detailed_info': 'The ankle joint is formed by the tibia, fibula, and talus.',
        'category': 'Lower Limb', 'system': 'Appendicular Skeleton', 'function': 'Weight bearing, stability',
        'diagram_id': 'ankle-left', 'source': 'pose'
    },
    'right_ankle': {
        'landmark': 28, 'name': 'Tibia & Fibula', 'scientific_name': 'Tibia, Fibula',
        'fact': 'The ankle joint allows for dorsiflexion, plantarflexion, inversion, and eversion.',
        'detailed_info': 'The ankle is a complex joint that enables walking, running, and jumping.',
        'category': 'Lower Limb', 'system': 'Appendicular Skeleton', 'function': 'Foot movement, stability',
        'diagram_id': 'ankle-right', 'source': 'pose'
    },
    'mouth': {
        'landmark': 9, 'name': 'Maxilla', 'scientific_name': 'Maxilla',
        'fact': 'The maxilla forms your upper jaw and holds your upper teeth.',
        'detailed_info': 'The maxilla is a paired bone that forms the upper jaw.',
        'category': 'Head & Face', 'system': 'Axial Skeleton', 'function': 'Jaw structure, tooth support',
        'diagram_id': 'mouth', 'source': 'face'
    },
    'left_eye': {
        'landmark': 2, 'name': 'Orbital Region', 'scientific_name': 'Orbita',
        'fact': 'The eye socket (orbit) is formed by 7 different bones working together.',
        'detailed_info': 'The orbit is a bony cavity that houses the eye and its associated structures.',
        'category': 'Head & Face', 'system': 'Axial Skeleton', 'function': 'Eye protection',
        'diagram_id': 'eye-left', 'source': 'face'
    },
    'right_eye': {
        'landmark': 5, 'name': 'Orbital Region', 'scientific_name': 'Orbita',
        'fact': 'The orbit protects your eye and allows for eye movement.',
        'detailed_info': 'The orbit provides protection for the delicate structures of the eye.',
        'category': 'Head & Face', 'system': 'Axial Skeleton', 'function': 'Eye protection',
        'diagram_id': 'eye-right', 'source': 'face'
    },
}


def get_ai_description(bone_name, scientific_name, category):
    """Get AI description from Gemini"""
    global FASTEST_MODEL
    prompt = (f"Give a brief, engaging, educational description (2-3 sentences) about the "
              f"{bone_name} ({scientific_name}) in the {category} category. "
              f"Make it interesting and suitable for students learning anatomy.")
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    headers = {'Content-Type': 'application/json'}

    models_to_try = [FASTEST_MODEL] if FASTEST_MODEL else []
    models_to_try.extend([m for m in GEMINI_MODELS if m != FASTEST_MODEL])

    for model in models_to_try:
        if model is None:
            continue
        try:
            t0 = time.time()
            url = f"{GEMINI_BASE_URL}/{model}:generateContent?key={GEMINI_API_KEY}"
            response = requests.post(url, json=payload, headers=headers, timeout=6)
            elapsed = time.time() - t0
            if response.status_code == 200:
                data = response.json()
                candidates = data.get('candidates', [])
                if candidates:
                    text = candidates[0].get('content', {}).get('parts', [{}])[0].get('text', '')
                    if text:
                        if not FASTEST_MODEL or elapsed < 2.0:
                            FASTEST_MODEL = model
                        return text
            elif response.status_code == 404:
                continue
        except requests.exceptions.Timeout:
            continue
        except Exception as e:
            if "404" in str(e) or "not found" in str(e).lower():
                continue
    return None


class SkeleVisionProcessor:
    """Processes webcam frames using MediaPipe Tasks API (0.10.x compatible)"""

    def __init__(self):
        # Pose landmarker
        pose_opts = mp_vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=POSE_MODEL),
            running_mode=mp_vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.6,
            min_pose_presence_confidence=0.6,
            min_tracking_confidence=0.6,
        )
        self.pose_landmarker = mp_vision.PoseLandmarker.create_from_options(pose_opts)

        # Hand landmarker
        hand_opts = mp_vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=HAND_MODEL),
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.hand_landmarker = mp_vision.HandLandmarker.create_from_options(hand_opts)

        self.touched_bone = None
        self.pulse_scale = 1.0
        self.pulse_direction = 1
        self.discovered_bones = set()
        self.stats = {
            'total_touches': 0,
            'unique_bones': 0,
            'session_start': time.time()
        }
        self.scan_line_y = 0
        self.ai_cache = {}

        # ---- Touch stability ----
        # Require this many consecutive frames pointing at the same bone before locking on
        self.stable_touch_threshold = 8
        # Keep the bone displayed for at least this many seconds after locking on
        self.bone_hold_seconds = 1.5
        # Clear displayed bone only after this many consecutive frames with NO touch
        self.no_touch_clear_frames = 30   # ~1 second at 30 fps

        self.current_candidate = None       # bone we are currently building confidence for
        self.stable_touch_count = 0         # consecutive frames pointing at current_candidate
        self.no_touch_count = 0             # consecutive frames with no touch at all
        self.touched_bone_lock_time = 0.0   # wall-clock time when touched_bone was set
        self.last_touch_time = 0.0
        # Standby: do not scan for / accept a new bone for this many seconds after a lock-on
        self.bone_detection_cooldown_seconds = 3.0
        self.bone_detection_cooldown_until = 0.0   # wall-clock time after which scanning is allowed

        self.frame_timestamp_ms = 0
        # Cache of last detection results (used if landmarker throws on shutdown)
        self._last_pose = None
        self._last_hands = None

    def calculate_distance(self, p1, p2):
        if p1 is None or p2 is None:
            return float('inf')
        return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

    def is_index_finger_extended(self, hand_landmarks_list):
        """Check if index finger is extended for a given hand landmark list"""
        if not hand_landmarks_list:
            return False
        lm = hand_landmarks_list  # List of NormalizedLandmark
        mcp = lm[5]
        pip_ = lm[6]
        dip = lm[7]
        tip = lm[8]
        mid_mcp = lm[9]
        mid_tip = lm[12]

        mcp_to_tip = math.sqrt((tip.x - mcp.x)**2 + (tip.y - mcp.y)**2)
        mcp_to_pip = math.sqrt((pip_.x - mcp.x)**2 + (pip_.y - mcp.y)**2)
        dip_to_tip = math.sqrt((tip.x - dip.x)**2 + (tip.y - dip.y)**2)
        pip_to_dip = math.sqrt((dip.x - pip_.x)**2 + (dip.y - pip_.y)**2)
        mid_mcp_to_tip = math.sqrt((mid_tip.x - mid_mcp.x)**2 + (mid_tip.y - mid_mcp.y)**2)

        extended = (mcp_to_tip > mcp_to_pip * 1.5 and dip_to_tip > pip_to_dip * 0.8)
        only_index = mcp_to_tip > mid_mcp_to_tip * 1.2
        return extended and only_index

    def find_right_hand(self, hand_result):
        """Return right hand landmarks list, or None"""
        if hand_result is None or not hand_result.hand_landmarks:
            return None
        for i, handedness in enumerate(hand_result.handedness):
            # In Tasks API, handedness is a list of Category objects
            # category_name is 'Right' or 'Left'
            for cat in handedness:
                # Mirrored: 'Right' in camera space = user's right hand
                if cat.category_name == 'Right':
                    return hand_result.hand_landmarks[i]
        return None

    def detect_touch(self, right_hand_landmarks, pose_result, h, w):
        """Detect which bone the right index finger is pointing at"""
        if right_hand_landmarks is None:
            return None
        if not self.is_index_finger_extended(right_hand_landmarks):
            return None

        tip = right_hand_landmarks[8]
        finger_pos = (int(tip.x * w), int(tip.y * h))

        min_dist = float('inf')
        closest_bone = None
        threshold = 80

        pose_landmarks = None
        if pose_result and pose_result.pose_landmarks:
            pose_landmarks = pose_result.pose_landmarks[0]

        for bone_key, bone_info in BONE_DATA.items():
            landmark_idx = bone_info['landmark']
            source = bone_info['source']

            if source == 'pose':
                if pose_landmarks is None or landmark_idx >= len(pose_landmarks):
                    continue
                lm = pose_landmarks[landmark_idx]
                pos = (int(lm.x * w), int(lm.y * h))
            elif source == 'face':
                # Use pose nose/eye approximation from pose results
                # (face landmarks not separately tracked — use pose face landmarks)
                if pose_landmarks is None:
                    continue
                # Pose model has face keypoints 0-10
                if landmark_idx >= len(pose_landmarks):
                    continue
                lm = pose_landmarks[landmark_idx]
                pos = (int(lm.x * w), int(lm.y * h))
            else:
                continue

            d = self.calculate_distance(finger_pos, pos)
            if d < threshold and d < min_dist:
                min_dist = d
                closest_bone = bone_key

        return closest_bone

    def draw_skeleton_overlay(self, image, pose_result, right_hand_landmarks, touched_bone_key):
        """Draw skeleton joints + touched bone highlight"""
        h, w = image.shape[:2]

        CONNECTIONS = [
            (11, 12), (11, 13), (13, 15), (12, 14),
            (11, 23), (12, 24), (23, 24),
            (23, 25), (25, 27), (24, 26), (26, 28),
            (0, 11), (0, 12),  # nose to shoulders approx
        ]

        pose_landmarks = None
        if pose_result and pose_result.pose_landmarks:
            pose_landmarks = pose_result.pose_landmarks[0]

        # Update pulse
        self.pulse_scale += 0.05 * self.pulse_direction
        if self.pulse_scale > 1.3 or self.pulse_scale < 1.0:
            self.pulse_direction *= -1

        if pose_landmarks:
            lm_positions = {}
            for i, lm in enumerate(pose_landmarks):
                lm_positions[i] = (int(lm.x * w), int(lm.y * h))

            # Draw connections
            for (i, j) in CONNECTIONS:
                if i in lm_positions and j in lm_positions:
                    cv2.line(image, lm_positions[i], lm_positions[j],
                             (100, 140, 220), 2, cv2.LINE_AA)

            # Draw bone points
            for bone_key, bone_info in BONE_DATA.items():
                idx = bone_info['landmark']
                if idx not in lm_positions:
                    continue
                pos = lm_positions[idx]
                is_touched = (bone_key == touched_bone_key)

                if is_touched:
                    r = int(12 * self.pulse_scale)
                    for ring in range(3, 0, -1):
                        alpha = 0.2 + (ring / 3) * 0.5
                        cv2.circle(image, pos, r + (3-ring)*4,
                                   (0, int(220*alpha), int(255*alpha)), -1)
                    cv2.circle(image, pos, r, (0, 230, 255), 3)
                    # Label
                    label = bone_info['name']
                    sz = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
                    lx = pos[0] - sz[0]//2
                    ly = pos[1] - r - 8
                    cv2.rectangle(image, (lx-4, ly-sz[1]-4), (lx+sz[0]+4, ly+4), (0,0,0), -1)
                    cv2.putText(image, label, (lx, ly), cv2.FONT_HERSHEY_SIMPLEX,
                                0.5, (0, 230, 255), 1, cv2.LINE_AA)
                else:
                    cv2.circle(image, pos, 5, (160, 190, 230), 1)
                    cv2.circle(image, pos, 3, (160, 190, 230), -1)

        # Draw right index finger tip
        if right_hand_landmarks:
            tip = right_hand_landmarks[8]
            tip_pos = (int(tip.x * w), int(tip.y * h))
            if self.is_index_finger_extended(right_hand_landmarks):
                cv2.circle(image, tip_pos, 10, (0, 255, 120), 2)
                cv2.circle(image, tip_pos, 5, (0, 255, 120), -1)

        # Scan line
        self.scan_line_y = (self.scan_line_y + 3) % h
        ov = image.copy()
        cv2.line(ov, (0, self.scan_line_y), (w, self.scan_line_y), (0, 200, 255), 1)
        cv2.addWeighted(ov, 0.15, image, 0.85, 0, image)

    def process_frame(self, image):
        h, w = image.shape[:2]
        self.frame_timestamp_ms += 33  # ~30fps

        # Convert to RGB MediaPipe Image
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        # Run pose
        pose_result = None
        try:
            pose_result = self.pose_landmarker.detect_for_video(mp_image, self.frame_timestamp_ms)
            self._last_pose = pose_result
        except Exception as e:
            print(f"Pose error: {e}")
            pose_result = self._last_pose

        # Run hand
        hand_result = None
        try:
            hand_result = self.hand_landmarker.detect_for_video(mp_image, self.frame_timestamp_ms)
            self._last_hands = hand_result
        except Exception as e:
            print(f"Hand error: {e}")
            hand_result = self._last_hands

        right_hand = self.find_right_hand(hand_result)

        # Detect touch
        touched_bone = self.detect_touch(right_hand, pose_result, h, w)
        current_time = time.time()

        # ---- Lock-on logic ----
        in_cooldown = current_time < self.bone_detection_cooldown_until

        if touched_bone:                          # finger is near a bone this frame
            self.no_touch_count = 0
            # During 3s cooldown after a detection, do not scan for / accept a new bone
            if in_cooldown:
                # Standby: keep showing current bone; ignore new bone detection until cooldown ends
                pass
            else:
                if touched_bone == self.current_candidate:
                    self.stable_touch_count += 1
                else:
                    # Switched candidate — reset confidence
                    self.current_candidate = touched_bone
                    self.stable_touch_count = 1

                # Promote to displayed bone once we have enough stable frames
                if (self.stable_touch_count >= self.stable_touch_threshold and
                        touched_bone != self.touched_bone):
                    self.touched_bone = touched_bone
                    self.touched_bone_lock_time = current_time
                    self.last_touch_time = current_time
                    self.bone_detection_cooldown_until = current_time + self.bone_detection_cooldown_seconds
                    self.stats['total_touches'] += 1
                    if touched_bone not in self.discovered_bones:
                        self.discovered_bones.add(touched_bone)
                        self.stats['unique_bones'] = len(self.discovered_bones)

        else:                                     # no touch detected this frame
            self.no_touch_count += 1
            # Clear ONLY if:
            #   (a) we've had no touch for no_touch_clear_frames consecutive frames, AND
            #   (b) the minimum hold time has elapsed
            if (self.no_touch_count >= self.no_touch_clear_frames and
                    self.touched_bone is not None and
                    (current_time - self.touched_bone_lock_time) >= self.bone_hold_seconds):
                self.touched_bone = None
                self.current_candidate = None
                self.stable_touch_count = 0

        # Draw
        self.draw_skeleton_overlay(image, pose_result, right_hand, self.touched_bone)

        return image, self.touched_bone, self.stats


# ---- Global state ----
processor = SkeleVisionProcessor()
cap = None

# Camera index: Set via environment variable CAMERA_INDEX (0, 1, 2, etc.)
# Or leave as None to auto-detect (prefers external cameras)
# Default: None (auto-detect, but will prefer index 1+ over index 0)
_camera_index = None
try:
    cam_idx = os.environ.get('CAMERA_INDEX', '')
    if cam_idx:
        _camera_index = int(cam_idx)
        print(f"Camera index set via environment: {_camera_index}")
except ValueError:
    _camera_index = None

# Shared frame buffer — background thread writes, Flask streaming thread reads
_frame_buffer = None
_frame_lock = threading.Lock()
_camera_thread = None
_camera_restart_flag = False


def detect_available_cameras(max_cameras=5):
    """Detect all available cameras and return their indices"""
    available = []
    for i in range(max_cameras):
        # Try DirectShow backend on Windows (more reliable)
        test_cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if test_cap.isOpened():
            # Try to read a frame to verify it actually works
            ret, test_frame = test_cap.read()
            if ret and test_frame is not None:
                available.append(i)
            test_cap.release()
    return available


def init_camera():
    global cap, _camera_index
    
    # Close existing camera if any
    if cap is not None:
        cap.release()
        cap = None
    
    # If specific camera index is set, use it
    if _camera_index is not None:
        # Try DirectShow backend on Windows first (more reliable)
        cap = cv2.VideoCapture(_camera_index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            # Fallback to default backend
            cap = cv2.VideoCapture(_camera_index)
        
        if cap.isOpened():
            # Verify camera actually works by reading a test frame
            ret, test_frame = cap.read()
            if ret and test_frame is not None:
                print(f"Using specified camera index: {_camera_index}")
            else:
                print(f"Warning: Camera index {_camera_index} opened but not reading frames, trying auto-detect...")
                cap.release()
                cap = None
        else:
            print(f"Warning: Camera index {_camera_index} not available, trying auto-detect...")
            cap = None
    
    # Auto-detect: try all cameras
    if cap is None or not cap.isOpened():
        available = detect_available_cameras()
        print(f"Available cameras detected: {available}")
        
        if available:
            # Separate external cameras (index 1+) from built-in (index 0)
            external_cameras = [idx for idx in available if idx > 0]
            builtin_camera = [0] if 0 in available else []
            
            # Try ALL external cameras first, in order
            for idx in external_cameras:
                print(f"Trying external camera index: {idx}...")
                # Try DirectShow backend first
                test_cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
                if not test_cap.isOpened():
                    test_cap = cv2.VideoCapture(idx)
                
                if test_cap.isOpened():
                    # Verify it actually reads frames
                    ret, test_frame = test_cap.read()
                    if ret and test_frame is not None:
                        # This camera works! Use it
                        cap = test_cap
                        print(f"✓ Using camera index: {idx} (external camera - Logitech C930e)")
                        break
                    else:
                        print(f"  Camera {idx} opened but not reading frames")
                        test_cap.release()
                else:
                    print(f"  Camera {idx} could not be opened")
            
            # Only try built-in camera if no external camera worked
            if cap is None or not cap.isOpened():
                if builtin_camera:
                    print(f"Trying built-in camera index: 0...")
                    test_cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                    if not test_cap.isOpened():
                        test_cap = cv2.VideoCapture(0)
                    
                    if test_cap.isOpened():
                        # Verify it reads frames
                        ret, test_frame = test_cap.read()
                        if ret and test_frame is not None:
                            cap = test_cap
                            print(f"✓ Using camera index: 0 (built-in camera)")
                        else:
                            print(f"  Built-in camera opened but not reading frames")
                            test_cap.release()
                    else:
                        print(f"  Built-in camera could not be opened")
    
    if cap is not None and cap.isOpened():
        # Set camera properties
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Give camera a moment to stabilize
        time.sleep(0.2)
        
        # Read a few frames to "warm up" the camera
        for _ in range(5):
            cap.read()
        
        print("Camera initialized successfully")
    else:
        print("ERROR: No cameras found or cameras not reading frames!")


def _camera_loop():
    """Runs in a single dedicated daemon thread — MediaPipe landmarkers must
    always be called from the same thread in VIDEO mode."""
    global cap, _frame_buffer, _camera_restart_flag
    init_camera()

    while True:
        # Check if camera needs to be restarted
        if _camera_restart_flag:
            _camera_restart_flag = False
            if cap:
                cap.release()
                cap = None
            init_camera()
            time.sleep(0.5)  # Give camera time to initialize
        
        if cap is None or not cap.isOpened():
            err = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(err, "Camera not found", (60, 240),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 80, 255), 2)
            ok, buf = cv2.imencode('.jpg', err)
        else:
            ret, frame = cap.read()
            if not ret or frame is None:
                # Camera might have disconnected, try to reinitialize
                print("Warning: Camera not reading frames, attempting reinitialize...")
                time.sleep(0.5)
                if cap:
                    cap.release()
                    cap = None
                init_camera()
                time.sleep(0.5)
                continue
            
            # Check if frame is valid (not all black/green)
            if frame.size == 0:
                time.sleep(0.01)
                continue
                
            frame = cv2.flip(frame, 1)
            try:
                frame, _, _ = processor.process_frame(frame)
            except RuntimeError as ex:
                if 'cannot schedule new futures after shutdown' in str(ex):
                    break   # Python is shutting down — exit the loop quietly
                print(f"Frame error: {ex}")
            except Exception as ex:
                print(f"Frame error: {ex}")
            ok, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 88])

        if ok:
            with _frame_lock:
                _frame_buffer = buf.tobytes()


def _ensure_camera_thread():
    global _camera_thread
    if _camera_thread is None or not _camera_thread.is_alive():
        _camera_thread = threading.Thread(target=_camera_loop, daemon=True)
        _camera_thread.start()


def generate_frames():
    """Streaming generator — reads from the shared buffer produced by _camera_loop."""
    _ensure_camera_thread()
    while True:
        with _frame_lock:
            frame_bytes = _frame_buffer
        if frame_bytes is None:
            time.sleep(0.01)
            continue
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(0.01)  # ~100 fps cap for the HTTP stream


# ---- Routes ----
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/scanner')
def scanner():
    return render_template('scanner.html')


@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/api/stats')
def get_stats():
    return jsonify(processor.stats)


@app.route('/api/touched_bone')
def get_touched_bone():
    if processor.touched_bone:
        info = BONE_DATA[processor.touched_bone].copy()
        info['key'] = processor.touched_bone
        return jsonify(info)
    return jsonify(None)


@app.route('/api/discovered')
def get_discovered():
    result = []
    for key in processor.discovered_bones:
        info = BONE_DATA[key].copy()
        info['key'] = key
        result.append(info)
    return jsonify(result)


@app.route('/api/cameras')
def list_cameras():
    """List all available cameras"""
    available = detect_available_cameras()
    cameras = []
    for idx in available:
        # Try DirectShow first
        test_cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
        if not test_cap.isOpened():
            test_cap = cv2.VideoCapture(idx)
        
        if test_cap.isOpened():
            # Verify it reads frames
            ret, test_frame = test_cap.read()
            if ret and test_frame is not None:
                # Try to get camera name (may not work on all systems)
                name = f"Camera {idx}"
                try:
                    # Some backends support getting camera name
                    backend = test_cap.getBackendName()
                    name = f"Camera {idx} ({backend})"
                except:
                    pass
                cameras.append({'index': idx, 'name': name, 'working': True})
            test_cap.release()
    return jsonify({'cameras': cameras, 'current': _camera_index})


@app.route('/api/switch_camera', methods=['POST'])
def switch_camera():
    """Switch to a specific camera index"""
    global cap, _camera_index, _camera_restart_flag
    
    data = request.json or {}
    camera_index = data.get('index')
    
    if camera_index is None:
        return jsonify({'error': 'Missing camera index'}), 400
    
    try:
        camera_index = int(camera_index)
    except ValueError:
        return jsonify({'error': 'Invalid camera index'}), 400
    
    # Test if camera is available
    test_cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
    if not test_cap.isOpened():
        test_cap = cv2.VideoCapture(camera_index)
    
    if not test_cap.isOpened():
        return jsonify({'error': f'Camera {camera_index} is not available'}), 400
    
    # Verify it reads frames
    ret, test_frame = test_cap.read()
    test_cap.release()
    
    if not ret or test_frame is None:
        return jsonify({'error': f'Camera {camera_index} opened but not reading frames'}), 400
    
    # Set the camera index
    _camera_index = camera_index
    
    # Signal camera thread to restart
    _camera_restart_flag = True
    
    return jsonify({
        'success': True,
        'camera_index': _camera_index,
        'message': f'Switching to camera {camera_index}...'
    })


@app.route('/api/ai_description', methods=['POST'])
def get_ai_description_endpoint():
    data = request.json
    bone_name = data.get('bone_name')
    scientific_name = data.get('scientific_name', '')
    category = data.get('category', '')

    if not bone_name:
        return jsonify({'error': 'Missing bone_name'}), 400

    cache_key = f"{bone_name}_{scientific_name}"
    if cache_key in processor.ai_cache:
        return jsonify({'description': processor.ai_cache[cache_key]})

    try:
        description = get_ai_description(bone_name, scientific_name, category)
        if description:
            processor.ai_cache[cache_key] = description
            return jsonify({'description': description})
        return jsonify({'description': None, 'error': 'AI service unavailable'})
    except Exception as e:
        return jsonify({'description': None, 'error': str(e)})


@app.route('/api/test_ai')
def test_ai():
    result = get_ai_description("Scapula", "Scapula", "Upper Limb")
    return jsonify({'success': result is not None, 'result': result or 'Failed'})




@app.route('/api/chat', methods=['POST'])
def chat_endpoint():
    """Conversational AI endpoint — uses API key from the request (stored client-side)."""
    data = request.json or {}
    user_message = (data.get('message') or '').strip()
    bone_name = data.get('bone_name', 'an unknown bone')
    bone_context = data.get('bone_context', '')
    api_key = (data.get('api_key') or '').strip() or os.environ.get('GEMINI_API_KEY', '')

    if not user_message:
        return jsonify({'error': 'No message provided'}), 400
    if not api_key:
        return jsonify({'error': 'NO_API_KEY'}), 400

    system_prompt = (
        f"You are SkeleVisionAI, an expert anatomist assistant in the SkeleVision AR anatomy app. "
        f"The user is currently exploring the {bone_name}. "
        f"Context: {bone_context} "
        f"Answer questions about this bone and human anatomy. "
        f"Be concise (under 120 words), accurate, and educational. "
        f"Use plain text, no markdown."
    )
    full_message = f"{system_prompt}\n\nUser: {user_message}"

    models = [
        'gemini-2.5-flash-preview-04-17',
        'gemini-2.0-flash',
        'gemini-1.5-flash',
    ]

    for model in models:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={api_key}"
            )
            payload = {
                "contents": [{"role": "user", "parts": [{"text": full_message}]}],
                "generationConfig": {"maxOutputTokens": 300, "temperature": 0.7},
            }
            resp = requests.post(url, json=payload, timeout=20)
            if resp.status_code == 200:
                rj = resp.json()
                text = rj['candidates'][0]['content']['parts'][0]['text']
                return jsonify({'response': text.strip()})
            elif resp.status_code in (404, 400):
                continue   # try next model
            else:
                # Unauthorised, quota, etc.
                err = resp.json().get('error', {}).get('message', 'API error')
                return jsonify({'error': err}), resp.status_code
        except requests.exceptions.Timeout:
            return jsonify({'error': 'Request timed out. Try again.'}), 504
        except Exception:
            continue

    return jsonify({'error': 'All Gemini models unavailable. Check your API key.'}), 503


if __name__ == '__main__':
    print("\n" + "="*52)
    print("  🦴  SkeleVision — Anatomy Scanner v2.0")
    print("="*52)
    print("\n✅  Server starting...")
    print("🌐  Open: http://localhost:5000")
    print("📹  Make sure your webcam is connected!\n")
    print("="*52 + "\n")
    app.run(debug=False, host='0.0.0.0', port=5000, threaded=True)
