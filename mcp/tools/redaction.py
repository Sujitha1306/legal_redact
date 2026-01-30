import os
import shutil
import uuid
import re
import base64
import numpy as np
import cv2
import spacy
import easyocr
import fitz  # PyMuPDF
import mediapipe as mp
from pyzbar.pyzbar import decode as decode_qr
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# --- 1. Initialization (Fail Fast if missing) ---
print("Initializing AI Models...")
try:
    nlp = spacy.load("en_core_web_md")
    reader = easyocr.Reader(['en'], gpu=False)
    
    # MediaPipe Face Detection (Much better than Haar)
    mp_face_detection = mp.solutions.face_detection
    face_detector = mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5)
    
    print("✅ All AI models loaded successfully.")
except Exception as e:
    print(f"❌ CRITICAL ERROR loading models: {e}")
    raise e

# --- 2. Helper Functions ---

def derive_key(password: bytes, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100000)
    return base64.urlsafe_b64encode(kdf.derive(password))

def get_image_from_file(path):
    """Handles Images AND PDFs (renders first page of PDF for preview)"""
    if path.lower().endswith('.pdf'):
        doc = fitz.open(path)
        page = doc.load_page(0)
        pix = page.get_pixmap()
        img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
        if pix.n == 4: # RGBA to BGR
            img_data = cv2.cvtColor(img_data, cv2.COLOR_RGBA2BGR)
        else: # RGB to BGR
            img_data = cv2.cvtColor(img_data, cv2.COLOR_RGB2BGR)
        return img_data
    else:
        return cv2.imread(path)

# --- 3. Robust Redaction Logic ---

def redact_image_content(img: np.ndarray) -> np.ndarray:
    """Applies Face Blur, OCR Redaction, and QR blocking."""
    if img is None: return None
    
    vis = img.copy()
    h, w, _ = vis.shape

    # A. Face Detection (MediaPipe)
    results = face_detector.process(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB))
    if results.detections:
        for detection in results.detections:
            bboxC = detection.location_data.relative_bounding_box
            x = int(bboxC.xmin * w)
            y = int(bboxC.ymin * h)
            bw = int(bboxC.width * w)
            bh = int(bboxC.height * h)
            
            # Ensure within bounds
            x, y = max(0, x), max(0, y)
            
            # Strong Blur
            roi = vis[y:y+bh, x:x+bw]
            if roi.size > 0:
                vis[y:y+bh, x:x+bw] = cv2.GaussianBlur(roi, (99, 99), 30)
                # Draw black box over eyes for extra security
                cv2.rectangle(vis, (x, y + int(bh*0.2)), (x+bw, y + int(bh*0.5)), (0,0,0), -1)

    # B. OCR & Text Redaction
    # PII Regex Patterns
    patterns = {
        'EMAIL': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'PHONE': r'\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b',
        'SSN': r'\b\d{3}-\d{2}-\d{4}\b',
        'DATE': r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',
        'MONEY': r'\$\d+(?:,\d{3})*(?:\.\d{2})?'
    }

    ocr_results = reader.readtext(vis)
    for (bbox, text, prob) in ocr_results:
        redact_it = False
        
        # 1. Regex Check
        for p_name, pat in patterns.items():
            if re.search(pat, text, re.IGNORECASE):
                redact_it = True
                break
        
        # 2. NLP Check (Names, Orgs)
        if not redact_it:
            doc = nlp(text)
            for ent in doc.ents:
                if ent.label_ in ['PERSON', 'ORG', 'GPE', 'FAC']:
                    redact_it = True
                    break

        if redact_it:
            # Draw black rectangle
            tl = tuple(map(int, bbox[0]))
            br = tuple(map(int, bbox[2]))
            cv2.rectangle(vis, tl, br, (0, 0, 0), -1)

    # C. QR Code Redaction
    decoded_objs = decode_qr(vis)
    for obj in decoded_objs:
        points = obj.polygon
        if len(points) == 4:
            pts = np.array(points, dtype=np.int32)
            cv2.fillPoly(vis, [pts], (0, 0, 0))

    return vis

# --- 4. Main API Functions ---

def perform_redaction(source_path: str, output_dir: str, password_str: str) -> str:
    """
    Encrypts original file, creates visual redaction, and appends encrypted data to the image.
    """
    try:
        # 1. Read & Encrypt Original
        with open(source_path, 'rb') as f:
            original_data = f.read()
            
        original_ext = os.path.splitext(source_path)[1]
        salt = os.urandom(16)
        key = derive_key(password_str.encode(), salt)
        fernet = Fernet(key)
        
        # Payload = Extension | Original Data
        payload = original_ext.encode() + b'|' + original_data
        encrypted_data = fernet.encrypt(payload)
        
        # 2. Create Redacted Visual (Preview)
        img = get_image_from_file(source_path)
        if img is None:
            raise ValueError("Could not process file as image/pdf")
            
        redacted_img = redact_image_content(img)
        
        # 3. Save "Container" Image
        # We generate a PNG.
        output_filename = f"secure_{uuid.uuid4().hex}.png"
        output_path = os.path.join(output_dir, output_filename)
        
        # Save the visual part
        cv2.imwrite(output_path, redacted_img)
        
        # 4. Append Encrypted Data (The "Append" Method)
        # Structure: [PNG_BYTES] [SEPARATOR] [SALT(16)] [ENCRYPTED_DATA]
        separator = b'<<SECURE_REDACT_DATA>>'
        
        with open(output_path, 'ab') as f:
            f.write(separator)
            f.write(salt)
            f.write(encrypted_data)
            
        return output_path

    except Exception as e:
        print(f"Redaction Error: {e}")
        raise e

def perform_decoding(container_path: str, output_dir: str, password_str: str) -> str:
    """
    Reads the appended data from the container image and restores the original file.
    """
    separator = b'<<SECURE_REDACT_DATA>>'
    
    try:
        with open(container_path, 'rb') as f:
            file_bytes = f.read()
            
        # Find split point
        split_index = file_bytes.find(separator)
        if split_index == -1:
            raise ValueError("No secure data found in this file.")
            
        # Extract visual vs hidden
        # visual_data = file_bytes[:split_index] # Not needed
        hidden_data = file_bytes[split_index + len(separator):]
        
        salt = hidden_data[:16]
        ciphertext = hidden_data[16:]
        
        # Decrypt
        key = derive_key(password_str.encode(), salt)
        fernet = Fernet(key)
        decrypted_payload = fernet.decrypt(ciphertext)
        
        # Parse extension
        parts = decrypted_payload.split(b'|', 1)
        original_ext = parts[0].decode('utf-8')
        original_content = parts[1]
        
        # Save Restored
        output_filename = f"restored_{uuid.uuid4().hex}{original_ext}"
        output_path = os.path.join(output_dir, output_filename)
        
        with open(output_path, 'wb') as f:
            f.write(original_content)
            
        return output_path

    except Exception as e:
        print(f"Restoration Error: {e}")
        raise e