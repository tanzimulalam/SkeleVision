import cv2
import mediapipe as mp
import numpy as np
import math
from collections import deque

# Initialize MediaPipe
mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# Bone mapping with landmarks, names, and fun facts
BONE_DATA = {
    # Right side
    'right_shoulder': {
        'landmark': 12,
        'name': 'Clavicle / Scapula',
        'fact': 'Your collarbone helps stabilize your arm.',
        'connections': [11, 14]  # Connect to left shoulder and right elbow
    },
    'right_elbow': {
        'landmark': 14,
        'name': 'Humerus / Ulna',
        'fact': 'The elbow is a hinge joint.',
        'connections': [12, 16]  # Connect to right shoulder and right wrist
    },
    'right_wrist': {
        'landmark': 16,
        'name': 'Radius / Ulna',
        'fact': 'Your radius rotates around the ulna.',
        'connections': [14, 18, 20]  # Connect to right elbow and hand
    },
    'right_hip': {
        'landmark': 24,
        'name': 'Pelvis',
        'fact': 'The pelvis supports your upper body.',
        'connections': [23, 26]  # Connect to left hip and right knee
    },
    'right_knee': {
        'landmark': 26,
        'name': 'Femur / Tibia',
        'fact': 'The femur is the longest bone in the body.',
        'connections': [24, 28]  # Connect to right hip and right ankle
    },
    'right_ankle': {
        'landmark': 28,
        'name': 'Tibia / Fibula',
        'fact': 'Your ankle bears 1.5x your body weight when walking.',
        'connections': [26, 30, 32]  # Connect to right knee and foot
    },
    # Left side
    'left_shoulder': {
        'landmark': 11,
        'name': 'Clavicle / Scapula',
        'fact': 'The scapula is also called the shoulder blade.',
        'connections': [12, 13]  # Connect to right shoulder and left elbow
    },
    'left_elbow': {
        'landmark': 13,
        'name': 'Humerus / Ulna',
        'fact': 'Fun fact: the funny bone is actually the ulnar nerve.',
        'connections': [11, 15]  # Connect to left shoulder and left wrist
    },
    'left_wrist': {
        'landmark': 15,
        'name': 'Radius / Ulna',
        'fact': 'The wrist contains 8 small carpal bones.',
        'connections': [13, 17, 19]  # Connect to left elbow and hand
    },
    'left_hip': {
        'landmark': 23,
        'name': 'Pelvis',
        'fact': 'The hip joint is a ball-and-socket joint.',
        'connections': [24, 25]  # Connect to right hip and left knee
    },
    'left_knee': {
        'landmark': 25,
        'name': 'Femur / Tibia',
        'fact': 'The kneecap protects the knee joint.',
        'connections': [23, 27]  # Connect to left hip and left ankle
    },
    'left_ankle': {
        'landmark': 27,
        'name': 'Tibia / Fibula',
        'fact': 'The fibula is mostly for muscle attachment.',
        'connections': [25, 29, 31]  # Connect to left knee and foot
    },
}

# Pose landmark connections for skeleton drawing
POSE_CONNECTIONS = [
    # Face (simplified)
    (0, 1), (1, 2), (2, 3), (3, 7),
    # Upper body
    (11, 12),  # Shoulders
    (11, 13), (13, 15),  # Left arm
    (12, 14), (14, 16),  # Right arm
    # Torso
    (11, 23), (12, 24),  # Shoulders to hips
    (23, 24),  # Hips
    # Lower body
    (23, 25), (25, 27), (27, 29), (27, 31),  # Left leg
    (24, 26), (26, 28), (28, 30), (28, 32),  # Right leg
]

