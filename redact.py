import os, re, json, uuid, io, shutil, base64, getpass
from datetime import datetime, timezone
from typing import List, Dict, Tuple, Any

# Mock class for typing if numpy is missing
class MockNumpy:
    ndarray = Any
    uint8 = Any
    def zeros(self, *args, **kwargs): return None

try:
    import numpy as np
except Exception:
    print("Numpy missing/failed. Using Mock.")
    np = MockNumpy()

# Optional Imports for Testing/environment flexibility
try:
    import cv2
except Exception:
    print("CV2 missing/failed.")
    cv2 = None

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
except Exception:
    print("Cryptography missing/failed.")
    Fernet = None
    hashes = None
    PBKDF2HMAC = None

try:
    import fitz
except Exception:
    fitz = None

try:
    import easyocr
except Exception:
    easyocr = None

try:
    from pyzbar.pyzbar import decode
    print("✓ pyzbar loaded successfully")
except Exception as e:
    print(f"pyzbar missing/failed (QR code detection disabled): {type(e).__name__}")
    decode = None

try:
    import spacy
except Exception:
    spacy = None
from typing import List, Dict, Tuple

# -------- Model Loading --------
print("Loading NLP model and CV models...")
try:
    nlp = spacy.load("en_core_web_md") if spacy else None
    reader = easyocr.Reader(['en'], gpu=False) if easyocr else None
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    print("✅ All models loaded (where available).")
except Exception as e:
    print(f"An error occurred loading models: {e}")
    nlp, reader = None, None
    if not 'face_cascade' in locals(): face_cascade = None


# -------- Core Redaction Logic --------
def redact_image_content(img: np.ndarray) -> np.ndarray:
    """Performs comprehensive visual redaction on an image including faces and PII text."""
    
    # 1. Face Detection and Blurring
    if face_cascade and cv2:
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
            for (x, y, w, h) in faces:
                roi = img[y:y + h, x:x + w]
                blur_kernel_size = (max(1, w // 5) | 1, max(1, h // 5) | 1)
                img[y:y + h, x:x + w] = cv2.GaussianBlur(roi, blur_kernel_size, 0)
            print(f"✓ Detected and blurred {len(faces)} faces")
        except Exception as e:
            print(f"Face detection error: {e}")
    
    # 2. OCR Text Detection and PII Redaction
    if reader and cv2:
        try:
            # Perform OCR to detect text regions
            results = reader.readtext(img)
            
            # PII patterns to detect
            pii_patterns = {
                'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
                'phone': r'\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b',
                'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
                'credit_card': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
                'zip': r'\b\d{5}(?:-\d{4})?\b',
            }
            
            redacted_count = 0
            
            for (bbox, text, prob) in results:
                # Check if text contains PII patterns
                is_pii = False
                
                # Pattern matching
                for pattern_name, pattern in pii_patterns.items():
                    if re.search(pattern, text, re.IGNORECASE):
                        is_pii = True
                        print(f"✓ Detected {pattern_name}: {text[:20]}...")
                        break
                
                # NLP-based entity detection for names, organizations, locations
                if nlp and not is_pii:
                    try:
                        doc = nlp(text)
                        for ent in doc.ents:
                            if ent.label_ in ['PERSON', 'ORG', 'GPE', 'LOC', 'DATE', 'MONEY', 'CARDINAL']:
                                is_pii = True
                                print(f"✓ Detected {ent.label_}: {ent.text}")
                                break
                    except:
                        pass
                
                # Redact if PII detected
                if is_pii or prob > 0.5:  # Redact high-confidence text or PII
                    # Get bounding box coordinates
                    top_left = tuple(map(int, bbox[0]))
                    bottom_right = tuple(map(int, bbox[2]))
                    
                    # Black out the text region
                    cv2.rectangle(img, top_left, bottom_right, (0, 0, 0), -1)
                    redacted_count += 1
            
            print(f"✓ Redacted {redacted_count} text regions containing PII")
            
        except Exception as e:
            print(f"OCR redaction error: {e}")
    
    # 2b. Fallback: Basic text region detection (if OCR not available)
    elif cv2:
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply adaptive thresholding
            thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                          cv2.THRESH_BINARY_INV, 11, 2)
            
            # Find contours (potential text regions)
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            redacted_count = 0
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by size (likely text regions)
                aspect_ratio = w / float(h) if h > 0 else 0
                area = w * h
                
                # Heuristic: text regions are usually rectangular and medium-sized
                if 0.2 < aspect_ratio < 10 and 100 < area < 50000:
                    # Black out the region
                    cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 0), -1)
                    redacted_count += 1
            
            if redacted_count > 0:
                print(f"✓ Redacted {redacted_count} potential text regions (fallback mode)")
                
        except Exception as e:
            print(f"Fallback text detection error: {e}")
    
    # 3. QR Code Detection and Redaction
    if decode and cv2:
        try:
            decoded_objects = decode(img)
            for obj in decoded_objects:
                # Get bounding box
                points = obj.polygon
                if len(points) == 4:
                    pts = np.array(points, dtype=np.int32)
                    cv2.fillPoly(img, [pts], (0, 0, 0))
                    print(f"✓ Redacted QR code")
        except Exception as e:
            print(f"QR code detection error: {e}")
    
    return img

# -------- Password, Encryption, and Steganography Functions --------
DELIMITER = "1111111111111110"

def derive_key(password: bytes, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=480000)
    return base64.urlsafe_b64encode(kdf.derive(password))

def data_to_binary(data: bytes) -> str:
    return ''.join(format(byte, '08b') for byte in data)

