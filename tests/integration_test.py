import asyncio
import websockets
import json
import base64
import os
import cv2
import numpy as np

# Configuration
SERVER_URI = "ws://localhost:8080"
TEST_CASE = "case_1"
TEST_FILE_NAME = "test_image.png"
SYSTEM_PASSWORD = "SYSTEM_MASTER_KEY_2026"  # Used for redaction (internal)
RETRIEVAL_PASSWORD = "SYSTEM_MASTER_KEY_2026" # Same for this impl as key is derived from it

async def test_pipeline():
    print(f"Connecting to {SERVER_URI}...")
    async with websockets.connect(SERVER_URI) as websocket:
        print("Connected.")
        
        # 0. Header / Handshake
        # Server doesn't strictly require handshake but good to test
        # await websocket.send(json.dumps({"command": "HANDSHAKE"}))
        # resp = await websocket.recv()
        # print("Handshake:", resp)

        # 1. List Cases
        print("\n--- Testing LIST_CASES ---")
        await websocket.send(json.dumps({"command": "LIST_CASES"}))
        resp = json.loads(await websocket.recv())
        print(f"LIST_CASES Response: {json.dumps(resp, indent=2)}")
        assert resp["status"] == "success"
        assert TEST_CASE in resp["cases"]

        # 2. Create Dummy Image
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        cv2.rectangle(img, (10, 10), (90, 90), (255, 255, 255), -1)
        # Add some text to potentially trigger OCR/Redaction if models work, 
        # but primarily just want a valid image file.
        cv2.putText(img, "SECRET", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        
        success, buffer = cv2.imencode(".png", img)
        if not success:
             raise Exception("Failed to encode image")
        
        img_bytes = buffer.tobytes()
        b64_data = base64.b64encode(img_bytes).decode('utf-8')

        # 3. Upload File
        print(f"\n--- Testing UPLOAD ({TEST_FILE_NAME}) ---")
        await websocket.send(json.dumps({
            "command": "UPLOAD",
            "fileName": TEST_FILE_NAME,
            "fileData": b64_data,
            "caseName": TEST_CASE
        }))
        uploaded_resp = json.loads(await websocket.recv())
        print(f"UPLOAD Response: {json.dumps(uploaded_resp, indent=2)}")
        
        # Server might send LIST_CASES broadcast or just response. 
        # Based on my server implementation, it sends one response directly.
        # But wait, checking server code... it sends response directly.
        
        # Check if successful
        if "result" not in uploaded_resp:
             print("Upload failed or unexpected response.")
             exit(1)
        
        # 4. List Files
        print(f"\n--- Testing LIST_FILES ({TEST_CASE}) ---")
        await websocket.send(json.dumps({
            "command": "LIST_FILES",
            "caseName": TEST_CASE
        }))
        files_resp = json.loads(await websocket.recv())
        print(f"LIST_FILES Response: {json.dumps(files_resp, indent=2)}")
        
        # The file name in the list might be different if steganography renamed it,
        # but current implementation of redact.py output usually keeps name or appends.
        # Let's check the list.
        files = files_resp.get("files", [])
        # We expect something that resembles the original name or is the single file there.
        # redact.py often saves as "redacted_<uuid>.png" or similar if logic dictates,
        # OR implementation of RedactionTool might have returned the path.
        # Let's verify we found *some* file.
        assert len(files) > 0
        target_file = files[0] # Assume the first one is ours for this clean case
        print(f"Target file for retrieval: {target_file}")

        # 5. Retrieve File
        print(f"\n--- Testing RETRIEVE ({target_file}) ---")
        await websocket.send(json.dumps({
            "command": "RETRIEVE",
            "fileName": target_file,
            "caseName": TEST_CASE,
            "password": RETRIEVAL_PASSWORD
        }))
        
        retrieve_resp = json.loads(await websocket.recv())
        print(f"RETRIEVE Response: {json.dumps(retrieve_resp, indent=2)}")
        
        if "restoredPath" in retrieve_resp:
            path = retrieve_resp["restoredPath"]
            print(f"File restored to: {path}")
            if os.path.exists(path):
                print("SUCCESS: Retrieved file exists on disk.")
            else:
                print("FAILURE: Retrieved file path reported but not found.")
                exit(1)
        else:
             print("Retrieval failed.")
             # Check if it was a password error or something else
             if retrieve_resp.get("status") == "error":
                 print(f"Error message: {retrieve_resp.get('message')}")
             exit(1)

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(test_pipeline())
        print("\n\n=== INTEGRATION TEST PASSED ===")
    except Exception as e:
        print(f"\n\n=== INTEGRATION TEST FAILED: {e} ===")
        exit(1)
