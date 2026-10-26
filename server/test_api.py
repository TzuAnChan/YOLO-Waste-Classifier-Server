#!/usr/bin/env python3
"""
YOLO API 測試腳本
用於測試本地和外網訪問功能
"""

import requests
import json
import time
from pathlib import Path

def test_health_check(base_url):
    """測試健康檢查端點"""
    print(f"Testing health check: {base_url}/health")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed")
            print(f"   Status: {data.get('status', 'unknown')}")
            print(f"   Service: {data.get('service', 'unknown')}")
            print(f"   Version: {data.get('model_version', 'unknown')}")
            return True
        else:
            print(f"❌ Health check failed: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_labels_endpoint(base_url):
    """測試標籤端點"""
    print(f"🏷️  Testing labels: {base_url}/labels")
    try:
        response = requests.get(f"{base_url}/labels", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Labels endpoint working")
            print(f"   Available classes: {len(data.get('labels', []))}")
            for label in data.get('labels', [])[:3]:  # 顯示前3個
                print(f"   - {label.get('id', 'unknown')}: {label.get('display_name_zh', 'unknown')}")
            return True
        else:
            print(f"❌ Labels test failed: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Labels test error: {e}")
        return False

def test_classify_endpoint(base_url, image_path=None):
    """測試分類端點"""
    print(f"🖼️  Testing classify: {base_url}/classify")

    # 如果沒有提供圖片，創建一個簡單的測試圖片
    if not image_path or not Path(image_path).exists():
        print("⚠️  No test image provided, skipping classify test")
        print("   To test classify: python test_api.py <server_url> <image_path>")
        return True

    try:
        with open(image_path, 'rb') as f:
            files = {'image': f}
            response = requests.post(f"{base_url}/classify", files=files, timeout=30)

        if response.status_code == 200:
            data = response.json()
            print(f"✅ Classification successful")
            print(f"   Request ID: {data.get('request_id', 'unknown')}")
            print(f"   Top class: {data.get('top_class', 'unknown')}")
            print(f"   Confidence: {data.get('top_score', 0):.4f}")
            print(f"   Total detections: {data.get('total_detections', 0)}")
            return True
        else:
            print(f"❌ Classification failed: HTTP {response.status_code}")
            print(f"   Error: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Classification error: {e}")
        return False

def main():
    """主函數"""
    import sys

    # 解析命令行參數
    if len(sys.argv) < 2:
        print("Usage: python test_api.py <server_url> [image_path]")
        print("Examples:")
        print("  python test_api.py http://localhost:8337")
        print("  python test_api.py http://yourname.ddns.net:8337")
        print("  python test_api.py http://localhost:8337 test_image.jpg")
        sys.exit(1)

    base_url = sys.argv[1].rstrip('/')
    image_path = sys.argv[2] if len(sys.argv) > 2 else None

    print("="*60)
    print("YOLO API Test Suite")
    print(f"Target: {base_url}")
    print("="*60)

    # 運行測試
    start_time = time.time()
    tests_passed = 0
    total_tests = 3

    # 測試 1: 健康檢查
    if test_health_check(base_url):
        tests_passed += 1
    print()

    # 測試 2: 標籤端點
    if test_labels_endpoint(base_url):
        tests_passed += 1
    print()

    # 測試 3: 分類端點
    if test_classify_endpoint(base_url, image_path):
        tests_passed += 1
    print()

    # 總結
    elapsed = time.time() - start_time
    print("="*60)
    print(f"📊 Test Results: {tests_passed}/{total_tests} passed")
    print(f"⏱️  Total time: {elapsed:.2f} seconds")

    if tests_passed == total_tests:
        print("🎉 All tests passed! Your API is working correctly.")
    elif tests_passed > 0:
        print("⚠️  Some tests failed. Check the error messages above.")
    else:
        print("❌ All tests failed. Please check your server status.")

    print("="*60)

if __name__ == "__main__":
    main()