class SkeleVision:
    def __init__(self):
        self.holistic = mp_holistic.Holistic(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            refine_face_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.touched_bone = None
        self.touch_cooldown = 0
        self.pulse_scale = 1.0
        self.pulse_direction = 1
        self.discovered_bones = deque(maxlen=10)  # History of discovered bones
        
    def calculate_distance(self, point1, point2):
        """Calculate Euclidean distance between two points"""
        if point1 is None or point2 is None:
            return float('inf')
        return math.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    def detect_touch(self, hand_landmarks, pose_landmarks, image_shape):
        """Detect if hand is touching any body part"""
        if hand_landmarks is None or pose_landmarks is None:
            return None
        
        # Get index finger tip (landmark 8)
        h, w = image_shape[:2]
        index_tip = hand_landmarks.landmark[8]
        finger_pos = (int(index_tip.x * w), int(index_tip.y * h))
        
        # Check distance to each bone landmark
        min_distance = float('inf')
        closest_bone = None
        touch_threshold = 50  # pixels
        
        for bone_key, bone_info in BONE_DATA.items():
            landmark_idx = bone_info['landmark']
            pose_landmark = pose_landmarks.landmark[landmark_idx]
            pose_pos = (int(pose_landmark.x * w), int(pose_landmark.y * h))
            
            distance = self.calculate_distance(finger_pos, pose_pos)
            if distance < touch_threshold and distance < min_distance:
                min_distance = distance
                closest_bone = bone_key
        
        return closest_bone if closest_bone else None
    
    def draw_glowing_line(self, image, pt1, pt2, color, thickness=3, glow_layers=3):
        """Draw a glowing line with multiple layers for glow effect"""
        if pt1 is None or pt2 is None:
            return
        
        # Draw multiple layers with decreasing opacity for glow
        for i in range(glow_layers, 0, -1):
            alpha = 0.3 + (i / glow_layers) * 0.7
            layer_color = tuple(int(c * alpha) for c in color)
            layer_thickness = thickness + (glow_layers - i) * 2
            cv2.line(image, pt1, pt2, layer_color, layer_thickness)
    
    def draw_glowing_circle(self, image, center, radius, color, glow_layers=3):
        """Draw a glowing circle with multiple layers"""
        if center is None:
            return
        
        for i in range(glow_layers, 0, -1):
            alpha = 0.2 + (i / glow_layers) * 0.8
            layer_color = tuple(int(c * alpha) for c in color)
            layer_radius = int(radius + (glow_layers - i) * 3)
            cv2.circle(image, center, layer_radius, layer_color, -1)
    
    def draw_skeleton(self, image, pose_landmarks, touched_bone_key=None):
        """Draw the glowing skeleton overlay"""
        if pose_landmarks is None:
            return
        
        h, w = image.shape[:2]
        base_color = (255, 255, 255)  # Cyan/white
        touched_color = (0, 255, 255)  # Bright yellow
        
        # Draw connections (bones)
        for connection in POSE_CONNECTIONS:
            start_idx, end_idx = connection
            start_landmark = pose_landmarks.landmark[start_idx]
            end_landmark = pose_landmarks.landmark[end_idx]
            
            start_pos = (int(start_landmark.x * w), int(start_landmark.y * h))
            end_pos = (int(end_landmark.x * w), int(end_landmark.y * h))
            
            # Check if this connection involves the touched bone
            is_touched = False
            if touched_bone_key:
                bone_info = BONE_DATA[touched_bone_key]
                if start_idx == bone_info['landmark'] or end_idx == bone_info['landmark']:
                    is_touched = True
            
            color = touched_color if is_touched else base_color
            self.draw_glowing_line(image, start_pos, end_pos, color, thickness=2)
        
        # Draw joints
        for bone_key, bone_info in BONE_DATA.items():
            landmark_idx = bone_info['landmark']
            landmark = pose_landmarks.landmark[landmark_idx]
            joint_pos = (int(landmark.x * w), int(landmark.y * h))
            
            is_touched = (bone_key == touched_bone_key)
            color = touched_color if is_touched else base_color
            radius = int(8 * self.pulse_scale) if is_touched else 6
            
            self.draw_glowing_circle(image, joint_pos, radius, color)
            cv2.circle(image, joint_pos, radius, color, 2)
    
    def draw_bone_label(self, image, bone_key, pose_landmarks):
        """Draw label and info box for touched bone"""
        if bone_key is None or pose_landmarks is None:
            return
        
        bone_info = BONE_DATA[bone_key]
        landmark_idx = bone_info['landmark']
        landmark = pose_landmarks.landmark[landmark_idx]
        
        h, w = image.shape[:2]
        label_pos = (int(landmark.x * w) + 20), int(landmark.y * h) - 20
        
        # Draw label background
        label_text = bone_info['name']
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.7
        thickness = 2
        
        (text_width, text_height), baseline = cv2.getTextSize(label_text, font, font_scale, thickness)
        
        # Label box
        label_box_top = label_pos[1] - text_height - 10
        label_box_bottom = label_pos[1] + 5
        label_box_left = label_pos[0] - 5
        label_box_right = label_pos[0] + text_width + 5
        
        overlay = image.copy()
        cv2.rectangle(overlay, (label_box_left, label_box_top), 
                     (label_box_right, label_box_bottom), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
        
        # Draw label text
        cv2.putText(image, label_text, label_pos, font, font_scale, (0, 255, 255), thickness)
        
        # Draw info box at bottom
        fact_text = bone_info['fact']
        fact_lines = self.wrap_text(fact_text, 50)
        
        info_box_height = len(fact_lines) * 30 + 20
        info_box_y = h - info_box_height - 20
        info_box_x = 20
        info_box_width = w - 40
        
        # Info box background
        overlay = image.copy()
        cv2.rectangle(overlay, (info_box_x, info_box_y), 
                     (info_box_x + info_box_width, info_box_y + info_box_height), 
                     (20, 20, 40), -1)
        cv2.addWeighted(overlay, 0.8, image, 0.2, 0, image)
        cv2.rectangle(image, (info_box_x, info_box_y), 
                     (info_box_x + info_box_width, info_box_y + info_box_height), 
                     (0, 255, 255), 2)
        
        # Draw fact text
        for i, line in enumerate(fact_lines):
            y_pos = info_box_y + 30 + i * 30
            cv2.putText(image, line, (info_box_x + 10, y_pos), 
                       font, 0.6, (255, 255, 255), 1)
    
    def wrap_text(self, text, max_width):
        """Wrap text to fit within max_width characters"""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= max_width:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines
    
    def draw_discovery_history(self, image):
        """Draw sidebar with discovered bones history"""
        if not self.discovered_bones:
            return
        
        h, w = image.shape[:2]
        sidebar_x = w - 200
        sidebar_y = 20
        sidebar_width = 180
        
        # Sidebar background
        overlay = image.copy()
        cv2.rectangle(overlay, (sidebar_x, sidebar_y), 
                     (w - 10, h - 20), (10, 10, 30), -1)
        cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
        
        # Title
        cv2.putText(image, "Discovered:", (sidebar_x + 10, sidebar_y + 25), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        
        # List discovered bones
        y_offset = sidebar_y + 50
        for i, bone_key in enumerate(reversed(list(self.discovered_bones))):
            if y_offset > h - 40:
                break
            bone_name = BONE_DATA[bone_key]['name'].split('/')[0].strip()
            cv2.putText(image, f"{i+1}. {bone_name}", (sidebar_x + 10, y_offset), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
            y_offset += 25
    
    def update_pulse(self):
        """Update pulse animation for touched bone"""
        if self.touched_bone:
            self.pulse_scale += 0.1 * self.pulse_direction
            if self.pulse_scale >= 1.5:
                self.pulse_direction = -1
            elif self.pulse_scale <= 1.0:
                self.pulse_direction = 1
        else:
            self.pulse_scale = 1.0
    
    def process_frame(self, image):
        """Process a single frame"""
        # Note: image is already flipped in run() for mirror effect
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Process with MediaPipe
        results = self.holistic.process(rgb_image)
        
        # Detect touch
        touched_bone = None
        if results.left_hand_landmarks:
            touched_bone = self.detect_touch(results.left_hand_landmarks, 
                                            results.pose_landmarks, image.shape)
        if touched_bone is None and results.right_hand_landmarks:
            touched_bone = self.detect_touch(results.right_hand_landmarks, 
                                            results.pose_landmarks, image.shape)
        
        # Update touched bone with cooldown
        if touched_bone and touched_bone != self.touched_bone:
            self.touched_bone = touched_bone
            self.touch_cooldown = 30  # frames
            if touched_bone not in self.discovered_bones:
                self.discovered_bones.append(touched_bone)
        elif self.touch_cooldown > 0:
            self.touch_cooldown -= 1
        else:
            self.touched_bone = None
        
        # Draw skeleton
        if results.pose_landmarks:
            self.draw_skeleton(image, results.pose_landmarks, self.touched_bone)
        
        # Draw labels and info
        if self.touched_bone and results.pose_landmarks:
            self.draw_bone_label(image, self.touched_bone, results.pose_landmarks)
        
        # Draw discovery history
        self.draw_discovery_history(image)
        
        # Update pulse animation
        self.update_pulse()
        
        # Draw hand landmarks (optional, for debugging)
        # if results.left_hand_landmarks:
        #     mp_drawing.draw_landmarks(image, results.left_hand_landmarks, 
        #                              mp_holistic.HAND_CONNECTIONS)
        # if results.right_hand_landmarks:
        #     mp_drawing.draw_landmarks(image, results.right_hand_landmarks, 
        #                              mp_holistic.HAND_CONNECTIONS)
        
        return image
    
    def draw_startup_screen(self, image):
        """Draw startup instructions"""
        h, w = image.shape[:2]
        
        # Semi-transparent overlay
        overlay = image.copy()
        cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
        
        # Title
        title = "SkeleVision"
        subtitle = "Touch the Bones, Learn the Names"
        instructions = [
            "1. Stand in front of your webcam",
            "2. Wait for the skeleton to appear",
            "3. Touch any body part with your finger",
            "4. Learn bone names and fun facts!",
            "",
            "Press 'q' to quit"
        ]
        
        font_large = cv2.FONT_HERSHEY_SIMPLEX
        font_small = cv2.FONT_HERSHEY_SIMPLEX
        
        # Draw title
        (text_width, text_height), _ = cv2.getTextSize(title, font_large, 2, 4)
        title_x = (w - text_width) // 2
        title_y = h // 2 - 150
        cv2.putText(image, title, (title_x, title_y), font_large, 2, (0, 255, 255), 4)
        
        # Draw subtitle
        (text_width, text_height), _ = cv2.getTextSize(subtitle, font_small, 1, 2)
        subtitle_x = (w - text_width) // 2
        subtitle_y = title_y + 50
        cv2.putText(image, subtitle, (subtitle_x, subtitle_y), font_small, 1, (255, 255, 255), 2)
        
        # Draw instructions
        start_y = subtitle_y + 80
        for i, instruction in enumerate(instructions):
            y_pos = start_y + i * 35
            if instruction:
                (text_width, _), _ = cv2.getTextSize(instruction, font_small, 0.7, 1)
                x_pos = (w - text_width) // 2
                cv2.putText(image, instruction, (x_pos, y_pos), font_small, 0.7, (200, 200, 200), 1)
    
    def run(self):
        """Main loop"""
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        print("🎯 SkeleVision is running!")
        print("📋 Touch your body parts to learn bone names!")
        print("Press 'q' to quit")
        
        startup_frames = 90  # Show startup screen for 3 seconds at 30fps
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame = cv2.flip(frame, 1)  # Mirror effect
            
            # Show startup screen for first few frames
            if frame_count < startup_frames:
                self.draw_startup_screen(frame)
            else:
                frame = self.process_frame(frame)
                
                # Add title overlay (semi-transparent)
                overlay = frame.copy()
                cv2.rectangle(overlay, (10, 10), (600, 50), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
                cv2.putText(frame, "SkeleVision - Touch the Bones, Learn the Names", 
                           (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
            frame_count += 1
            cv2.imshow('SkeleVision', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    app = SkeleVision()
    app.run()