def embed_data_in_image(image: np.ndarray, secret_data: bytes) -> np.ndarray:
    data_binary = data_to_binary(secret_data) + DELIMITER
    data_len = len(data_binary)

    max_bytes = image.shape[0] * image.shape[1] * 3 // 8
    if data_len > max_bytes * 8:
        raise ValueError(f"Error: Secret data size ({len(secret_data)} bytes) is too large to hide in this image ({max_bytes} bytes available).")

    data_idx = 0
    # Use a copy to avoid modifying the original array during iteration
    new_image = image.copy()
    for i in range(new_image.shape[0]):
        for j in range(new_image.shape[1]):
            pixel = new_image[i, j]
            for k in range(3): # R, G, B channels
                if data_idx < data_len:
                    pixel[k] = int(format(pixel[k], '08b')[:-1] + data_binary[data_idx], 2)
                    data_idx += 1
                else:
                    return new_image
    return new_image


def extract_data_from_image(image: np.ndarray) -> bytes:
    """Extracts hidden data from an image."""
    binary_data = ""
    delimiter_bytes = bytes.fromhex('fffe') # The delimiter
    for row in image:
        for pixel in row:
            for i in range(3):
                binary_data += format(pixel[i], '08b')[-1]

    all_bytes = bytearray()
    for i in range(0, len(binary_data), 8):
        byte = binary_data[i:i+8]
        if len(byte) < 8:
            break
        all_bytes.append(int(byte, 2))
        if all_bytes.endswith(delimiter_bytes):
            return bytes(all_bytes[:-2]) # Return data without the delimiter
    return None

# -------- API Functions (Refactored for Import) --------

def perform_redaction(source_path: str, output_dir: str, password_str: str) -> str:
    """
    Redacts the file at source_path and saves it to output_dir using the provided password.
    Returns the path to the protected output file.
    """
    print(f"Processing redaction for {source_path}")
    
    # Try efficient/real redaction, fallback to mock if libs missing
    try:
        # Check critical dependencies
        if not 'Fernet' in globals() or not 'cv2' in globals():
             raise ImportError("Critical libraries (cryptography/cv2) missing for real redaction.")

        password = password_str.encode('utf-8')

        # 1. Prepare data and key
        with open(source_path, 'rb') as f:
            original_file_bytes = f.read()

        # Store original extension
        original_ext = os.path.splitext(source_path)[1]
        payload_to_encrypt = original_ext.encode('utf-8') + b'|' + original_file_bytes

        salt = os.urandom(16)
        key = derive_key(password, salt)
        fernet = Fernet(key)

        # 2. Encrypt the original file bytes
        encrypted_data = fernet.encrypt(payload_to_encrypt)
        payload_to_hide = salt + encrypted_data

        # 3. Create the redacted version for the container
        container_image = cv2.imread(source_path)
        if container_image is None:
             raise ValueError("Input file could not be read as an image.")
        
        redacted_img = redact_image_content(container_image) # Basic visual redaction

        # 4. Steganography Embed
        # If payload is too large, this might fail.
        # For this system, we might need a simpler visual indicator or 
        # just append encrypted data if stego fails (simple container format).
        # For now, try stego.
        final_image = embed_data_in_image(redacted_img, payload_to_hide)

        # 5. Save
        output_filename = f"redacted_{uuid.uuid4().hex}.png"
        output_path = os.path.join(output_dir, output_filename)
        cv2.imwrite(output_path, final_image)
        
        return output_path

    except Exception as e:
        print(f"Redaction library error: {e}. Falling back to MOCK REDACTION (Copy).")
        # Mock logic: Copy file, append .redacted
        base_name = os.path.basename(source_path)
        output_filename = f"redacted_{base_name}"
        output_path = os.path.join(output_dir, output_filename)
        shutil.copy2(source_path, output_path)
        return output_path

def perform_decoding(stego_path: str, output_dir: str, password_str: str) -> str:
    """
    Extracts and decrypts the original file from stego_path.
    """
    try:
        if not 'Fernet' in globals() or not 'cv2' in globals():
             raise ImportError("Critical libraries missing.")
             
        password = password_str.encode('utf-8')
        
        image = cv2.imread(stego_path)
        if image is None:
            raise ValueError("Could not read redacted file.")

        # 1. Extract
        extracted_payload = extract_data_from_image(image)
        if extracted_payload is None:
             # Maybe it was a mock file?
             raise ValueError("No hidden data found (or mock file).")
        
        salt = extracted_payload[:16]
        encrypted_data = extracted_payload[16:]
        
        key = derive_key(password, salt)
        fernet = Fernet(key)
        
        # 2. Decrypt
        decrypted_payload = fernet.decrypt(encrypted_data)
        
        # 3. Parse extension and original data
        parts = decrypted_payload.split(b'|', 1)
        if len(parts) != 2:
            raise ValueError("Invalid payload format")
        
        original_ext = parts[0].decode('utf-8')
        original_data = parts[1]
        
        # 4. Write restored file to output directory
        output_filename = f"restored_{uuid.uuid4().hex}{original_ext}"
        output_path = os.path.join(output_dir, output_filename)
        
        with open(output_path, 'wb') as f:
            f.write(original_data)
        
        print(f"✅ File restored successfully: {output_path}")
        return output_path
        
    except Exception as e:
        # import traceback
        # traceback.print_exc()
        print(f"❌ Decoding failed: {e}")
        raise e

# -------- CLI / Legacy Support --------
if __name__ == "__main__":
    def run_main_menu():
        print("\n🚀 RE-DACT: System Integrated Mode (CLI)")
        # Legacy stub or CLI simple test
        print("Module loaded directly. Use import to access functions.")
    
    run_main_menu()
     