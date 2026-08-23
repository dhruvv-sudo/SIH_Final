import requests, time, sys

BASE = "http://localhost:8000"
H = {"Authorization": "Bearer dev-secret-key", "X-Tenant-ID": "default_tenant"}

def wait_for_doc(doc_id):
    for i in range(25):
        time.sleep(2)
        s = requests.get(BASE + "/api/v1/documents/" + doc_id + "/status", headers=H, timeout=5).json()
        print(f"[{i*2}s] {s['status']} {s.get('job', {}).get('stage', '')}")
        if s["status"] in ("COMPLETED", "FAILED"):
            break
    return s["status"]

print("--- 1. UPLOADING TEXT DOC 1 ---")
text1 = (
    "Apple Inc was founded by Steve Jobs, Steve Wozniak, and Ronald Wayne in Cupertino, California in 1976. "
    "Tim Cook became CEO in 2011. The company reported revenue of 394 billion dollars in 2022."
)
with open("test1.txt", "w") as f: f.write(text1)
with open("test1.txt", "rb") as f:
    r = requests.post(BASE + "/api/v1/documents/upload", headers=H, files={"file": ("test1.txt", f, "text/plain")})
doc1 = r.json()["document_id"]
wait_for_doc(doc1)

print("\n--- 2. UPLOADING TEXT DOC 2 ---")
text2 = (
    "Microsoft Corporation, headquartered in Redmond, Washington, was founded by Bill Gates and Paul Allen. "
    "Satya Nadella became CEO of Microsoft in 2014."
)
with open("test2.txt", "w") as f: f.write(text2)
with open("test2.txt", "rb") as f:
    r = requests.post(BASE + "/api/v1/documents/upload", headers=H, files={"file": ("test2.txt", f, "text/plain")})
doc2 = r.json()["document_id"]
wait_for_doc(doc2)

print("\n--- 3. TEST GRAPH ENDPOINT ---")
g = requests.get(BASE + "/api/v1/documents/" + doc1 + "/graph", headers=H).json()
print(f"Graph nodes found: {len(g.get('nodes', []))}")
print(f"Graph edges found: {len(g.get('edges', []))}")

print("\n--- 4. TEST CHAT WITH CITATIONS ---")
cr = requests.post(BASE + "/api/v1/chat",
    headers=dict(list(H.items()) + [("Content-Type", "application/json")]),
    json={"query": "Who founded Apple?", "document_ids": [doc1]})
print(f"Chat status: {cr.status_code}")
try:
    c_json = cr.json()
    print("Answer:", c_json.get("answer", ""))
    print("Citations count:", len(c_json.get("citations", [])))
except Exception as e:
    print("Chat JSON parse failed:", e, cr.text)

print("\n--- 5. TEST COMPARE DOCUMENTS ---")
comp = requests.post(BASE + "/api/v1/documents/compare",
    headers=dict(list(H.items()) + [("Content-Type", "application/json")]),
    json={"document_a_id": doc1, "document_b_id": doc2})
print(f"Compare status: {comp.status_code}")
try:
    print("Compare summary:", comp.json().get("summary", "")[:100] + "...")
except Exception as e:
    print("Compare JSON parse failed:", e, comp.text)

print("\n--- 6. TEST IMAGE UPLOAD ENABLEMENT ---")
with open("dummy.jpg", "wb") as f: f.write(b"\xff\xd8\xff\xe0") # Fake JPEG header
with open("dummy.jpg", "rb") as f:
    img_req = requests.post(BASE + "/api/v1/documents/upload", headers=H, files={"file": ("dummy.jpg", f, "image/jpeg")})
print("Image upload status:", img_req.status_code)
